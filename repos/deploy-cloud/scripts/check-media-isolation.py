#!/usr/bin/env python3
"""Use both application identities against both live buckets; leave no test objects."""
from contextlib import ExitStack
import os
import sys
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError


def client(prefix):
    return boto3.client(
        "s3", endpoint_url=os.environ["S3_ENDPOINT"], region_name=os.environ["S3_REGION"],
        aws_access_key_id=os.environ[prefix + "S3_ACCESS_KEY"],
        aws_secret_access_key=os.environ[prefix + "S3_SECRET_KEY"],
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"},
                      connect_timeout=5, read_timeout=15, retries={"max_attempts": 2}),
    )


def denied(owner, bucket, operation, **kwargs):
    try:
        operation(Bucket=bucket, **kwargs)
    except ClientError as error:
        if (error.response["ResponseMetadata"]["HTTPStatusCode"] == 403
                and error.response["Error"]["Code"] == "AccessDenied"):
            return
        raise
    raise ValueError(f"{owner} unexpectedly succeeded at {operation.__name__} on {bucket}")


def verify(buckets, clients):
    if len(buckets) != 2 or buckets[0] == buckets[1]:
        raise ValueError("two different client buckets required")
    key = "isolation-check/" + uuid4().hex
    with ExitStack() as cleanup:
        for bucket, s3 in zip(buckets, clients):
            s3.list_objects_v2(Bucket=bucket, Prefix=key, MaxKeys=1)
            cleanup.callback(s3.delete_object, Bucket=bucket, Key=key)
            s3.put_object(Bucket=bucket, Key=key, Body=bucket.encode())
            stream = s3.get_object(Bucket=bucket, Key=key)["Body"]
            try:
                if stream.read() != bucket.encode():
                    raise ValueError(f"own object mismatch for {bucket}")
            finally:
                stream.close()
        # Both objects exist. A missing key or incorrect credentials cannot pass this check.
        for owner, foreign, s3 in zip(buckets, reversed(buckets), clients):
            denied(owner, foreign, s3.list_objects_v2, Prefix=key, MaxKeys=1)
            denied(owner, foreign, s3.get_object, Key=key)
            denied(owner, foreign, s3.put_object, Key=key, Body=b"foreign write probe")
            denied(owner, foreign, s3.delete_object, Key=key)
            print(f"{owner}: own list/write/read passed; {foreign}: list/read/write/delete denied")
    print("Both owners deleted their probe objects.")


if __name__ == "__main__":
    verify(sys.argv[1:], [client(""), client("PEER_")])
