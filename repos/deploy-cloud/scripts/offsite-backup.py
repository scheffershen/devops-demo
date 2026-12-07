#!/usr/bin/env python3
"""Validate a GitLab File variable, or encrypt and upload a completed MySQL dump."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlsplit


FIELDS = {"BACKUP_S3_ENDPOINT", "BACKUP_S3_REGION", "BACKUP_S3_BUCKET",
          "BACKUP_S3_ACCESS_KEY", "BACKUP_S3_SECRET_KEY", "BACKUP_AGE_RECIPIENT"}


def read_config(path):
    settings = {}
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        if not separator or key not in FIELDS or key in settings or not value.strip():
            raise ValueError("invalid, duplicate or empty backup setting")
        settings[key] = value
    missing = FIELDS - settings.keys()
    if missing:
        raise ValueError("missing " + ", ".join(sorted(missing)))
    endpoint = urlsplit(settings["BACKUP_S3_ENDPOINT"])
    if (endpoint.scheme != "https" or not endpoint.hostname or endpoint.username is not None
            or endpoint.query or endpoint.fragment):
        raise ValueError("a dedicated HTTPS S3 endpoint is required")
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", settings["BACKUP_S3_BUCKET"]):
        raise ValueError("invalid backup bucket name")
    if not re.fullmatch(r"age1[023456789acdefghjklmnpqrstuvwxyz]{58}", settings["BACKUP_AGE_RECIPIENT"]):
        raise ValueError("BACKUP_AGE_RECIPIENT must be a public age X25519 recipient")
    return settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    action = parser.add_subparsers(dest="action", required=True)
    action.add_parser("check").add_argument("media_bucket")
    upload = action.add_parser("upload")
    upload.add_argument("database")
    upload.add_argument("dump", type=Path)
    args = parser.parse_args()
    settings = read_config(args.config)
    bucket = settings["BACKUP_S3_BUCKET"]
    if args.action == "check":
        if bucket == args.media_bucket:
            raise ValueError("use a separate bucket for backups")
        # age also validates the recipient checksum before Ansible replaces a working config.
        subprocess.run(["age", "-r", settings["BACKUP_AGE_RECIPIENT"]], input=b"",
                       stdout=subprocess.DEVNULL, check=True)
        return

    dest = f"s3://{bucket}/{args.database}/{args.dump.parent.name}/{args.dump.name}.age"
    env = dict(os.environ, AWS_ACCESS_KEY_ID=settings["BACKUP_S3_ACCESS_KEY"],
               AWS_SECRET_ACCESS_KEY=settings["BACKUP_S3_SECRET_KEY"],
               AWS_DEFAULT_REGION=settings["BACKUP_S3_REGION"])
    # Finish encryption before uploading. Only ciphertext reaches the AWS CLI.
    with tempfile.TemporaryFile(dir=args.dump.parent) as encrypted:
        subprocess.run(["age", "-r", settings["BACKUP_AGE_RECIPIENT"], str(args.dump)],
                       stdout=encrypted, check=True)
        size = encrypted.tell()
        encrypted.seek(0)
        subprocess.run(["docker", "run", "--rm", "-i", "-e", "AWS_ACCESS_KEY_ID",
                        "-e", "AWS_SECRET_ACCESS_KEY", "-e", "AWS_DEFAULT_REGION",
                        "-e", "AWS_REQUEST_CHECKSUM_CALCULATION=when_required",
                        "amazon/aws-cli:2.39.4", "--endpoint-url", settings["BACKUP_S3_ENDPOINT"],
                        "s3", "cp", "--only-show-errors", "--expected-size", str(size), "-", dest],
                       env=env, stdin=encrypted, check=True)
    print(f"Encrypted backup uploaded: {dest}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Off-VM backup failed: {error}") from None
