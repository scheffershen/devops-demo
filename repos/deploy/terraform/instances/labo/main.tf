# Infrastructure of ONE lab: its "VM", its S3 bucket and its database on the shared MySQL.
# In a real project the VM is created on a hypervisor, the bucket at a cloud provider and the database on a managed
# database service; here the same three things are created with the Docker provider (a container that behaves like a
# server), the MinIO provider and the MySQL provider.
# State: stored in GitLab through the "http" backend, one state per lab (address set by scripts/prod-chaine.sh).

terraform {
  required_version = ">= 1.9"

  backend "http" {}

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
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

provider "docker" {
  host = "unix:///var/run/docker.sock"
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

# The "VM template": a local image built once (devops-lab/images/vm-template), like a VM template of a hypervisor.
resource "docker_image" "template" {
  name         = var.vm_template
  keep_locally = true
}

# The network of the gateway. Terraform only reads it: it belongs to the job gateway:apply, not to one lab.
# If it does not exist, the plan stops here with a clear error.
data "docker_network" "edge" {
  name = var.edge_network
}

resource "docker_container" "vm" {
  name     = "app-${var.lab}-vm"
  hostname = "app-${var.lab}"
  image    = docker_image.template.image_id
  restart  = "unless-stopped"

  # Like cloud-init on a real VM: the public key of the deploy user is injected at first boot.
  env = ["AUTHORIZED_KEY=${var.ssh_public_key}"]

  # No published port: like a server behind a firewall, the VM is only on the gateway's network.
  # The gateway forwards one of its ports to this VM's SSH server (ssh_port in instance.yml).
  networks_advanced {
    name = data.docker_network.edge.name
  }

  # Lab shortcut: the "VM" drives the Docker engine of the PC instead of running its own.
  volumes {
    host_path      = "/var/run/docker.sock"
    container_path = "/var/run/docker.sock"
  }
}

# The lab's S3 storage: bucket, user and policy, built by the same module as staging's.
module "storage" {
  source     = "../../modules/storage"
  bucket     = var.bucket
  access_key = var.s3_access_key
  secret_key = var.s3_secret_key
}

# The lab's database on the shared MySQL: database, user and grant, built by the same module as staging's.
module "database" {
  source   = "../../modules/database"
  database = var.db_name
  user     = var.db_user
  password = var.db_password
}

# The bucket used to be declared here. This tells Terraform it is the same bucket, now inside the module:
# without it the plan would destroy the bucket and create another.
moved {
  from = minio_s3_bucket.media
  to   = module.storage.minio_s3_bucket.media
}
