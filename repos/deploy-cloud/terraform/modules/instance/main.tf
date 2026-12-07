# One VM in vSphere, cloned from the Ubuntu 24.04 cloud template and configured at its first start by cloud-init.
# Used for staging and for every lab: same module, so every server is built the same way.
#
# cloud-init is a program inside the Ubuntu cloud image. At the first start it reads a text, the "user-data", and does
# what it says: here, create the user `deploy` with its SSH key, set the fixed address, close password logins.
# vSphere hands that text to the VM through the template's vApp properties.

locals {
  # The fixed address. A netplan file recognises the network card by its name (en*): the VM has one card.
  netplan = yamlencode({
    network = {
      version = 2
      ethernets = {
        lan = {
          match       = { name = "en*" }
          dhcp4       = false
          dhcp6       = false
          addresses   = ["${var.vm.ip}/${var.vm.prefix_len}"]
          routes      = [{ to = "default", via = var.vm.gateway }]
          nameservers = { addresses = var.vm.dns }
        }
      }
    }
  })

  # The user-data. yamlencode writes the YAML: no quoting problem, even for the SSH key.
  userdata = join("\n", [
    "#cloud-config",
    yamlencode({
      hostname         = var.name
      manage_etc_hosts = true
      # Only the deployment user exists: no "default" in the list, so no `ubuntu` account.
      users = [{
        name                = var.deploy_user
        groups              = ["sudo"]
        shell               = "/bin/bash"
        sudo                = "ALL=(ALL) NOPASSWD:ALL"
        lock_passwd         = true
        ssh_authorized_keys = [trimspace(var.deploy_ssh_public_key)]
      }]
      ssh_pwauth     = false
      disable_root   = true
      package_update = false
      write_files = [
        {
          path        = "/etc/ssh/sshd_config.d/10-app-hardening.conf"
          permissions = "0644"
          content     = "PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin no\n"
        },
        {
          # cloud-init must not write the network settings again: ours are the ones that count.
          path        = "/etc/cloud/cloud.cfg.d/99-app-network.cfg"
          permissions = "0644"
          content     = "network: {config: disabled}\n"
        },
        {
          path        = "/etc/netplan/60-app-static.yaml"
          permissions = "0600"
          content     = local.netplan
        },
      ]
      runcmd = [
        ["rm", "-f", "/etc/netplan/50-cloud-init.yaml"],
        ["netplan", "apply"],
      ]
    }),
  ])
}

# ── Where the VM goes: Terraform looks each name up in vSphere ────────────────────────────────────────────────────────
data "vsphere_datacenter" "dc" {
  name = var.vsphere.datacenter
}

data "vsphere_compute_cluster" "cluster" {
  name          = var.vsphere.cluster
  datacenter_id = data.vsphere_datacenter.dc.id
}

data "vsphere_resource_pool" "pool" {
  name          = var.vsphere.resource_pool
  datacenter_id = data.vsphere_datacenter.dc.id
}

data "vsphere_datastore" "ds" {
  name          = var.vsphere.datastore
  datacenter_id = data.vsphere_datacenter.dc.id
}

data "vsphere_network" "net" {
  name          = var.vsphere.network
  datacenter_id = data.vsphere_datacenter.dc.id
}

data "vsphere_virtual_machine" "template" {
  name          = var.vsphere.template
  datacenter_id = data.vsphere_datacenter.dc.id
}

# ── The VM ────────────────────────────────────────────────────────────────────────────────────────────────────────────
resource "vsphere_virtual_machine" "vm" {
  name             = var.name
  annotation       = "App Lab: ${var.name}. Created by Terraform (deploy repo, terraform/vm). Do not edit by hand."
  resource_pool_id = data.vsphere_resource_pool.pool.id
  datastore_id     = data.vsphere_datastore.ds.id
  folder           = var.vsphere.folder == "" ? null : var.vsphere.folder
  num_cpus         = var.vm.cpu
  memory           = var.vm.memory_mb
  guest_id         = data.vsphere_virtual_machine.template.guest_id
  firmware         = data.vsphere_virtual_machine.template.firmware
  scsi_type        = data.vsphere_virtual_machine.template.scsi_type

  # The address is reported by VMware Tools (open-vm-tools is in the cloud image). Terraform does not wait long for it:
  # the job that follows (Ansible) waits until SSH answers.
  wait_for_guest_net_timeout = 5

  network_interface {
    network_id   = data.vsphere_network.net.id
    adapter_type = data.vsphere_virtual_machine.template.network_interface_types[0]
  }

  # The vApp properties reach the VM through a virtual CD-ROM at start: the template's drive must stay, or cloud-init
  # would receive nothing.
  cdrom {
    client_device = true
  }

  disk {
    label            = "disk0"
    size             = max(var.vm.disk_gb, data.vsphere_virtual_machine.template.disks[0].size)
    thin_provisioned = true
  }

  clone {
    template_uuid = data.vsphere_virtual_machine.template.id
    # No customize{}: name, user and address go through cloud-init, not through VMware's own customisation.
  }

  # The vApp properties of the official Ubuntu image: instance-id, hostname, user-data (read in base64 by cloud-init).
  vapp {
    properties = {
      "instance-id" = "${var.name}-${substr(sha256(local.userdata), 0, 8)}"
      "hostname"    = var.name
      "user-data"   = base64encode(local.userdata)
    }
  }

  lifecycle {
    # Once the VM exists, cloud-init has used these values: changing them would do nothing (a first start happens once).
    # To reconfigure a VM: Ansible, or recreate it.
    ignore_changes = [clone, vapp]
  }
}
