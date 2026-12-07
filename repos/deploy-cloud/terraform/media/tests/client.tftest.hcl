mock_provider "ovh" {
  mock_resource "ovh_cloud_project_user" {
    defaults = { id = "101" }
  }
}

variables {
  lab              = "scratch"
  ovh_service_name = "test-project"
  region           = "gra"
  bucket           = "app-scratch-media"
  host             = "scratch.lab.test"
}

run "create_client" {
  command = apply
  assert {
    condition     = length(ovh_domain_zone_record.client) == 0 && ovh_cloud_project_storage.media.region_name == "GRA"
    error_message = "Manual DNS must create no record; storage must use the configured region."
  }
}

run "second_plan" {
  command = plan
  assert {
    condition     = ovh_cloud_project_storage.media.owner_id == 101 && output.media.bucket == var.bucket
    error_message = "Expect the same bucket and client owner on the second plan."
  }
}

run "managed_dns" {
  command = plan
  variables {
    manage_dns = true
    dns_zone   = "lab.test"
    public_ip  = "192.0.2.10"
  }
  assert {
    condition     = one(ovh_domain_zone_record.client).subdomain == "scratch" && one(ovh_domain_zone_record.client).target == var.public_ip
    error_message = "Expected one client A record pointing to the gateway."
  }
}
