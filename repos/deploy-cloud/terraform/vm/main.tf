# The VM of ONE environment: staging, or a lab. The same root for all of them: the environment is the variable `name`
# (app-staging, app-demo), and each has its own state in GitLab (staging, demo), so they never mix.
# Every value comes from site.env and clients/<lab>/instance.yml, passed as TF_VAR_… by scripts/lib.sh (vm_terraform).
# The VM's database is a MySQL container on the VM itself, started by Ansible; its bucket is created by hand in the
# Object Storage. The VM is all Terraform owns here.
terraform {
  required_version = ">= 1.9"

  # State kept in GitLab; its address is given by the environment (TF_HTTP_ADDRESS, scripts/lib.sh).
  backend "http" {}

  required_providers {
    vsphere = {
      source  = "vmware/vsphere"
      version = "~> 2.10"
    }
  }
}

# vCenter: the server is in site.env, the user and the password are the CI/CD variables VSPHERE_USER and VSPHERE_PASSWORD.
provider "vsphere" {
  vsphere_server       = var.vsphere_server
  user                 = var.vsphere_user
  password             = var.vsphere_password
  allow_unverified_ssl = var.vsphere_allow_unverified_ssl
}

module "instance" {
  source = "../modules/instance"

  name                  = var.name
  vm                    = var.vm
  vsphere               = var.vsphere
  deploy_ssh_public_key = var.deploy_ssh_public_key
}

output "name" {
  value = module.instance.name
}

output "ip" {
  value = module.instance.ip
}
