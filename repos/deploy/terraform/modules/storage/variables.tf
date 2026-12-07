variable "bucket" {
  description = "Name of the environment's bucket"
  type        = string
}

variable "access_key" {
  description = "Name of the user (its access key), for example app-staging"
  type        = string
}

variable "secret_key" {
  description = "Secret key of the user. Comes from a CI/CD variable, so the back and Terraform always agree"
  type        = string
  sensitive   = true
}
