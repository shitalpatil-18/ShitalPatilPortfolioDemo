// ── User-Assigned Managed Identity ────────────────────────────
// Created before Key Vault and Container App so both can reference
// the principalId without a circular dependency.
param location string
param tags object
param identityName string

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: identityName
  location: location
  tags: tags
}

output identityId    string = identity.id
output principalId   string = identity.properties.principalId
output clientId      string = identity.properties.clientId
