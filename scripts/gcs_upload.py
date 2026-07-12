"""
gcs_upload.py
Uploads one or more local NDJSON files to the wfi-capstone-raw-data GCS bucket.

Authentication uses Application Default Credentials, set up via
`gcloud auth application-default login` (see Phase 5/7 setup).
"""

import logging
import sys
from pathlib import Path

from google.cloud import storage

sys.path.append(str(__file__.rsplit("scripts", 1)[0] + "config"))
from config import GCS_BUCKET_NAME

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def upload_file(local_path: Path, bucket_name: str, destination_blob_name: str) -> None:
    """
    Uploads a single local file to the specified GCS bucket.
    """
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(destination_blob_name)

    logger.info(f"Uploading {local_path} to gs://{bucket_name}/{destination_blob_name}")
    blob.upload_from_filename(str(local_path))
    logger.info("Upload complete.")


def main():
    if len(sys.argv) < 2:
        logger.error("Usage: python gcs_upload.py <path_to_local_file> [<path2> <path3> ...]")
        sys.exit(1)

    file_paths = sys.argv[1:]

    for file_arg in file_paths:
        local_path = Path(file_arg)

        if not local_path.exists():
            logger.error(f"File not found: {local_path}")
            sys.exit(1)

        destination_blob_name = f"raw/{local_path.name}"
        upload_file(local_path, GCS_BUCKET_NAME, destination_blob_name)
        print(f"gs://{GCS_BUCKET_NAME}/{destination_blob_name}")


if __name__ == "__main__":
    main()