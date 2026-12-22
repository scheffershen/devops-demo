# Offline: a mock vSphere provider, no vCenter, no state in GitLab (scripts/test-vm-plan.sh).
# One VM, as staging and a lab without `vms` ask; three VMs from the same module; the limits.
mock_provider "vsphere" {
  mock_data "vsphere_virtual_machine" {
    defaults = {
      id                      = "42000000-0000-4000-8000-000000000000"
      guest_id                = "ubuntu64Guest"
      firmware                = "efi"
      scsi_type               = "pvscsi"
      network_interface_types = ["vmxnet3"]
      disks                   = [{ size = 10, eagerly_scrub = false, thin_provisioned = true, label = "disk0", unit_number = 0 }]
    }
  }
}

variables {
  name                  = "app-demo"
  vm                    = { ip = "10.10.0.30", prefix_len = 24, gateway = "10.10.0.1", dns = ["10.10.0.1"], cpu = 2, memory_mb = 4096, disk_gb = 40 }
  ips                   = ["10.10.0.30"]
  vsphere               = { datacenter = "Datacenter1", cluster = "Cluster1", resource_pool = "Resources", datastore = "datastore1", network = "VLAN10", template = "ubuntu-24.04-cloud" }
  deploy_ssh_public_key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAITestOnly test"
  vsphere_server        = "vcenter.lab.test"
  vsphere_user          = "test"
  vsphere_password      = "test"
}

run "one_vm_as_before" {
  command = plan
  assert {
    condition     = length(module.instance) == 1 && output.name == "app-demo" && output.ip == "10.10.0.30"
    error_message = "Without vms: one VM, named and addressed as before."
  }
}

run "three_vms" {
  command = plan
  variables {
    vms = 3
    ips = ["10.10.0.30", "10.10.0.32", "10.10.0.33"]
  }
  assert {
    condition     = jsonencode(output.names) == jsonencode(["app-demo", "app-demo-2", "app-demo-3"])
    error_message = "Expected app-demo, app-demo-2, app-demo-3."
  }
  assert {
    condition     = jsonencode(output.ips) == jsonencode(["10.10.0.30", "10.10.0.32", "10.10.0.33"])
    error_message = "Expected the three addresses of ips, in order."
  }
  assert {
    condition     = module.instance[2].name == "app-demo-3" && output.name == "app-demo"
    error_message = "The first VM keeps its name."
  }
}

run "more_than_four" {
  command = plan
  variables {
    vms = 5
    ips = ["10.10.0.30", "10.10.0.32", "10.10.0.33", "10.10.0.34", "10.10.0.35"]
  }
  expect_failures = [var.vms]
}

run "an_address_per_vm" {
  command = plan
  variables {
    vms = 3
    ips = ["10.10.0.30", "10.10.0.32"]
  }
  expect_failures = [var.ips]
}
