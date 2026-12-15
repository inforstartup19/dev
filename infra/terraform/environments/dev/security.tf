# Network security groups for every dev subnet and Key Vault audit logs.

resource "azurerm_network_security_group" "private_endpoints" {
  name                = "nsg-${var.name_prefix}-pe-dev"
  location            = azurerm_resource_group.dev.location
  resource_group_name = azurerm_resource_group.dev.name
  tags                = local.tags
  # Azure's default VirtualNetwork and AzureLoadBalancer allow rules still apply.
  # network.tf enables NSG enforcement for private endpoints in this subnet.
}

resource "azurerm_subnet_network_security_group_association" "private_endpoints" {
  subnet_id                 = azurerm_subnet.private_endpoints.id
  network_security_group_id = azurerm_network_security_group.private_endpoints.id
}

resource "azurerm_network_security_group" "container_apps" {
  name                = "nsg-${var.name_prefix}-cae-dev"
  location            = azurerm_resource_group.dev.location
  resource_group_name = azurerm_resource_group.dev.name
  tags                = local.tags

  # This rule applies only to traffic traversing the subnet. Public ingress to
  # this external workload-profile environment uses the managed public endpoint
  # and bypasses this NSG. Azure's default VNet/load-balancer rules also remain.
  # App ingress, authentication and any public IP restrictions need their own
  # configuration when applications are deployed; this rule does not provide it.
  security_rule {
    name                       = "allow-https-ingress"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_ranges    = ["80", "443"]
    source_address_prefix      = "Internet"
    destination_address_prefix = "10.20.1.0/24"
  }
}

resource "azurerm_subnet_network_security_group_association" "container_apps" {
  subnet_id                 = azurerm_subnet.container_apps.id
  network_security_group_id = azurerm_network_security_group.container_apps.id
}

resource "azurerm_monitor_diagnostic_setting" "key_vault" {
  name                       = "diag-key-vault-dev"
  target_resource_id         = azurerm_key_vault.dev.id
  log_analytics_workspace_id = azurerm_log_analytics_workspace.dev.id

  enabled_log {
    category_group = "audit"
  }
}
