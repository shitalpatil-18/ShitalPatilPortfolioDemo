# Deploying to Azure — Step-by-Step Guide

This project deploys three services to Azure using pre-built Bicep infrastructure and the Azure Developer CLI (`azd`).

## Azure Services Used

| Service | Azure Target | Why |
|---------|-------------|-----|
| Frontend (Angular 19) | **Azure Static Web Apps** (Standard) | CDN-backed, global edge delivery, linked backend support |
| Backend (Spring Boot) | **Azure App Service** (B1 Linux) | Managed Java runtime, auto-scaling, easy JAR deploy |
| AI Agents (Python FastAPI) | **Azure Container Apps** | Container-native, scales to zero |
| Secrets | **Azure Key Vault** | Managed Identity access — no credentials stored in code |
| Docker images | **Azure Container Registry** (Basic) | Private registry integrated with Container Apps |
| Monitoring | **Application Insights + Log Analytics** | Traces, logs, performance metrics |

> **Security note:** Direct internet access to the App Service backend is blocked via Azure IP restrictions — only Azure-internal traffic (including the SWA proxy) is allowed. The AI agent service is protected by an internal API key (`X-Internal-Api-Key` header).

> **Tested region:** `centralus`. The `eastus` region was attempted first but caused SKU availability issues with Azure Container Registry. Use `centralus` unless you verify SKU availability in your target region.

---

## Prerequisites

```bash
# Azure CLI
brew install azure-cli             # macOS
# https://learn.microsoft.com/cli/azure/install-azure-cli

# Azure Developer CLI (azd)
brew tap azure/azd && brew install azd
# https://aka.ms/azd-install

# Java 21 + Maven (for backend JAR build)
brew install openjdk@21 maven

# Docker Desktop — only needed if NOT using remoteBuild
# The AI agents container builds remotely in ACR by default (remoteBuild: true in azure.yaml)
# so local Docker is NOT required unless you change that setting.
# https://www.docker.com/products/docker-desktop/

# Verify installs
az --version
azd version
java -version
mvn -version
```

---

## Option A — One-Command Deploy (Recommended)

### Step 1 — Log in to Azure

```bash
azd auth login          # opens browser for Azure login
az login                # also log in with the Azure CLI (needed for Key Vault setup)
```

### Step 2 — Create azd environment

> **Important:** The environment name must be **≤ 16 characters**. Azure Key Vault names are derived from it and have a 24-character limit. Names like `recipe-assistant-prod` (20 chars) will fail validation.

```bash
# Good — 13 characters
azd env new recipe-ai-prod

# Set the deployment region — use centralus (tested and verified)
azd env set AZURE_LOCATION centralus
```

### Step 3 — Provision infrastructure

```bash
azd provision
```

This creates all Azure resources (ACR, Container Apps, App Service, Key Vault, Static Web App). Expect **3–5 minutes**.

> **First-time provision only:** The Container App is deployed with a public placeholder image (`mcr.microsoft.com/k8se/quickstart:latest`). The real agent image is pushed in `azd deploy` (Step 5).

### Step 4 — Set real secrets in Key Vault

`azd provision` creates both secrets with a placeholder value so the Container App can start. **Replace them with real values before running `azd deploy`.**

Key Vault secret names use **hyphens** (not underscores).

```bash
# Find your Key Vault name from the provision output
KV_NAME=$(azd env get-values | grep KEY_VAULT_URI | sed 's|.*https://||; s|\.vault.*||')

# Grant yourself permission to write secrets
az role assignment create \
  --role "Key Vault Secrets Officer" \
  --assignee "$(az ad signed-in-user show --query id -o tsv)" \
  --scope "$(az keyvault show --name "$KV_NAME" --query id -o tsv)"

# RBAC propagation takes ~60 seconds — do not skip this wait
sleep 60

# Overwrite the placeholders with real values
az keyvault secret set \
  --vault-name "$KV_NAME" \
  --name ANTHROPIC-API-KEY \
  --value "sk-ant-your-real-key-here"

az keyvault secret set \
  --vault-name "$KV_NAME" \
  --name AGENT-INTERNAL-API-KEY \
  --value "$(openssl rand -hex 32)"
```

### Step 5 — Deploy all services

```bash
azd deploy
```

This:
1. Compiles the Spring Boot JAR and deploys it to App Service
2. Builds the AI agents Docker image in ACR and updates the Container App
3. Builds the Angular app (`ng build`) and deploys the output to Static Web App

Expect **5–10 minutes** on first run.

### Step 6 — Verify App Service settings were applied

The `postprovision` hook in `azure.yaml` automatically sets `FRONTEND_ORIGIN` and `AGENT_SERVICE_URL` on the App Service. Verify both were applied:

```bash
WEBAPP=$(azd env get-values | grep AZURE_WEBAPP_NAME | cut -d= -f2 | tr -d '"')
RG=$(azd env get-values | grep AZURE_RESOURCE_GROUP | cut -d= -f2 | tr -d '"')

az webapp config appsettings list \
  --name "$WEBAPP" --resource-group "$RG" \
  --query "[?name=='FRONTEND_ORIGIN' || name=='AGENT_SERVICE_URL'].{name:name,value:value}" \
  -o table
```

If either is missing or wrong, set manually:
```bash
FRONTEND_URL=$(azd env get-values | grep FRONTEND_URL | cut -d= -f2 | tr -d '"')
AGENT_FQDN=$(azd env get-values | grep AGENT_FQDN | cut -d= -f2 | tr -d '"')

az webapp config appsettings set \
  --name "$WEBAPP" --resource-group "$RG" \
  --settings \
    "FRONTEND_ORIGIN=$FRONTEND_URL" \
    "AGENT_SERVICE_URL=https://$AGENT_FQDN"
```

### Step 7 — Verify the deployment

```bash
SWA_URL=$(azd env get-values | grep FRONTEND_URL | cut -d= -f2 | tr -d '"')
AGENT_FQDN=$(azd env get-values | grep AGENT_FQDN | cut -d= -f2 | tr -d '"')

# Backend health via SWA proxy (direct access is blocked — 403 is expected on direct call)
curl "$SWA_URL/api/health"
# Expected: {"status":"UP"}

# AI agent health (has external ingress — directly reachable)
curl "https://$AGENT_FQDN/health"
# Expected: {"status":"UP","service":"recipe-agent-service"}

# Open the app in browser
open "$SWA_URL"
```

### Subsequent deploys (code changes only)

```bash
azd deploy              # redeploy all services
azd deploy backend
azd deploy ai-agents
```

> **Note:** `azd deploy frontend` requires Docker to be running (azd checks container tools even for non-container services).
> Use the frontend-only workflow below instead — it's faster and has no Docker dependency.

---

### Frontend-only deploy (recommended for UI changes)

This approach uses the Azure Static Web Apps CLI directly — no Docker, no `azd provision` check.

#### Step 1 — One-time: find and save your resource details

```bash
# Ensure you are on the correct Azure subscription
az account set --subscription <your-subscription-id>

# List subscriptions if you are unsure which one
az account list --query "[].{name:name, id:id}" -o table

# Find your resource group and Static Web App name
az staticwebapp list \
  --query "[].{name:name, resourceGroup:resourceGroup, url:defaultHostname}" \
  -o table

# Save them into the azd environment (run once — values persist in .azure/)
azd env set AZURE_SUBSCRIPTION_ID <subscription-id>
azd env set AZURE_RESOURCE_GROUP  <resource-group-name>
azd env set AZURE_SWA_NAME        <swa-name-from-table-above>
```

#### Step 2 — Deploy frontend

```bash
# Read saved values
RG=$(azd env get-values | grep AZURE_RESOURCE_GROUP | cut -d= -f2 | tr -d '"')
SWA=$(azd env get-values | grep AZURE_SWA_NAME      | cut -d= -f2 | tr -d '"')

# Get deployment token (never hardcode this — fetch it fresh each time)
SWA_TOKEN=$(az staticwebapp secrets list \
  --name "$SWA" \
  --resource-group "$RG" \
  --query "properties.apiKey" -o tsv)

# Build and deploy
cd frontend-ng
npx ng build --configuration production
swa deploy ./dist/frontend-ng/browser \
  --deployment-token "$SWA_TOKEN" \
  --env production
cd ..
```

Verify the deploy:
```bash
SWA_URL=$(az staticwebapp show \
  --name "$SWA" --resource-group "$RG" \
  --query defaultHostname -o tsv)
echo "Live at: https://$SWA_URL"
open "https://$SWA_URL"
```

---

## Option B — Manual Step-by-Step (Azure CLI)

### Step 1 — Log in and create a Resource Group

```bash
az login

# Use centralus — verified working region
az group create \
  --name recipe-assistant-rg \
  --location centralus
```

---

### Step 2 — Key Vault

```bash
# Create Key Vault (soft-delete is always enabled; purge protection left off for demo)
az keyvault create \
  --name recipe-assistant-kv \
  --resource-group recipe-assistant-rg \
  --location centralus \
  --enable-rbac-authorization true

# Grant yourself Secrets Officer
az role assignment create \
  --role "Key Vault Secrets Officer" \
  --assignee "$(az ad signed-in-user show --query id -o tsv)" \
  --scope "$(az keyvault show --name recipe-assistant-kv --query id -o tsv)"

# Add secrets (names must use hyphens, not underscores)
az keyvault secret set --vault-name recipe-assistant-kv \
  --name ANTHROPIC-API-KEY --value "sk-ant-..."

INTERNAL_KEY=$(openssl rand -hex 32)
az keyvault secret set --vault-name recipe-assistant-kv \
  --name AGENT-INTERNAL-API-KEY --value "$INTERNAL_KEY"
```

---

### Step 3 — Container Registry and AI Agents

#### 3a — Create Azure Container Registry (Basic SKU)

```bash
az acr create \
  --name recipeassistantacr \
  --resource-group recipe-assistant-rg \
  --sku Basic \
  --admin-enabled false

ACR_SERVER=$(az acr show --name recipeassistantacr --query loginServer -o tsv)
```

#### 3b — Build and push the Docker image

```bash
# Build directly in ACR — no local Docker required
az acr build \
  --registry recipeassistantacr \
  --image recipe-agent:latest \
  ./ai-agents
```

#### 3c — Create a Container Apps Environment

```bash
az containerapp env create \
  --name recipe-assistant-env \
  --resource-group recipe-assistant-rg \
  --location centralus
```

#### 3d — Create the Container App (external ingress)

> **Note:** The Container App uses **external ingress** protected by `X-Internal-Api-Key`. VNet integration is not configured, so internal ingress would prevent the App Service from reaching it.

```bash
az containerapp create \
  --name recipe-ai-agents \
  --resource-group recipe-assistant-rg \
  --environment recipe-assistant-env \
  --image $ACR_SERVER/recipe-agent:latest \
  --registry-server $ACR_SERVER \
  --registry-identity system \
  --target-port 8000 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 3 \
  --cpu 0.5 \
  --memory 1.0Gi \
  --secrets \
    anthropic-key=keyvaultref:$(az keyvault secret show --vault-name recipe-assistant-kv --name ANTHROPIC-API-KEY --query id -o tsv) \
    internal-key=keyvaultref:$(az keyvault secret show --vault-name recipe-assistant-kv --name AGENT-INTERNAL-API-KEY --query id -o tsv) \
  --env-vars \
    ANTHROPIC_API_KEY=secretref:anthropic-key \
    AGENT_INTERNAL_API_KEY=secretref:internal-key \
    MODEL_NAME=claude-sonnet-4-6 \
    ENV=production

# Get the public FQDN
AGENT_FQDN=$(az containerapp show \
  --name recipe-ai-agents \
  --resource-group recipe-assistant-rg \
  --query properties.configuration.ingress.fqdn -o tsv)
# e.g. recipe-ai-agents.kindsand-xxxx.centralus.azurecontainerapps.io
```

---

### Step 4 — Backend (Azure App Service)

#### 4a — Create App Service Plan (Linux B1)

```bash
az appservice plan create \
  --name recipe-assistant-plan \
  --resource-group recipe-assistant-rg \
  --sku B1 \
  --is-linux
```

#### 4b — Create the Web App (Java 21) with Managed Identity

```bash
az webapp create \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg \
  --plan recipe-assistant-plan \
  --runtime "JAVA:21-java21" \
  --assign-identity [system]
```

#### 4c — Grant backend access to Key Vault

```bash
BACKEND_PRINCIPAL=$(az webapp identity show \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg \
  --query principalId -o tsv)

az role assignment create \
  --role "Key Vault Secrets User" \
  --assignee "$BACKEND_PRINCIPAL" \
  --scope "$(az keyvault show --name recipe-assistant-kv --query id -o tsv)"
```

#### 4d — Configure App Settings

```bash
FRONTEND_ORIGIN="https://recipe-assistant-frontend.azurestaticapps.net"  # update after SWA deploy

az webapp config appsettings set \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg \
  --settings \
    AGENT_SERVICE_URL="https://$AGENT_FQDN" \
    FRONTEND_ORIGIN="$FRONTEND_ORIGIN" \
    AZURE_KEY_VAULT_ENABLED="true" \
    AZURE_KEY_VAULT_URI="https://recipe-assistant-kv.vault.azure.net/" \
    SPRING_PROFILES_ACTIVE="azure" \
    WEBSITES_PORT="8080"

az webapp update \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg \
  --https-only true

az webapp config set \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg \
  --ftps-state Disabled \
  --min-tls-version 1.2
```

#### 4e — Restrict direct internet access (allow Azure traffic only)

```bash
az webapp config access-restriction add \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg \
  --rule-name "Allow-Azure-All" \
  --action Allow \
  --service-tag AzureCloud \
  --priority 100

az webapp config access-restriction set \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg \
  --default-action Deny
```

#### 4f — Disable App Service Authentication (Easy Auth)

> **Important:** If Easy Auth is enabled (it may be on by default in some portal flows), it will block all requests before they reach Spring Boot — even with correct CORS settings.

```bash
az webapp auth update \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg \
  --enabled false
```

#### 4g — Build and deploy the JAR

```bash
cd backend
mvn clean package -DskipTests

az webapp deploy \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg \
  --src-path target/recipes-0.0.1-SNAPSHOT.jar \
  --type jar

cd ..
```

Verify:
```bash
# Direct access is blocked — test via SWA proxy after Step 5
curl https://recipe-assistant-backend.azurewebsites.net/api/health
# Expected: 403 (direct internet access is blocked)
```

---

### Step 5 — Frontend (Azure Static Web Apps)

> **Note:** The `Free` SKU does not support linked backends. Use `Standard`.

```bash
az staticwebapp create \
  --name recipe-assistant-frontend \
  --resource-group recipe-assistant-rg \
  --location centralus \
  --sku Standard

# Link App Service as the /api/* backend
az staticwebapp backends set \
  --name recipe-assistant-frontend \
  --resource-group recipe-assistant-rg \
  --backend-resource-id "$(az webapp show \
      --name recipe-assistant-backend \
      --resource-group recipe-assistant-rg \
      --query id -o tsv)" \
  --backend-region centralus

# Build the Angular app
cd frontend-ng
npm ci
npx ng build --configuration production
cd ..

# Deploy the Angular build output
SWA_TOKEN=$(az staticwebapp secrets list \
  --name recipe-assistant-frontend \
  --query properties.apiKey -o tsv)

npm install -g @azure/static-web-apps-cli

swa deploy ./frontend-ng/dist/frontend-ng/browser \
  --deployment-token "$SWA_TOKEN" \
  --env production

# Get the URL
SWA_URL=$(az staticwebapp show \
  --name recipe-assistant-frontend \
  --resource-group recipe-assistant-rg \
  --query defaultHostname -o tsv)

echo "Frontend: https://$SWA_URL"
```

---

### Step 6 — Update CORS on the Backend

```bash
az webapp config appsettings set \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg \
  --settings "FRONTEND_ORIGIN=https://$SWA_URL"

az webapp restart \
  --name recipe-assistant-backend \
  --resource-group recipe-assistant-rg
```

---

### Step 7 — Verify the Full Stack

```bash
# Frontend loads (opens browser)
open "https://$SWA_URL"

# API health via SWA proxy (direct backend access is blocked)
curl "https://$SWA_URL/api/health"
# Expected: {"status":"UP"}

# AI agent health (direct — agent has external ingress)
curl "https://$AGENT_FQDN/health"
# Expected: {"status":"UP","service":"recipe-agent-service"}
```

---

## Known Issues and Troubleshooting

### Environment name too long
`azd provision` fails with: *"Length of the value should be less than or equal to '16'"*

Key Vault names are derived from `environmentName`. Keep it **≤ 16 characters**.
```bash
azd env new recipeai-prod   # 13 chars — good
# NOT: recipe-assistant-prod  # 20 chars — fails
```

### ACR Basic SKU not supported
Some Azure subscriptions (including student/sponsored subscriptions) do not allow the `Basic` ACR tier. If provisioning fails with an ACR SKU error, update [infra/modules/registry.bicep](infra/modules/registry.bicep) to use `Standard` instead.

### Static Web App Free SKU rejected
`Free` SKU does not support linked backends (required for the `/api/*` proxy). The Bicep template uses `Standard`. Do not downgrade.

### Key Vault soft-delete conflict
*"A soft-deleted resource is causing a deployment conflict"*

If a Key Vault with the same name was previously deleted, it enters a soft-delete retention period. Purge it first:
```bash
az keyvault purge --name <kv-name> --location centralus
```
If purge protection was enabled on the old vault, purging is not possible. In that case, use a different environment name (which generates a different Key Vault name).

### App Service returns 403 — Easy Auth enabled
If `/api/health` returns `403` with header `x-ms-middleware-request-id`, Easy Auth is enabled and blocking all requests before Spring Boot sees them.

The Bicep template now explicitly disables Easy Auth via the `authsettingsV2` config resource, so `azd provision` will keep it off automatically.

If it still occurs (e.g. on an older deployment), disable via REST API (`az webapp auth update` returns Bad Request on some tenants):
```bash
az rest --method PUT \
  --url "https://management.azure.com/subscriptions/$(az account show --query id -o tsv)/resourceGroups/<rg>/providers/Microsoft.Web/sites/<app-name>/config/authsettingsV2?api-version=2022-03-01" \
  --body '{"properties":{"platform":{"enabled":false}}}'
```

### App Service returns 500 — Key Vault secrets not set
The Spring Boot app fails to start if Key Vault is enabled but secrets are missing. Symptoms: App Service shows `Running` state but all API calls return `500` or Azure-middleware `403`.

Check secrets exist:
```bash
az keyvault secret list --vault-name <kv-name> --query "[].name" -o table
```

Required secrets (hyphens, not underscores):
- `ANTHROPIC-API-KEY`
- `AGENT-INTERNAL-API-KEY`

### CORS error from browser — FRONTEND_ORIGIN not set
If `FRONTEND_ORIGIN` is empty (`""`), the backend rejects all cross-origin browser requests.

The `postprovision` hook in `azure.yaml` sets it automatically. If it wasn't applied:
```bash
az webapp config appsettings set \
  --name <app-name> --resource-group <rg> \
  --settings "FRONTEND_ORIGIN=https://<your-swa>.azurestaticapps.net"
```

### Container App startup crash — ANTHROPIC_API_KEY is None
The Python agents are instantiated at **module load time**. If `ANTHROPIC_API_KEY` is not available as an environment variable at startup, the app crashes immediately.

The Bicep template creates placeholder secrets at provision time and injects them via Key Vault secret references. If the agent crashes, check:
1. Real secrets were set in Step 4 (not still `placeholder-replace-with-real-key`)
2. The Container App's managed identity has `Key Vault Secrets User` role — verify with:
   ```bash
   az keyvault secret list --vault-name <kv-name> --query "[].name" -o table
   ```
3. Restart the Container App revision after updating secrets:
   ```bash
   az containerapp revision restart --name <app-name> --resource-group <rg> --revision <revision-name>
   ```

### Container App image not found on first provision
*"manifest tagged by 'latest' is not found"*

On first provision, no image exists in ACR yet. The Bicep template deploys a public placeholder image (`mcr.microsoft.com/k8se/quickstart:latest`). Run `azd deploy` after `azd provision` to push the real image.

---

## Environment Variables Reference

### Backend (App Service — App Settings)

| Setting | Description |
|---------|-------------|
| `AGENT_SERVICE_URL` | External FQDN of the Container App (`https://...azurecontainerapps.io`) |
| `FRONTEND_ORIGIN` | Static Web Apps URL for CORS (set by postprovision hook) |
| `AZURE_KEY_VAULT_ENABLED` | `true` in production |
| `AZURE_KEY_VAULT_URI` | `https://<name>.vault.azure.net/` |
| `SPRING_PROFILES_ACTIVE` | `azure` |
| `WEBSITES_PORT` | `8080` |

### AI Agents (Container App — injected from Key Vault secret refs)

| Variable | Description |
|----------|-------------|
| `ANTHROPIC_API_KEY` | Claude API key — injected from Key Vault |
| `AGENT_INTERNAL_API_KEY` | Shared secret — injected from Key Vault |
| `MODEL_NAME` | `claude-sonnet-4-6` |
| `ENV` | `production` |

---

## Clean Start (Tear Down + Re-deploy)

If a previous provision failed partway through, tear down completely before retrying to avoid resource conflicts.

```bash
# 1. Tear down all resources and purge soft-deleted Key Vault
azd down --purge --force

# 2. Create a fresh environment (same name is fine after purge)
azd env new recipe-ai-prod
azd env set AZURE_LOCATION centralus

# 3. Log in (if session expired)
azd auth login
az login

# 4. Provision fresh
azd provision
```

Then follow Steps 4–7 of Option A above.

---

## Tear Down

```bash
# Using azd (also purges soft-deleted Key Vault)
azd down --purge

# Using Azure CLI
az group delete --name recipe-assistant-rg --yes --no-wait
# Then purge the Key Vault (soft-delete retention would otherwise block re-deploy with same name)
az keyvault purge --name <kv-name> --location centralus
```
