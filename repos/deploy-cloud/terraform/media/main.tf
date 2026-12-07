terraform {
  required_version = ">= 1.9, < 2.0"
  backend "http" {}
  required_providers {
    ovh = {
      source  = "ovh/ovh"
      version = "= 2.24.0"
    }
  }
}

provider "ovh" {}

variable "lab" { type = string }
variable "ovh_service_name" { type = string }
variable "region" { type = string }
variable "bucket" { type = string }
variable "host" { type = string }
variable "manage_dns" {
  type    = bool
  default = false
}
variable "dns_zone" {
  type    = string
  default = ""
}
variable "public_ip" {
  type    = string
  default = ""
}

resource "ovh_cloud_project_user" "media" {
  service_name = var.ovh_service_name
  description  = "app-lab-${var.lab}-media"
  role_names   = ["objectstore_operator"]
}

# Match platform's v1 storage API so the lab can use the same scoped OVH API grants.
resource "ovh_cloud_project_storage" "media" {
  service_name = var.ovh_service_name
  region_name  = upper(var.region)
  name         = var.bucket
  owner_id     = tonumber(ovh_cloud_project_user.media.id)
  hide_objects = true
}

resource "ovh_cloud_project_user_s3_policy" "media" {
  service_name = var.ovh_service_name
  user_id      = ovh_cloud_project_user.media.id
  policy = jsonencode({
    Statement = [
      {
        Sid      = "ListOwnMedia"
        Effect   = "Allow"
        Action   = ["s3:ListBucket", "s3:GetBucketLocation"]
        Resource = ["arn:aws:s3:::${ovh_cloud_project_storage.media.name}"]
      },
      {
        Sid      = "ManageOwnObjects"
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
        Resource = ["arn:aws:s3:::${ovh_cloud_project_storage.media.name}/*"]
      }
    ]
  })
}

resource "ovh_cloud_project_user_s3_credential" "media" {
  service_name = var.ovh_service_name
  user_id      = ovh_cloud_project_user.media.id
  depends_on   = [ovh_cloud_project_user_s3_policy.media]
}

resource "ovh_domain_zone_record" "client" {
  count     = var.manage_dns ? 1 : 0
  zone      = var.dns_zone
  subdomain = trimsuffix(var.host, ".${var.dns_zone}")
  fieldtype = "A"
  target    = var.public_ip
  ttl       = 300

  lifecycle {
    precondition {
      condition     = var.dns_zone != "" && endswith(var.host, ".${var.dns_zone}") && can(cidrnetmask("${var.public_ip}/32"))
      error_message = "Managed DNS requires a client host under DNS_ZONE and the gateway PUBLIC_IP (IPv4)."
    }
  }
}

output "media" {
  sensitive = true
  value = {
    bucket     = ovh_cloud_project_storage.media.name
    access_key = ovh_cloud_project_user_s3_credential.media.access_key_id
    secret_key = ovh_cloud_project_user_s3_credential.media.secret_access_key
  }
}
