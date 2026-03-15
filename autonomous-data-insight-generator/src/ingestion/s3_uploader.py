"""
S3 uploader — uploads raw CSV files to the raw data bucket.
Triggered manually or by an EventBridge rule on file arrival.
"""
import boto3
import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def upload_to_s3(local_path: str, bucket: str, prefix: str = "raw/sales/") -> str:
    s3 = boto3.client("s3")
    key = prefix + Path(local_path).name
    s3.upload_file(local_path, bucket, key)
    s3_uri = f"s3://{bucket}/{key}"
    logger.info("Uploaded %s → %s", local_path, s3_uri)
    return s3_uri


def list_pending_files(local_dir: str, extension: str = ".csv") -> list[str]:
    return [str(p) for p in Path(local_dir).glob(f"*{extension}")]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--bucket", required=True, help="Target S3 bucket name")
    parser.add_argument("--dir", default="data", help="Local directory with CSV files")
    args = parser.parse_args()

    files = list_pending_files(args.dir)
    if not files:
        logger.warning("No CSV files found in %s", args.dir)
    for f in files:
        upload_to_s3(f, args.bucket)
