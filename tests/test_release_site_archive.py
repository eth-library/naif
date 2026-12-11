"""Tests for the release archive script."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "release_site_archive.py"
spec = importlib.util.spec_from_file_location("release_site_archive", SCRIPT)
assert spec is not None and spec.loader is not None
module = importlib.util.module_from_spec(spec)
sys.modules["release_site_archive"] = module
spec.loader.exec_module(module)


def test_sanitize_tag_keeps_semver_prerelease() -> None:
    """Keep dots and hyphens of a SemVer pre-release tag."""

    assert module.sanitize_tag("v1.0.0-rc.1") == "v1.0.0-rc.1"


def test_sanitize_tag_replaces_unsafe_characters() -> None:
    """Replace path separators and spaces."""

    assert module.sanitize_tag("release/1 0") == "release-1-0"


def test_sanitize_tag_rejects_empty_result() -> None:
    """Reject tags that contain no safe characters."""

    with pytest.raises(SystemExit):
        module.sanitize_tag("///")


def test_build_archive_contains_site_files(tmp_path: Path) -> None:
    """Archive nested files with paths relative to the site root."""

    site = tmp_path / "site"
    (site / "posts").mkdir(parents=True)
    (site / "index.html").write_text("home", encoding="utf-8")
    (site / "posts" / "a.html").write_text("post", encoding="utf-8")
    archive = tmp_path / "out" / "site-v1.zip"

    module.build_archive(site, archive)

    with ZipFile(archive) as zip_file:
        assert sorted(zip_file.namelist()) == ["index.html", "posts/a.html"]


def test_remove_existing_archives_keeps_current(tmp_path: Path) -> None:
    """Delete older site archives only."""

    (tmp_path / "site-old.zip").write_bytes(b"x")
    (tmp_path / "site-new.zip").write_bytes(b"x")
    module.remove_existing_archives(tmp_path, "site-new.zip")

    assert [p.name for p in tmp_path.iterdir()] == ["site-new.zip"]
