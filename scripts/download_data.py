"""Download authentic public procurement data from World Bank Finances One (DS00979).

Usage:
    python scripts/download_data.py [--limit 5000] [--batch-size 1000] [--force]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
METADATA_DIR = PROJECT_ROOT / "data" / "metadata"

DATASET_KEY = "world_bank_procurement_notices_ds00979"
DATASET_NAME = "World Bank Procurement Notices (DS00979)"
SOURCE_NAME = "World Bank Finances One"
PORTAL_URL = "https://financesone.worldbank.org/procurement-notice/DS00979"
API_BASE_URL = (
    "https://datacatalogapi.worldbank.org/dexapps/fone/api/apiservice"
    "?datasetId=DS00979&resourceId=RS00909&type=json"
)
LICENSE_NAME = "Creative Commons Attribution 4.0 International (CC BY 4.0)"
LICENSE_URL = "https://datacatalog.worldbank.org/public-licenses"

DEFAULT_RAW_FILENAME = "world_bank_procurement_notices_ds00979.json"
DEFAULT_META_FILENAME = "download_metadata.json"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("download_data")


def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 hex digest of a file using streaming chunks."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_batch(
    client: httpx.Client,
    top: int,
    skip: int,
    max_retries: int = 2,
) -> dict[str, Any]:
    """Fetch a single paginated batch from the World Bank Data Catalog API."""
    url = f"{API_BASE_URL}&top={top}&skip={skip}"
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            response = client.get(url)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or "data" not in payload:
                raise ValueError("Unexpected API response structure: missing 'data' key.")
            return payload
        except httpx.TimeoutException as exc:
            last_exc = exc
            if attempt < max_retries:
                logger.warning("Batch request timed out (attempt %d/%d); retrying...", attempt + 1, max_retries + 1)
                continue
    assert last_exc is not None
    raise last_exc


def download_dataset(
    limit: int = 2000,
    batch_size: int = 500,
    force: bool = False,
    output_dir: Path = RAW_DIR,
    metadata_dir: Path = METADATA_DIR,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Download authentic World Bank DS00979 records with integrity verification.

    By default, fetches the most recent `limit` records from the end of the catalog
    so the dataset reflects current procurement notices without excessive memory/disk load.
    Pass `limit=0` to download all available records.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_dir.mkdir(parents=True, exist_ok=True)

    raw_path = output_dir / DEFAULT_RAW_FILENAME
    meta_path = metadata_dir / DEFAULT_META_FILENAME

    if raw_path.exists() and meta_path.exists() and not force:
        try:
            existing_meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if existing_meta.get("sha256") == compute_sha256(raw_path):
                logger.info(
                    "Verified existing raw dataset %s (SHA-256 match). Skipping download.",
                    raw_path.name,
                )
                return existing_meta
        except Exception as exc:
            logger.warning("Existing metadata check failed (%s); re-downloading.", exc)

    records: list[dict[str, Any]] = []
    remote_count = 0

    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            probe = fetch_batch(client, top=1, skip=0)
            remote_count = int(probe.get("count", 0))
            if remote_count == 0:
                raise RuntimeError("Remote dataset reported 0 records.")

            target_count = remote_count if limit <= 0 else min(limit, remote_count)
            start_skip = max(0, remote_count - target_count)
            collected = 0

            logger.info(
                "Downloading %d of %d total records from World Bank DS00979 (skip=%d)...",
                target_count,
                remote_count,
                start_skip,
            )

            while collected < target_count:
                current_top = min(batch_size, target_count - collected)
                current_skip = start_skip + collected
                batch = fetch_batch(client, top=current_top, skip=current_skip)
                batch_rows = batch.get("data", [])
                if not batch_rows:
                    break
                records.extend(batch_rows)
                collected += len(batch_rows)
                logger.info("Fetched %d / %d records", collected, target_count)

    except httpx.TimeoutException as exc:
        logger.error("Network timeout while downloading DS00979: %s", exc)
        raise
    except httpx.HTTPStatusError as exc:
        logger.error("HTTP %s error from World Bank API: %s", exc.response.status_code, exc)
        raise
    except httpx.RequestError as exc:
        logger.error("Network request error while downloading DS00979: %s", exc)
        raise

    if not records:
        raise RuntimeError("Download completed with 0 records; aborting file write.")

    downloaded_at = datetime.now(timezone.utc).isoformat()
    tmp_path = raw_path.with_suffix(".json.tmp")
    envelope = {
        "dataset_key": DATASET_KEY,
        "source_name": SOURCE_NAME,
        "portal_url": PORTAL_URL,
        "api_url": API_BASE_URL,
        "license": LICENSE_NAME,
        "downloaded_at": downloaded_at,
        "remote_total_count": remote_count,
        "record_count": len(records),
        "records": records,
    }
    tmp_path.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp_path.replace(raw_path)

    sha256_hex = compute_sha256(raw_path)
    file_size = raw_path.stat().st_size

    metadata = {
        "dataset_key": DATASET_KEY,
        "name": DATASET_NAME,
        "source_name": SOURCE_NAME,
        "source_url": PORTAL_URL,
        "api_url": API_BASE_URL,
        "license_name": LICENSE_NAME,
        "license_url": LICENSE_URL,
        "file_format": "json",
        "file_name": raw_path.name,
        "file_path": str(raw_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "file_size_bytes": file_size,
        "sha256": sha256_hex,
        "remote_record_count": remote_count,
        "downloaded_record_count": len(records),
        "downloaded_at": downloaded_at,
    }
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    logger.info("Saved %d records to %s (%d bytes, sha256=%s)", len(records), raw_path.name, file_size, sha256_hex[:12])
    return metadata


def main() -> int:
    parser = argparse.ArgumentParser(description="Download authentic World Bank DS00979 procurement notices.")
    parser.add_argument("--limit", type=int, default=5000, help="Number of recent records to fetch (0 = all).")
    parser.add_argument("--batch-size", type=int, default=1000, help="Records per API request.")
    parser.add_argument("--force", action="store_true", help="Re-download even if file and SHA-256 already match.")
    args = parser.parse_args()

    try:
        download_dataset(limit=args.limit, batch_size=args.batch_size, force=args.force)
        return 0
    except Exception as exc:
        logger.error("Download failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
