# The S3 storage of ONE environment: a bucket, a user, and a policy that lets that user reach that bucket and nothing else.
# Used by the lab VMs (terraform/instances/labo) and by staging (terraform/staging): same module, so every environment
# is built the same way and none can read another's files.
# In a real project this is a bucket and an access key at a cloud provider; here it is MinIO.

terraform {
  required_providers {
    minio = {
      source  = "aminueza/minio"
      version = "~> 3.0"
    }
  }
}

resource "minio_s3_bucket" "media" {
  bucket = var.bucket
  acl    = "private"
}

resource "minio_iam_user" "app" {
  name   = var.access_key
  secret = var.secret_key
}

resource "minio_iam_policy" "app" {
  name = "${var.access_key}-media"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:ListBucket", "s3:GetBucketLocation"]
        Resource = ["arn:aws:s3:::${var.bucket}"]
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
        Resource = ["arn:aws:s3:::${var.bucket}/*"]
      },
    ]
  })
}

resource "minio_iam_user_policy_attachment" "app" {
  user_name   = minio_iam_user.app.name
  policy_name = minio_iam_policy.app.name
}
