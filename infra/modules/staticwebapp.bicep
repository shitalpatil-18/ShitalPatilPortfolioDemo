// ── Azure Static Web Apps — Frontend ─────────────────────────
// Global CDN + built-in SSL. Security headers set via staticwebapp.config.json.
// Linked backend routes /api/* to the Spring Boot App Service.
param location string
param tags object
param staticWebAppName string
param backendAppServiceResourceId string

resource staticWebApp 'Microsoft.Web/staticSites@2023-01-01' = {
  name: staticWebAppName
  location: location
  tags: tags
  sku: {
    name: 'Standard'
    tier: 'Standard'
  }
  properties: {
    stagingEnvironmentPolicy: 'Disabled'
    allowConfigFileUpdates: true
    enterpriseGradeCdnStatus: 'Disabled'
  }
}

// Link the Spring Boot App Service as the backend for /api/* calls
resource linkedBackend 'Microsoft.Web/staticSites/linkedBackends@2023-01-01' = {
  parent: staticWebApp
  name: 'backend'
  properties: {
    backendResourceId: backendAppServiceResourceId
    region: location
  }
}

output staticWebAppUrl string          = 'https://${staticWebApp.properties.defaultHostname}'
#disable-next-line outputs-should-not-contain-secrets
output staticWebAppDeploymentToken string = staticWebApp.listSecrets().properties.apiKey
