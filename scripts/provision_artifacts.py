"""Provision versioned model artifacts on ephemeral hosts (e.g. Render) with SHA-256 verification."""

import hashlib
import os
import shutil
import sys
import urllib.request
import zipfile


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    artifacts_dir = os.path.abspath(os.getenv("ARTIFACTS_DIR", "./artifacts"))
    manifest_path = os.path.join(artifacts_dir, "manifest.json")
    if os.path.exists(manifest_path):
        print(f"Artifacts already present at {artifacts_dir}; skipping download.")
        return 0

    url = os.getenv("ARTIFACTS_DOWNLOAD_URL", "").strip()
    expected_sha = os.getenv("ARTIFACTS_ZIP_SHA256", "").strip().lower()
    if not url or not expected_sha:
        print("ARTIFACTS_DOWNLOAD_URL or ARTIFACTS_ZIP_SHA256 not set; skipping provisioning.")
        return 0

    tmp_zip = "/tmp/careerlens_artifacts.zip" if os.name != "nt" else os.path.join(os.getenv("TEMP", "."), "careerlens_artifacts.zip")
    print(f"Downloading artifacts from {url}...")
    urllib.request.urlretrieve(url, tmp_zip)
    actual_sha = sha256_file(tmp_zip).lower()
    if actual_sha != expected_sha:
        os.remove(tmp_zip)
        raise RuntimeError(f"Artifact ZIP SHA-256 mismatch: expected {expected_sha}, got {actual_sha}")

    os.makedirs(artifacts_dir, exist_ok=True)
    with zipfile.ZipFile(tmp_zip, "r") as zf:
        for info in zf.infolist():
            norm = info.filename.replace("\\", "/")
            if norm.startswith("/") or ".." in norm.split("/"):
                raise RuntimeError(f"Unsafe path in artifact ZIP: {info.filename}")
        zf.extractall(artifacts_dir)
    os.remove(tmp_zip)
    print(f"Provisioned verified artifacts into {artifacts_dir}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
