"""Recalculate the file inventory of a local first-party candidate; never approves it."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

from .pipeline import MAX_MANIFEST, package_files, read_limited, require, strict_object


def seal(folder):
    folder = Path(folder)
    require(not folder.is_symlink() and folder.is_dir(), "Dossier invalide")
    path = folder / "manifest.json"
    manifest = json.loads(read_limited(path, MAX_MANIFEST).decode("utf-8"), object_pairs_hook=strict_object)
    require(isinstance(manifest, dict) and isinstance(manifest.get("origin"), dict)
            and manifest["origin"].get("type") == "original", "Réservé aux créations originales locales")
    manifest["files"], _ = package_files(folder)
    data = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()
    require(len(data) <= MAX_MANIFEST, "Manifeste trop volumineux")
    # Replace atomically. No temporary file remains following a failure.
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args(argv)
    try:
        seal(args.folder)
    except (OSError, ValueError, UnicodeError, RecursionError) as error:
        print(f"Inventaire refusé : {error}", file=sys.stderr)
        return 1
    print("Empreintes recalculées. Le candidat reste en quarantaine.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
