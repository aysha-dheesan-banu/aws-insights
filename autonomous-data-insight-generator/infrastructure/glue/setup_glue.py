#!/usr/bin/env python3
"""
Creates and configures the AWS Glue job with job bookmarks enabled.
Run once during initial setup.
"""
import boto3
import json

glue   = boto3.client("glue", region_name="us-east-1")
PREFIX = "adig"

JOB_CONFIG = {
    "Name": f"{PREFIX}-insight-pipeline",
    "Description": "Autonomous Data Insight Generator — ETL pipeline",
    "Role": f"arn:aws:iam::ACCOUNT_ID:role/{PREFIX}-glue-role",   # replace ACCOUNT_ID
    "Command": {
        "Name": "glueetl",
        "ScriptLocation": f"s3://{PREFIX}-scripts/glue_job.py",
        "PythonVersion": "3"
    },
    "DefaultArguments": {
        "--job-bookmark-option":    "job-bookmark-enable",
        "--enable-metrics":         "true",
        "--enable-continuous-cloudwatch-log": "true",
        "--RAW_BUCKET":     f"{PREFIX}-raw-data",
        "--CURATED_BUCKET": f"{PREFIX}-curated-data",
        "--REPORT_BUCKET":  f"{PREFIX}-reports",
        "--DATABASE_NAME":  f"{PREFIX}_db",
        "--extra-py-files": f"s3://{PREFIX}-scripts/src.zip",
        "--TempDir":        f"s3://{PREFIX}-scripts/tmp/",
    },
    "GlueVersion": "4.0",
    "NumberOfWorkers": 2,
    "WorkerType": "G.1X",
    "Timeout": 60,
    "ExecutionProperty": {"MaxConcurrentRuns": 1},
    "Tags": {"Project": "ADIG", "Environment": "Production"},
}


def create_glue_database():
    glue_catalog = boto3.client("glue", region_name="us-east-1")
    try:
        glue_catalog.create_database(
            DatabaseInput={"Name": f"{PREFIX}_db",
                           "Description": "ADIG curated data catalog"}
        )
        print(f"  ✓ Glue database '{PREFIX}_db' created")
    except glue_catalog.exceptions.AlreadyExistsException:
        print(f"  ↩ Glue database '{PREFIX}_db' already exists")


def create_glue_crawler():
    glue.create_crawler(
        Name=f"{PREFIX}-curated-crawler",
        Role=JOB_CONFIG["Role"],
        DatabaseName=f"{PREFIX}_db",
        Targets={"S3Targets": [{"Path": f"s3://{PREFIX}-curated-data/curated/sales/"}]},
        Schedule="cron(0 6 * * ? *)",   # daily at 6 AM UTC
        SchemaChangePolicy={
            "UpdateBehavior": "UPDATE_IN_DATABASE",
            "DeleteBehavior": "LOG"
        },
        RecrawlPolicy={"RecrawlBehavior": "CRAWL_NEW_FOLDERS_ONLY"},
        Tags={"Project": "ADIG"},
    )
    print(f"  ✓ Glue crawler created")


def setup():
    print("\n── Creating Glue Job ──")
    try:
        glue.create_job(**JOB_CONFIG)
        print(f"  ✓ Glue job '{JOB_CONFIG['Name']}' created")
    except glue.exceptions.AlreadyExistsException:
        glue.update_job(JobName=JOB_CONFIG["Name"], JobUpdate=JOB_CONFIG)
        print(f"  ↩ Glue job updated")

    print("\n── Creating Glue Database & Crawler ──")
    create_glue_database()
    create_glue_crawler()
    print("\n── Glue Setup Complete ──")


if __name__ == "__main__":
    setup()
