// ── Azure Container Registry ───────────────────────────────────
// Stores Docker images for the Python AI agent service.
// Access granted via Managed Identity (AcrPull role) — no stored credentials.
param location string
param tags object
param registryName string

resource acr 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: registryName
  location: location
  tags: tags
  sku: { name: 'Basic' }
  properties: {
    adminUserEnabled: false          // Use Managed Identity, never admin credentials
    publicNetworkAccess: 'Enabled'
    zoneRedundancy: 'Disabled'
  }
}

output registryId string = acr.id
output loginServer string = acr.properties.loginServer
