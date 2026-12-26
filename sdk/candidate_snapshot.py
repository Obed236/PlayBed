"""Confined read-only source capture for the optional SDK author checklist.

No candidate file is executed or opened through a symlink. The caller validates
a private temporary copy using the existing Studio pipeline. Concurrent edits
are rejected when detectable; the capture is not an atomic filesystem snapshot.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import stat
import tempfile

from studio.pipeline import FILE, SLUG, MAX_FILE, MAX_FILES, MAX_MANIFEST, MAX_BUNDLE, strict_object


class SnapshotError(ValueError):
    """The candidate could not be captured safely."""


def require(condition, message="Capture locale refusée."):
    if not condition:
        raise SnapshotError(message)


def signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def directory_identity(info):
    return (info.st_dev, info.st_ino)


def open_folder(path):
    """Open every component relative to the preceding directory descriptor."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    flags |= getattr(os, "O_CLOEXEC", 0)
    fd = os.open(path.anchor, flags)
    try:
        for component in path.parts[1:]:
            child = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def names_in(fd):
    # Bound enumeration before sorting or storing an arbitrary directory tree.
    names = []
    with os.scandir(fd) as entries:
        for entry in entries:
            require(len(names) < MAX_FILES + 1, "Trop de fichiers.")
            name = entry.name
            require(name == "manifest.json" or FILE.fullmatch(name) is not None,
                    "Nom ou format hors profil candidat.")
            names.append(name)
    require("manifest.json" in names and "index.html" in names,
            "Manifeste ou page d'entrée absent.")
    return sorted(names)


def regular(info, limit):
    require(stat.S_ISREG(info.st_mode), "Seuls les fichiers réguliers sont admis.")
    require(info.st_nlink == 1, "Liens physiques multiples interdits.")
    require(0 <= info.st_size <= limit, "Fichier ou paquet trop volumineux.")


def read_entry(directory_fd, name, limit):
    """Read one bounded regular file from the already-open flat directory."""
    # Do not open a known FIFO/device, even with O_NONBLOCK.
    initial = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
    regular(initial, limit)
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOCTTY", 0)
    fd = os.open(name, flags, dir_fd=directory_fd)
    try:
        before = os.fstat(fd)
        regular(before, limit)
        require(signature(before) == signature(initial), "Fichier modifié pendant la capture.")
        content = bytearray()
        while len(content) <= limit:
            chunk = os.read(fd, min(65536, limit + 1 - len(content)))
            if not chunk:
                break
            content.extend(chunk)
        require(len(content) <= limit, "Fichier ou paquet trop volumineux.")
        after = os.fstat(fd)
        regular(after, limit)
        require(signature(before) == signature(after) and len(content) == before.st_size,
                "Fichier modifié pendant la capture.")
        require(signature(after) == signature(os.stat(name, dir_fd=directory_fd,
                                                        follow_symlinks=False)),
                "Fichier remplacé pendant la capture.")
        return bytes(content), signature(after)
    finally:
        os.close(fd)


@contextmanager
def candidate_snapshot(folder):
    """Yield a private temporary directory with only files read through the FD."""
    require(os.name == "posix" and hasattr(os, "O_NOFOLLOW") and
            hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NONBLOCK") and
            os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd and
            os.stat in os.supports_follow_symlinks and os.scandir in os.supports_fd,
            "Capture requise sur un système POSIX compatible.")
    folder = Path(folder)
    require(".." not in folder.parts, "Traversée de répertoire interdite.")
    folder = folder.absolute()
    require(bool(folder.name) and len(folder.name) <= 64 and SLUG.fullmatch(folder.name),
            "Nom de dossier candidat invalide.")
    # Do not honor TMPDIR pointing into the user-supplied candidate.
    tmp_root = Path("/tmp").resolve(strict=True)
    require(folder != tmp_root and folder not in tmp_root.parents,
            "Le dossier candidat ne doit pas contenir le répertoire temporaire.")
    fd = open_folder(folder)
    try:
        original = os.fstat(fd)
        names = names_in(fd)
        data, signatures = {}, {}
        data["manifest.json"], signatures["manifest.json"] = read_entry(fd, "manifest.json", MAX_MANIFEST)
        # Inspect only the declared flat file names before opening any assets.
        # All manifest schema, hash and rights validation remains in Studio.
        manifest = json.loads(data["manifest.json"].decode("utf-8"), object_pairs_hook=strict_object)
        declared = manifest.get("files") if isinstance(manifest, dict) else None
        require(isinstance(declared, dict) and
                all(FILE.fullmatch(name) is not None and name != "manifest.json" for name in declared) and
                set(declared) == set(names) - {"manifest.json"},
                "Inventaire des fichiers absent ou incohérent.")
        total = 0
        for name in names:
            if name == "manifest.json":
                continue
            data[name], signatures[name] = read_entry(fd, name, min(MAX_FILE, MAX_BUNDLE - total))
            total += len(data[name])
        require(names_in(fd) == names and signature(os.fstat(fd)) == signature(original),
                "Dossier modifié pendant la capture.")
        for name in names:
            require(signature(os.stat(name, dir_fd=fd, follow_symlinks=False)) == signatures[name],
                    "Fichier modifié pendant la capture.")
        # Confirm path still names this directory; never reopen it to read data.
        current = open_folder(folder)
        try:
            require(directory_identity(os.fstat(current)) == directory_identity(original),
                    "Dossier remplacé pendant la capture.")
        finally:
            os.close(current)
    finally:
        os.close(fd)
    # Private 0700 parent, bounded data, exclusive files. Studio sees only this
    # temporary copy, never any mutable source paths.
    with tempfile.TemporaryDirectory(prefix="playbed-sdk-", dir=tmp_root) as temporary:
        snapshot = Path(temporary) / folder.name
        snapshot.mkdir(mode=0o700)
        for name, content in data.items():
            dest = snapshot / name
            fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(content)
        yield snapshot
