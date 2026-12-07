output "bucket" {
  value = module.storage.bucket
}

output "access_key" {
  value = module.storage.access_key
}

output "database" {
  value = module.database.database
}

output "db_user" {
  value = module.database.user
}
