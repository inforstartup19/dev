mock_provider "azurerm" {
  mock_data "azurerm_client_config" {
    defaults = { tenant_id = "00000000-0000-0000-0000-000000000001" }
  }
}

variables {
  subscription_id = "00000000-0000-0000-0000-000000000000"
  key_vault_name  = "incforstartup-test-vault"
}

run "secure_dev_foundation" {
  command = plan

  assert {
    condition     = azurerm_key_vault.dev.rbac_authorization_enabled && azurerm_key_vault.dev.purge_protection_enabled && !azurerm_key_vault.dev.public_network_access_enabled
    error_message = "The vault must use RBAC, prevent purging and disable public data access."
  }

  assert {
    condition     = azurerm_resource_group.dev.tags.environment == "dev" && azurerm_log_analytics_workspace.dev.daily_quota_gb == 1
    error_message = "Development resources must be tagged and log ingestion capped."
  }
}

run "reject_invalid_prefix" {
  command = plan
  variables { name_prefix = "INVALID PREFIX" }
  expect_failures = [var.name_prefix]
}

run "private_key_vault_access" {
  command = plan

  assert {
    condition     = azurerm_private_dns_zone.key_vault.name == "privatelink.vaultcore.azure.net" && !azurerm_private_dns_zone_virtual_network_link.key_vault.registration_enabled
    error_message = "Key Vault private DNS must use its dedicated zone without VM auto-registration."
  }

  assert {
    condition     = azurerm_private_endpoint.key_vault.private_service_connection[0].subresource_names == tolist(["vault"]) && !azurerm_private_endpoint.key_vault.private_service_connection[0].is_manual_connection && !azurerm_key_vault.dev.public_network_access_enabled
    error_message = "The private connection must target the vault without enabling public vault access."
  }
}

run "consumption_hosting_foundation" {
  command = plan

  assert {
    condition     = azurerm_container_registry.dev.sku == "Basic" && !azurerm_container_registry.dev.admin_enabled
    error_message = "Dev registry must use Basic without shared admin credentials."
  }

  assert {
    condition     = one(azurerm_container_app_environment.dev.workload_profile).workload_profile_type == "Consumption" && azurerm_subnet.container_apps.address_prefixes == tolist(["10.20.1.0/24"]) && one(azurerm_subnet.container_apps.delegation).service_delegation[0].name == "Microsoft.App/environments"
    error_message = "Container Apps must use Consumption and its dedicated delegated subnet."
  }
}

run "subnets_have_network_security_groups" {
  command = plan

  # The private endpoint NSG declares no rules, so only Azure's defaults apply; its
  # unset rule set is not known during plan and is therefore not asserted here.
  assert {
    condition     = azurerm_network_security_group.private_endpoints.name == "nsg-incforstartup-pe-dev" && azurerm_network_security_group.container_apps.name == "nsg-incforstartup-cae-dev"
    error_message = "Both dev subnets must have their own network security group."
  }

  assert {
    condition     = azurerm_subnet.private_endpoints.private_endpoint_network_policies == "NetworkSecurityGroupEnabled"
    error_message = "Private endpoints must enforce their subnet NSG without enabling route-table policies."
  }

  # This checks custom subnet rules only. Public ingress to an external workload
  # profile environment bypasses its subnet; Azure's default NSG rules also apply.
  assert {
    condition     = alltrue([for rule in azurerm_network_security_group.container_apps.security_rule : rule.access == "Deny" || toset(rule.destination_port_ranges) == toset(["80", "443"])])
    error_message = "Custom Container Apps subnet allow rules must stay within the reviewed HTTP/HTTPS ports."
  }

  assert {
    condition     = one(azurerm_monitor_diagnostic_setting.key_vault.enabled_log).category_group == "audit"
    error_message = "Key Vault audit logs must go to Log Analytics."
  }
}
