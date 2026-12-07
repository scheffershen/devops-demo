variable "bucket" {
  description = "Name of staging's bucket"
  type        = string
}

variable "access_key" {
  description = "Name of staging's S3 user"
  type        = string
}

variable "secret_key" {
  description = "Secret key of staging's S3 user"
  type        = string
  sensitive   = true
}

variable "db_name" {
  description = "Name of staging's database on the shared MySQL"
  type        = string
}

variable "db_user" {
  description = "Name of staging's database user"
  type        = string
}

variable "db_password" {
  description = "Password of staging's database user (CI/CD variable STAGING_DB_PASSWORD)"
  type        = string
  sensitive   = true
}

variable "mysql_endpoint" {
  description = "Address of the shared MySQL, as the pipeline's jobs reach it"
  type        = string
  default     = "127.0.0.1:3307"
}

variable "mysql_root_password" {
  type      = string
  sensitive = true
}

variable "minio_server" {
  description = "Address of the S3 server"
  type        = string
  default     = "127.0.0.1:9000"
}

variable "minio_user" {
  type      = string
  sensitive = true
}

variable "minio_password" {
  type      = string
  sensitive = true
}
