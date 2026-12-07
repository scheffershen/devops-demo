output "database" {
  value = mysql_database.app.name
}

output "user" {
  value = mysql_user.app.user
}
