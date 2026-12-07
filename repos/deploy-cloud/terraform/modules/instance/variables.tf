variable "name" {
  description = "Name of the VM in vSphere, and its host name: app-staging, app-demo"
  type        = string
}

variable "vm" {
  description = "Address and size of the VM"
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

variable "vsphere" {
  description = "Where vSphere puts the VM (site.env)"
  type = object({
    datacenter    = string
    cluster       = string
    resource_pool = string
    datastore     = string
    network       = string # the port group of the private network
    template      = string # the Ubuntu 24.04 cloud image, imported as a template
    folder        = optional(string, "")
  })
}

variable "deploy_user" {
  description = "The only user of the VM: the pipeline connects as this user, with SSH"
  type        = string
  default     = "deploy"
}

variable "deploy_ssh_public_key" {
  description = "Public SSH key of the deployment user (never the private one)"
  type        = string
}
