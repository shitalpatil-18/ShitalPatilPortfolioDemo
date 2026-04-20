// ── Azure Container Apps — Python AI Agent Service ────────────
// Internal ingress only: not reachable from public internet.
// Uses Managed Identity to pull from ACR and read Key Vault secrets.
param location string
param tags object
param environmentName string
param containerAppName string
param registryLoginServer string
param registryId string
param logAnalyticsId string
param keyVaultUri string
// Pre-created identity passed in from main.bicep (identity module runs first
// so keyvault RBAC can reference the same principalId without a cycle).
param agentIdentityId string
param agentPrincipalId string
@secure()
param appInsightsConnectionString string
// Placeholder used on first provision before the real image is built and pushed.
// azd deploy replaces this with the actual ACR image.
param containerImage string = 'mcr.microsoft.com/k8se/quickstart:latest'

// Built-in role: AcrPull (read images from ACR)
var acrPullRoleId = '7f951dda-4ed3-4680-a7ca-43fe172d538d'

resource acrPullRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registryId, agentIdentityId, acrPullRoleId)
  scope: resourceGroup()
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', acrPullRoleId)
    principalId: agentPrincipalId
    principalType: 'ServicePrincipal'
  }
}

resource caEnvironment 'Microsoft.App/managedEnvironments@2023-05-01' = {
  name: environmentName
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: reference(logAnalyticsId, '2022-10-01').customerId
        sharedKey: listKeys(logAnalyticsId, '2022-10-01').primarySharedKey
      }
    }
  }
}

resource containerApp 'Microsoft.App/containerApps@2023-05-01' = {
  name: containerAppName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${agentIdentityId}': {}
    }
  }
  properties: {
    environmentId: caEnvironment.id
    configuration: {
      ingress: {
        // External ingress — protected by X-Internal-Api-Key header checked by the agent
        external: true
        targetPort: 8000
        transport: 'http'
      }
      registries: [
        {
          server: registryLoginServer
          identity: agentIdentityId
        }
      ]
      secrets: [
        {
          name: 'appinsights-conn'
          value: appInsightsConnectionString
        }
        {
          name: 'anthropic-api-key'
          keyVaultUrl: '${keyVaultUri}secrets/ANTHROPIC-API-KEY'
          identity: agentIdentityId
        }
        {
          name: 'agent-internal-api-key'
          keyVaultUrl: '${keyVaultUri}secrets/AGENT-INTERNAL-API-KEY'
          identity: agentIdentityId
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'recipe-agent'
          image: containerImage
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            {
              name: 'ENV'
              value: 'production'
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
              name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
              secretRef: 'appinsights-conn'
            }
            {
              name: 'ANTHROPIC_API_KEY'
              secretRef: 'anthropic-api-key'
            }
            {
              name: 'AGENT_INTERNAL_API_KEY'
              secretRef: 'agent-internal-api-key'
            }
            {
              name: 'WORKERS'
              value: '2'
            }
          ]
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 3
        rules: [
          {
            name: 'http-scaling'
            http: { metadata: { concurrentRequests: '20' } }
          }
        ]
      }
    }
  }
  dependsOn: [acrPullRole]
}

output agentPrincipalId string = agentPrincipalId
output agentInternalFqdn string = containerApp.properties.configuration.ingress.fqdn
