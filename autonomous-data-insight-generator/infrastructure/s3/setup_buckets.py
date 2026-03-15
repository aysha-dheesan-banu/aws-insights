#!/usr/bin/env python3
"""
Terraform-equivalent S3 bucket setup using boto3.
Creates: raw-data, curated-data, reports, and scripts buckets.
"""
import boto3
import json
import sys

s3  = boto3.client("s3")
iam = boto3.client("iam")

REGION  = "us-east-1"
PREFIX  = "adig"          # Autonomous Data Insight Generator


def create_bucket(name: str, versioning: bool = False):
    try:
        if REGION == "us-east-1":
            s3.create_bucket(Bucket=name)
        else:
            s3.create_bucket(Bucket=name,
                             CreateBucketConfiguration={"LocationConstraint": REGION})
        print(f"  ✓ Created: {name}")
    except s3.exceptions.BucketAlreadyOwnedByYou:
        print(f"  ↩ Already exists: {name}")

    # Block all public access
    s3.put_public_access_block(
        Bucket=name,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True, "IgnorePublicAcls": True,
            "BlockPublicPolicy": True, "RestrictPublicBuckets": True
        }
    )

    if versioning:
        s3.put_bucket_versioning(Bucket=name,
                                 VersioningConfiguration={"Status": "Enabled"})

    # Lifecycle: expire raw files after 90 days
    s3.put_bucket_lifecycle_configuration(
        Bucket=name,
        LifecycleConfiguration={"Rules": [{
            "ID": "expire-old-files", "Status": "Enabled",
            "Filter": {"Prefix": ""},
            "Expiration": {"Days": 90}
        }]}
    )


def create_glue_role(role_name: str) -> str:
    trust = json.dumps({"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Principal": {"Service": "glue.amazonaws.com"},
        "Action": "sts:AssumeRole"
    }]})
    try:
        role = iam.create_role(RoleName=role_name, AssumeRolePolicyDocument=trust,
                               Description="Role for ADIG Glue jobs")
        arn = role["Role"]["Arn"]
        print(f"  ✓ IAM Role created: {arn}")
    except iam.exceptions.EntityAlreadyExistsException:
        arn = iam.get_role(RoleName=role_name)["Role"]["Arn"]
        print(f"  ↩ IAM Role exists: {arn}")

    for policy in ["arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole",
                   "arn:aws:iam::aws:policy/AmazonS3FullAccess",
                   "arn:aws:iam::aws:policy/CloudWatchFullAccess"]:
        iam.attach_role_policy(RoleName=role_name, PolicyArn=policy)
    return arn


def setup():
    print("\n── Creating S3 Buckets ──")
    buckets = {
        f"{PREFIX}-raw-data":     True,
        f"{PREFIX}-curated-data": True,
        f"{PREFIX}-reports":      False,
        f"{PREFIX}-scripts":      False,
    }
    for name, versioning in buckets.items():
        create_bucket(name, versioning)

    print("\n── Creating IAM Role ──")
    create_glue_role(f"{PREFIX}-glue-role")

    print("\n── Setup Complete ──")
    print("Bucket names:")
    for name in buckets:
        print(f"  s3://{name}/")


if __name__ == "__main__":
    setup()
