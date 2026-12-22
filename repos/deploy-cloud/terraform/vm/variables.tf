variable "name" {
  description = "Name of the VM: app-staging, or app-<lab>"
  type        = string
  validation {
    condition     = can(regex("^app-[a-z0-9][a-z0-9-]*$", var.name))
    error_message = "name: app- followed by lower case letters, digits and dashes."
  }
}

variable "vm" {
  description = "Address and size of the VM (site.env for staging, clients/<lab>/instance.yml for a lab)"
  type = object({
    ip         = string
    prefix_len = number
    gateway    = string
    dns        = list(string)
    cpu        = number
    memory_mb  = number
    disk_gb    = number
  })
}

variable "vms" {
  description = "How many VMs: 1 for staging and most labs; the key vms of clients/<lab>/instance.yml (guide SCALE-VMS)"
  type        = number
  default     = 1
  validation {
    condition     = var.vms >= 1 && var.vms <= 4 && floor(var.vms) == var.vms
    error_message = "vms: a whole number from 1 to 4."
  }
}

variable "ips" {
  description = "One address per place, the first VM's first: [vm.ip] for one VM; vm_ips of instance.yml for several"
  type        = list(string)
  validation {
    condition     = length(var.ips) >= var.vms && try(var.ips[0], "") == var.vm.ip
    error_message = "ips: at least one address per VM, and the first one is vm.ip."
  }
}

variable "vsphere" {
  description = "Where vSphere puts the VM (the VSPHERE_… lines of site.env)"
  type = object({
    datacenter    = string
    cluster       = string
    resource_pool = string
    datastore     = string
    network       = string
    template      = string
    folder        = optional(string, "")
  })
}

variable "deploy_ssh_public_key" {
  description = "Public half of the deploy key (computed in the job from the File variable PROD_DEPLOY_SSH_KEY)"
  type        = string
}

variable "vsphere_server" {
  description = "Address of vCenter (VSPHERE_SERVER of site.env)"
  type        = string
}

variable "vsphere_user" {
  description = "vCenter user (CI/CD variable VSPHERE_USER)"
  type        = string
}

variable "vsphere_password" {
  description = "Password of that user (CI/CD variable VSPHERE_PASSWORD)"
  type        = string
  sensitive   = true
}

variable "vsphere_allow_unverified_ssl" {
  description = "true when vCenter shows a certificate no authority signed"
  type        = bool
  default     = false
}
