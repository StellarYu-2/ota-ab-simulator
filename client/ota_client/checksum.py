from __future__ import annotations

import hashlib
from pathlib import Path


class ChecksumMismatch(RuntimeError):
    pass


def calculate_checksums(path: Path) -> dict[str, str]:
    md5 = hashlib.md5()
    sha256 = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            md5.update(chunk)
            sha256.update(chunk)
    return {"md5": md5.hexdigest(), "sha256": sha256.hexdigest()}


def verify_checksums(
    path: Path,
    expected_md5: str,
    expected_sha256: str,
    expected_size: int | None = None,
) -> dict[str, str]:
    if expected_size is not None and path.stat().st_size != expected_size:
        raise ChecksumMismatch(f"size mismatch for {path.name}")
    actual = calculate_checksums(path)
    if actual["md5"] != expected_md5:
        raise ChecksumMismatch(f"MD5 mismatch for {path.name}")
    if actual["sha256"] != expected_sha256:
        raise ChecksumMismatch(f"SHA256 mismatch for {path.name}")
    return actual


def verify_manifest_files(root: Path, files: list[object]) -> None:
    base = root.resolve()
    for file_entry in files:
        relative_path = Path(getattr(file_entry, "path"))
        target = (base / relative_path).resolve()
        if base not in target.parents and target != base:
            raise ChecksumMismatch(f"manifest path escapes firmware directory: {relative_path}")
        if not target.exists() or not target.is_file():
            raise ChecksumMismatch(f"missing firmware file: {relative_path}")
        verify_checksums(
            target,
            expected_md5=getattr(file_entry, "md5"),
            expected_sha256=getattr(file_entry, "sha256"),
            expected_size=getattr(file_entry, "size"),
        )
