data "azurerm_resource_group" "dev" {
  name = var.resource_group_name
}

data "azurerm_storage_account" "state" {
  name                = var.state_storage_account_name
  resource_group_name = var.state_resource_group_name
}

resource "azurerm_user_assigned_identity" "github" {
  name                = "id-incforstartup-github-dev"
  location            = data.azurerm_resource_group.dev.location
  resource_group_name = data.azurerm_resource_group.dev.name
  tags = {
    project     = "IncForStartUp"
    environment = "dev"
    managed_by  = "terraform"
  }
}

resource "azurerm_federated_identity_credential" "github" {
  name      = "github-dev"
  parent_id = azurerm_user_assigned_identity.github.id
  audience  = ["api://AzureADTokenExchange"]
  issuer    = "https://token.actions.githubusercontent.com"
  subject   = "repo:inforstartup19@354242787/dev@1450737434:environment:dev"
}

resource "azurerm_role_assignment" "resources" {
  scope                = data.azurerm_resource_group.dev.id
  role_definition_name = "Contributor"
  principal_id         = azurerm_user_assigned_identity.github.principal_id
  principal_type       = "ServicePrincipal"
}

resource "azurerm_role_assignment" "state" {
  scope                = "${data.azurerm_storage_account.state.id}/blobServices/default/containers/tfstate-dev"
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.github.principal_id
  principal_type       = "ServicePrincipal"
}

# Read-only identity for inspection workflows (connection check, Alembic
# inventory, private-documents preflight). It federates only with the separate
# GitHub environment "dev-readonly", so those workflows never receive a token
# that can modify resources.
resource "azurerm_user_assigned_identity" "github_reader" {
  name                = "id-incforstartup-github-dev-reader"
  location            = data.azurerm_resource_group.dev.location
  resource_group_name = data.azurerm_resource_group.dev.name
  tags = {
    project     = "IncForStartUp"
    environment = "dev"
    managed_by  = "terraform"
  }
}

resource "azurerm_federated_identity_credential" "github_reader" {
  name      = "github-dev-readonly"
  parent_id = azurerm_user_assigned_identity.github_reader.id
  audience  = ["api://AzureADTokenExchange"]
  issuer    = "https://token.actions.githubusercontent.com"
  subject   = "repo:inforstartup19@354242787/dev@1450737434:environment:dev-readonly"
}

resource "azurerm_role_assignment" "reader" {
  scope                = data.azurerm_resource_group.dev.id
  role_definition_name = "Reader"
  principal_id         = azurerm_user_assigned_identity.github_reader.principal_id
  principal_type       = "ServicePrincipal"
}
