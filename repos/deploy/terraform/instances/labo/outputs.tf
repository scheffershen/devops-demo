output "vm_name" {
  value = docker_container.vm.name
}

output "network" {
  value = data.docker_network.edge.name
}

output "bucket" {
  value = module.storage.bucket
}

output "database" {
  value = module.database.database
}
