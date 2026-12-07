variable "lab" {
  description = "Lab identifier (folder name under clients/)"
  type        = string
}

variable "vm_template" {
  description = "Local image used as VM template"
  type        = string
}

variable "edge_network" {
  description = "Docker network shared with the gateway, created by the job gateway:apply"
  type        = string
  default     = "app-edge"
}

variable "ssh_public_key" {
  description = "Public key allowed to log in as the deploy user"
  type        = string
}

variable "bucket" {
  description = "Name of the lab's media bucket"
  type        = string
}

variable "s3_access_key" {
  description = "Name of the lab's S3 user, for example app-demo"
  type        = string
}

variable "s3_secret_key" {
  description = "Secret key of the lab's S3 user (CI/CD variable PROD_<LAB>_S3_SECRET)"
  type        = string
  sensitive   = true
}

variable "db_name" {
  description = "Name of the lab's database on the shared MySQL, for example app_demo"
  type        = string
}

variable "db_user" {
  description = "Name of the lab's database user, for example app_demo"
  type        = string
}

variable "db_password" {
  description = "Password of the lab's database user (CI/CD variable PROD_<LAB>_DB_PASSWORD)"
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
