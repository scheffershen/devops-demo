# The database of ONE environment on the shared MySQL server (applab-mysql): a database, a user, and a grant that lets
# that user use that database and nothing else.
# Used by the lab VMs (terraform/instances/labo) and by staging (terraform/staging): same module, so every environment
# is built the same way and none can read another's data.
# In a real project this is a database and a user on a managed database service; here it is one MySQL container.

terraform {
  required_providers {
    mysql = {
      source  = "petoju/mysql"
      version = "~> 3.0"
    }
  }
}

resource "mysql_database" "app" {
  name                  = var.database
  default_character_set = "utf8mb4"
  default_collation     = "utf8mb4_0900_ai_ci"
}

resource "mysql_user" "app" {
  user               = var.user
  host               = "%"
  plaintext_password = var.password
}

# Everything on this database (the migrations create and change tables), nothing on any other one.
resource "mysql_grant" "app" {
  user       = mysql_user.app.user
  host       = mysql_user.app.host
  database   = mysql_database.app.name
  privileges = ["ALL"]
}
