# Infrastructure of STAGING: its S3 storage (bucket + user + policy) and its database on the shared MySQL (database +
# user + grant), built by the same modules as every lab.
# Staging's server is a set of containers described in compose/staging, so its data is all Terraform owns here.
# State: stored in GitLab through the "http" backend, one state called "staging" (address set by scripts/storage-staging.sh).

terraform {
  required_version = ">= 1.9"

  backend "http" {}

  required_providers {
    minio = {
      source  = "aminueza/minio"
      version = "~> 3.0"
    }
    mysql = {
      source  = "petoju/mysql"
      version = "~> 3.0"
    }
  }
}

provider "minio" {
  minio_server   = var.minio_server
  minio_user     = var.minio_user
  minio_password = var.minio_password
  minio_ssl      = false
}

# The shared MySQL, as the pipeline's jobs see it (they run on the PC's network). Lab only: TLS without checking the
# server's certificate, which MySQL generates by itself at its first start.
provider "mysql" {
  endpoint = var.mysql_endpoint
  username = "root"
  password = var.mysql_root_password
  tls      = "skip-verify"
}

module "storage" {
  source     = "../modules/storage"
  bucket     = var.bucket
  access_key = var.access_key
  secret_key = var.secret_key
}

module "database" {
  source   = "../modules/database"
  database = var.db_name
  user     = var.db_user
  password = var.db_password
}
