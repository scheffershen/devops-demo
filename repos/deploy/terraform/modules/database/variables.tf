variable "database" {
  description = "Name of the environment's database, for example app_staging"
  type        = string
}

variable "user" {
  description = "Name of the environment's user, for example app_staging"
  type        = string
}

variable "password" {
  description = "Password of the user. Comes from a CI/CD variable, so the back and Terraform always agree"
  type        = string
  sensitive   = true
}
