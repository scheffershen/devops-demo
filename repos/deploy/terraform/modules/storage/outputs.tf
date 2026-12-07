output "bucket" {
  value = minio_s3_bucket.media.bucket
}

output "access_key" {
  value = minio_iam_user.app.name
}
