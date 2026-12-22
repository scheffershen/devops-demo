# The VMs of ONE environment: staging, or a lab. The same root for all of them: the environment is the variable `name`
# (app-staging, app-demo), and each has its own state in GitLab (staging, demo), so they never mix. Most have one VM;
# a lab with the key `vms` in its instance.yml has that many (guide SCALE-VMS).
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

# One VM per number, all from the same module: app-demo, then app-demo-2, app-demo-3 (guide SCALE-VMS). Only the
# name and the address differ. Staging and a lab without the key `vms` have one: count = 1.
module "instance" {
  source = "../modules/instance"
  count  = var.vms

  name                  = count.index == 0 ? var.name : "${var.name}-${count.index + 1}"
  vm                    = merge(var.vm, { ip = var.ips[count.index] })
  vsphere               = var.vsphere
  deploy_ssh_public_key = var.deploy_ssh_public_key
}

# Before `count`, the one VM was module.instance. It is number 0 now, the same VM: the plan says "has moved" once,
# and changes nothing in vSphere. Without this block it would destroy that VM and create it again.
moved {
  from = module.instance
  to   = module.instance[0]
}

# The first VM, as before `count`.
output "name" {
  value = module.instance[0].name
}

output "ip" {
  value = module.instance[0].ip
}

# Every VM, in order.
output "names" {
  value = module.instance[*].name
}

output "ips" {
  value = module.instance[*].ip
}
