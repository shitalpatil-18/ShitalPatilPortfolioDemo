// ── Azure Key Vault ────────────────────────────────────────────
// Stores: ANTHROPIC_API_KEY, AGENT_INTERNAL_API_KEY
// Access: Managed Identity RBAC (Key Vault Secrets User) — no access policies.
//
// Placeholder secrets are created at provision time so the Container App can
// resolve its Key Vault secret references on first deploy. Overwrite them with
// real values after provisioning (Step 4 in DEPLOY.md).
param location string
param tags object
param keyVaultName string
param backendPrincipalId string    // Spring Boot App Service Managed Identity
param agentPrincipalId string      // Python Container App Managed Identity
@secure()
@description('Provision-time value for ANTHROPIC-API-KEY. Defaults to empty placeholder; overwrite in Step 4.')
param anthropicApiKey string = ''
@secure()
@description('Provision-time value for AGENT-INTERNAL-API-KEY. Defaults to empty placeholder; overwrite in Step 4.')
param agentInternalApiKey string = ''

// Built-in role: Key Vault Secrets User (read secrets only)
var kvSecretsUserRoleId = '4633458b-17de-408a-b874-0445c86b69e6'

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: keyVaultName
  location: location
  tags: tags
  properties: {
    sku: {
      family: 'A'
      name: 'standard'
    }
    tenantId: subscription().tenantId
    enableRbacAuthorization: true          // Use RBAC, not legacy access policies
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
    publicNetworkAccess: 'Enabled'         // Restrict to VNet in production
    networkAcls: {
      bypass: 'AzureServices'
      defaultAction: 'Allow'
    }
  }
}

// Grant Spring Boot backend: read secrets only
resource backendKvRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, backendPrincipalId, kvSecretsUserRoleId)
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', kvSecretsUserRoleId)
    principalId: backendPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// Grant Python agent service: read secrets only
resource agentKvRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, agentPrincipalId, kvSecretsUserRoleId)
  scope: keyVault
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', kvSecretsUserRoleId)
    principalId: agentPrincipalId
    principalType: 'ServicePrincipal'
  }
}

// Placeholder secrets created at provision time so the Container App can resolve
// its Key Vault secret references. Overwrite with real values in Step 4 of DEPLOY.md.
// Using empty-string default avoids the hardcoded-secure-default Bicep warning.
resource anthropicApiKeySecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'ANTHROPIC-API-KEY'
  properties: {
    value: empty(anthropicApiKey) ? 'placeholder-replace-with-real-key' : anthropicApiKey
  }
}

resource agentInternalApiKeySecret 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = {
  parent: keyVault
  name: 'AGENT-INTERNAL-API-KEY'
  properties: {
    value: empty(agentInternalApiKey) ? 'placeholder-replace-with-real-key' : agentInternalApiKey
  }
}

output keyVaultName string = keyVault.name
output keyVaultUri string  = keyVault.properties.vaultUri
