"""Offline collection checklist for sealed local candidates; not a publication gate."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from sdk.candidate_snapshot import (
    SnapshotError, candidate_snapshot, open_folder, read_entry, signature,
)
from sdk.verify_candidate import MANUAL_REVIEW, verify
from studio.pipeline import (
    PackageError, ROOT, SLUG, inventory,
)

MAX_CANDIDATES = 128
MAX_CAPTURE_BYTES = 64 * 1024 * 1024
MAX_BASELINE = 256 * 1024
MAX_REPORT_BYTES = 2 * 1024 * 1024
STAGES = ("pipeline", "html-profile", "raster-profile")
CHECK_STATES = ("passed", "warnings", "failed", "not-applicable", "not-run")
CANDIDATE_STATES = ("passed", "warnings", "failed", "not-run")


def _valid_slug(slug):
    return isinstance(slug, str) and len(slug) <= 64 and SLUG.fullmatch(slug) is not None


def _selection(fd, requested):
    if requested:
        # CLI takes slugs, never source paths or arbitrary roots.
        if len(requested) > MAX_CANDIDATES or not all(_valid_slug(s) for s in requested):
            raise SnapshotError("Sélection invalide ou trop grande.")
        if len(set(requested)) != len(requested):
            raise SnapshotError("Un slug ne peut être demandé deux fois.")
        return sorted(requested)
    names = []
    with os.scandir(fd) as entries:
        for entry in entries:
            if len(names) >= MAX_CANDIDATES or not _valid_slug(entry.name):
                raise SnapshotError("Collection hors limites ou nom de dossier invalide.")
            names.append(entry.name)
    if not names:
        raise SnapshotError("Collection vide.")
    return sorted(names)


def _row(slug):
    return {
        "slug": slug, "status": "not-run",
        "checks": dict.fromkeys(STAGES, "not-run"),
        "manifest_sha256": None, "package_sha256": None, "bytes": None,
        "source_capture": "not-captured",
        "raster_pixels": 0, "findings": [],
        "finding_counts": {"error": 0, "warning": 0},
    }


def _findings(row, findings):
    # Preserve exact counts per severity/code rather than duplicating repeated
    # messages or reflecting arbitrary supplied HTML/path text into the report.
    groups = Counter((item["severity"], item["code"]) for item in findings)
    row["findings"] = [
        {"severity": severity, "code": code, "count": count}
        for (severity, code), count in sorted(groups.items())
    ]
    row["finding_counts"] = {
        severity: sum(count for (level, _), count in groups.items() if level == severity)
        for severity in ("error", "warning")
    }


def _failure(row, code, *, ran=True):
    row["status"] = "failed" if ran else "not-run"
    if ran:
        row["checks"]["pipeline"] = "failed"
    _findings(row, [{"severity": "error", "code": code}])


def _merge(row, checked):
    row["checks"] = checked["checks"].copy()
    row["source_capture"] = checked["source_capture"]
    row["manifest_sha256"] = checked["manifest_sha256"]
    if checked["package"] is not None:
        row["package_sha256"] = checked["package"]["package_sha256"]
        row["bytes"] = checked["package"]["bytes"]
    row["raster_pixels"] = checked["raster_pixels"]
    _findings(row, checked["findings"])
    checks = row["checks"].values()
    row["status"] = (
        "failed" if "failed" in checks else
        "not-run" if "not-run" in checks else
        "warnings" if "warnings" in checks else "passed"
    )


def _totals(rows):
    statuses = Counter(row["status"] for row in rows)
    checks = {stage: Counter(row["checks"][stage] for row in rows) for stage in STAGES}
    return {
        "candidates": len(rows),
        "status": {state: statuses[state] for state in CANDIDATE_STATES},
        "checks": {
            stage: {state: checks[stage][state] for state in CHECK_STATES}
            for stage in STAGES
        },
        "findings": {
            severity: sum(row["finding_counts"][severity] for row in rows)
            for severity in ("error", "warning")
        },
        "validated_bytes": sum(row["bytes"] or 0 for row in rows),
    }


def _report(requested):
    return {
        "schema": 1, "scope": "sdk-collection-checklist",
        "publication_allowed": False, "candidate_executed": False,
        "selection": "selected" if requested else "all",
        "collection_pipeline": "not-run", "baseline_documented": None,
        "collection_findings": [], "candidates": [],
        "manual_review_required": MANUAL_REVIEW.copy(),
        "totals": _totals([]),
        "limits": {"candidates": MAX_CANDIDATES, "capture_bytes": MAX_CAPTURE_BYTES,
                   "baseline_bytes": MAX_BASELINE, "report_bytes": MAX_REPORT_BYTES},
    }


def _collection_error(report, code, status="not-run", message=None):
    report["collection_pipeline"] = status
    finding = {"severity": "error", "code": code}
    if message:
        # The pipeline's collision diagnostic helps identify the offending
        # candidate. Never include a path/traceback or an unbounded message.
        finding["message"] = message
    report["collection_findings"].append(finding)


def _verify_collection(games, baseline, requested=()):
    """Private testable implementation; roots are trusted caller paths, never CLI input."""
    report = _report(requested)
    root_fd = None
    try:
        games = Path(games).absolute()
        baseline = Path(baseline).absolute()
        root_fd = open_folder(games)
        identity = signature(os.fstat(root_fd))
        names = _selection(root_fd, requested)
        report["candidates"] = rows = [_row(slug) for slug in names]
        with tempfile.TemporaryDirectory(prefix="playbed-collection-", dir="/tmp") as work:
            private = Path(work)
            frozen = private / "games"
            frozen.mkdir()
            consumed = 0
            exhausted = False
            for row in rows:
                if exhausted:
                    _failure(row, "collection-budget", ran=False)
                    continue
                try:
                    with candidate_snapshot(games / row["slug"]) as snapshot:
                        size = sum(path.stat().st_size for path in snapshot.iterdir())
                        if consumed + size > MAX_CAPTURE_BYTES:
                            exhausted = True
                            _failure(row, "collection-budget", ran=False)
                            continue
                        consumed += size
                        # Only copy the existing private snapshot, never the source.
                        folder = frozen / row["slug"]
                        shutil.copytree(snapshot, folder)
                        _merge(row, verify(folder))
                except (OSError, ValueError, UnicodeError, RecursionError):
                    _failure(row, "source-capture")
            # Refuse a changed directory membership or path identity. Per-package
            # captures are internally checked, but do not claim atomicity across
            # separately captured candidates.
            current = open_folder(games)
            try:
                unchanged = signature(os.fstat(current)) == identity
            finally:
                os.close(current)
            if not unchanged:
                _collection_error(report, "collection-changed")
            elif any(row["checks"]["pipeline"] != "passed" for row in rows):
                _collection_error(report, "collection-incomplete")
            else:
                try:
                    fd = open_folder(baseline.parent)
                    try:
                        data, _ = read_entry(fd, baseline.name, MAX_BASELINE)
                    finally:
                        os.close(fd)
                    frozen_baseline = private / "baseline.md"
                    frozen_baseline.write_bytes(data)
                    result = inventory(frozen, frozen_baseline)
                    # Verify that inventory really inspected the exact same
                    # package set and pins as the per-candidate checks.
                    expected = {row["slug"]: (row["package_sha256"], row["bytes"]) for row in rows}
                    found = {row["slug"]: (row["package_sha256"], row["bytes"])
                             for row in result["candidates"]}
                    if result["candidate_count"] != len(rows) or found != expected:
                        _collection_error(report, "collection-inconsistent", "failed")
                    else:
                        report["collection_pipeline"] = "passed"
                        report["baseline_documented"] = result["baseline_documented"]
                except PackageError as error:
                    message = str(error)
                    # Only known collision diagnostics are echoed (validated metadata).
                    if message.startswith(("Doublon slug :", "Doublon title :", "Doublon design_id :",
                                           "Doublon package_sha256 :", "Doublon dans le catalogue")):
                        detail = message[:160] if message.isprintable() else None
                    else:
                        detail = None
                    _collection_error(report, "collection-pipeline-rejected", "failed", detail)
                except (OSError, ValueError, UnicodeError, RecursionError):
                    _collection_error(report, "baseline-or-inventory-unreadable", "failed")
    except (OSError, ValueError, UnicodeError, RecursionError):
        _collection_error(report, "collection-source-rejected")
    finally:
        if root_fd is not None:
            os.close(root_fd)
    report["totals"] = _totals(report["candidates"])
    return report


def verify_collection(slugs=()):
    """Inspect only this repository's fixed quarantine and baseline."""
    return _verify_collection(ROOT / "studio/games", ROOT / "docs/catalogue-100.md", slugs)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slugs", nargs="*", help="Slugs locaux exacts (sans liste : toute la quarantaine)")
    args = parser.parse_args(argv)
    report = verify_collection(args.slugs)
    encoded = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if len(encoded.encode("utf-8")) > MAX_REPORT_BYTES:
        # Last-resort bound: never emit a partial report that looks successful.
        print("Rapport trop volumineux ; limiter la sélection.", file=sys.stderr)
        return 2
    print(encoded)
    return int(report["collection_pipeline"] != "passed" or
               any(report["totals"]["status"][state] for state in ("failed", "not-run")))


if __name__ == "__main__":
    sys.exit(main())
