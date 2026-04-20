// ═══════════════════════════════════════════════════════════════
// Smart Recipe Assistant — Azure Infrastructure
//
// Resources deployed:
//   • Log Analytics + Application Insights  (monitoring)
//   • Azure Container Registry              (Docker images)
//   • Azure Container Apps                  (Python AI agents — internal only)
//   • Azure App Service                     (Spring Boot backend)
//   • Azure Key Vault                       (secrets — Managed Identity access)
//   • Azure Static Web Apps                 (frontend — CDN)
//
// Security posture (principle of least privilege):
//   • No stored credentials anywhere — Managed Identity throughout
//   • Key Vault RBAC: each service gets Secrets User (read-only) on its own secrets
//   • Container Apps ingress: internal — not reachable from public internet
//   • App Service: HTTPS-only, TLS 1.2+, FTP disabled
//   • ACR admin access disabled — AcrPull role via Managed Identity only
// ═══════════════════════════════════════════════════════════════

targetScope = 'resourceGroup'

@minLength(1)
@maxLength(16)
@description('Short environment prefix used to name all resources.')
param environmentName string = 'recipeai'

@description('Azure region for all resources.')
param location string = resourceGroup().location

var tags = {
  'azd-env-name': environmentName
  project: 'smart-recipe-assistant'
  'managed-by': 'bicep'
}

// ── Resource name derivations ────────────────────────────────
var suffix             = toLower(uniqueString(resourceGroup().id, environmentName))
var shortSuffix        = take(suffix, 6)
var workspaceName      = '${environmentName}-logs-${shortSuffix}'
var appInsightsName    = '${environmentName}-ai-${shortSuffix}'
var registryName       = '${toLower(replace(environmentName, '-', ''))}acr${shortSuffix}'
var keyVaultName       = '${environmentName}-kv-${shortSuffix}'
var caEnvName          = '${environmentName}-cae-${shortSuffix}'
var agentAppName       = '${environmentName}-agent-${shortSuffix}'
var aspName            = '${environmentName}-asp-${shortSuffix}'
var backendAppName     = '${environmentName}-backend-${shortSuffix}'
var staticWebAppName   = '${environmentName}-swa-${shortSuffix}'

// Key Vault URI is deterministic from the name — used to break the
// circular dependency (keyVault needs principal IDs, services need the URI).
// environment().suffixes.keyvaultDns gives '.vault.azure.net' (cloud-agnostic).
var keyVaultUri        = 'https://${keyVaultName}${environment().suffixes.keyvaultDns}/'

// ── 1. Monitoring ─────────────────────────────────────────────
module monitoring './modules/monitoring.bicep' = {
  name: 'monitoring'
  params: {
    location: location
    tags: tags
    workspaceName: workspaceName
    appInsightsName: appInsightsName
  }
}

// ── 2. Container Registry ─────────────────────────────────────
module registry './modules/registry.bicep' = {
  name: 'registry'
  params: {
    location: location
    tags: tags
    registryName: registryName
  }
}

// ── 3. Agent Managed Identity (must exist before Key Vault grants RBAC) ──
module agentIdentity './modules/identity.bicep' = {
  name: 'agentIdentity'
  params: {
    location: location
    tags: tags
    identityName: '${agentAppName}-identity'
  }
}

// ── 4. App Service (Spring Boot) ──────────────────────────────
module backend './modules/appservice.bicep' = {
  name: 'backend'
  params: {
    location: location
    tags: union(tags, { 'azd-service-name': 'backend' })
    appServicePlanName: aspName
    appServiceName: backendAppName
    keyVaultUri: keyVaultUri
    appInsightsConnectionString: monitoring.outputs.appInsightsConnectionString
  }
}

// ── 5. Key Vault ──────────────────────────────────────────────
// Both principal IDs are now available without depending on the Container App.
module keyVault './modules/keyvault.bicep' = {
  name: 'keyVault'
  params: {
    location: location
    tags: tags
    keyVaultName: keyVaultName
    backendPrincipalId: backend.outputs.principalId
    agentPrincipalId: agentIdentity.outputs.principalId
  }
}

// ── 6. Container Apps (Python agent — internal) ───────────────
// Depends on keyVault so RBAC is assigned before Azure resolves the
// Key Vault secret references at container revision creation time.
module containerApp './modules/containerapp.bicep' = {
  name: 'containerApp'
  params: {
    location: location
    tags: union(tags, { 'azd-service-name': 'ai-agents' })
    environmentName: caEnvName
    containerAppName: agentAppName
    registryLoginServer: registry.outputs.loginServer
    registryId: registry.outputs.registryId
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    keyVaultUri: keyVaultUri
    agentIdentityId: agentIdentity.outputs.identityId
    agentPrincipalId: agentIdentity.outputs.principalId
    appInsightsConnectionString: monitoring.outputs.appInsightsConnectionString
  }
  dependsOn: [keyVault]
}

// ── 7. Static Web App ─────────────────────────────────────────
module staticWebApp './modules/staticwebapp.bicep' = {
  name: 'staticWebApp'
  params: {
    location: location
    tags: union(tags, { 'azd-service-name': 'frontend' })
    staticWebAppName: staticWebAppName
    backendAppServiceResourceId: resourceId('Microsoft.Web/sites', backendAppName)
  }
  dependsOn: [backend]
}

// ── Outputs ───────────────────────────────────────────────────
output FRONTEND_URL string                      = staticWebApp.outputs.staticWebAppUrl
output BACKEND_URL string                       = backend.outputs.appServiceUrl
output AZURE_WEBAPP_NAME string                 = backendAppName
output AGENT_FQDN string                        = containerApp.outputs.agentInternalFqdn
output AZURE_CONTAINER_REGISTRY_ENDPOINT string = registry.outputs.loginServer
output KEY_VAULT_URI string                     = keyVaultUri
output AZURE_SWA_DEPLOYMENT_TOKEN string        = staticWebApp.outputs.staticWebAppDeploymentToken
output APPINSIGHTS_CONNECTION_STRING string     = monitoring.outputs.appInsightsConnectionString
