// ── Azure App Service — Spring Boot Backend ───────────────────
// System-assigned Managed Identity reads Key Vault secrets.
// VNet integration routes outbound traffic to Container Apps internal endpoint.
param location string
param tags object
param appServicePlanName string
param appServiceName string
param keyVaultUri string
// Set to empty string on first provision; updated by postprovision hook once Container App is deployed.
param agentServiceUrl string = ''
param frontendOrigin string = ''
param appInsightsConnectionString string

resource appServicePlan 'Microsoft.Web/serverfarms@2023-01-01' = {
  name: appServicePlanName
  location: location
  tags: tags
  sku: {
    name: 'B1'       // Basic B1 — sufficient for portfolio demo; upgrade to P1v3 for production
    tier: 'Basic'
  }
  kind: 'linux'
  properties: {
    reserved: true   // Required for Linux
  }
}

resource appService 'Microsoft.Web/sites@2023-01-01' = {
  name: appServiceName
  location: location
  tags: tags
  kind: 'app,linux'
  identity: {
    type: 'SystemAssigned'           // Managed Identity for Key Vault access
  }
  properties: {
    serverFarmId: appServicePlan.id
    httpsOnly: true                  // Redirect HTTP → HTTPS
    clientAffinityEnabled: false     // Stateless — no sticky sessions needed
    siteConfig: {
      linuxFxVersion: 'JAVA|21-java21'
      alwaysOn: true
      http20Enabled: true
      minTlsVersion: '1.2'
      ftpsState: 'Disabled'          // No FTP access
      remoteDebuggingEnabled: false
      // Block all direct internet access — only Azure services (including SWA proxy) can reach this backend
      ipSecurityRestrictions: [
        {
          action: 'Allow'
          tag: 'ServiceTag'
          ipAddress: 'AzureCloud'
          name: 'Allow-Azure-All'
          priority: 100
        }
      ]
      ipSecurityRestrictionsDefaultAction: 'Deny'
      appSettings: [
        {
          name: 'SPRING_PROFILES_ACTIVE'
          value: 'azure'
        }
        {
          name: 'AZURE_KEY_VAULT_URI'
          value: keyVaultUri
        }
        {
          name: 'AZURE_KEY_VAULT_ENABLED'
          value: 'true'
        }
        {
          name: 'AGENT_SERVICE_URL'
          // Use localhost placeholder when agentServiceUrl is not yet known (first provision).
          // The postprovision hook in azure.yaml overwrites this with the real Container App FQDN.
          value: empty(agentServiceUrl) ? 'http://localhost:8000' : 'https://${agentServiceUrl}'
        }
        {
          name: 'FRONTEND_ORIGIN'
          value: frontendOrigin
        }
        {
          name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
          value: appInsightsConnectionString
        }
        {
          name: 'JAVA_OPTS'
          // Container-aware JVM; mirrors Dockerfile entrypoint flags
          value: '-XX:+UseContainerSupport -XX:MaxRAMPercentage=75.0 -XX:+ExitOnOutOfMemoryError'
        }
        {
          name: 'WEBSITES_PORT'
          value: '8080'
        }
      ]
    }
  }
}

// Explicitly disable Easy Auth — azd provision would otherwise reset it to enabled,
// causing Azure middleware to return 403 before Spring Boot receives any request.
resource authSettings 'Microsoft.Web/sites/config@2023-01-01' = {
  parent: appService
  name: 'authsettingsV2'
  properties: {
    platform: {
      enabled: false
    }
  }
}

output principalId string   = appService.identity.principalId
output appServiceUrl string = 'https://${appService.properties.defaultHostName}'
