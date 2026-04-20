#!/usr/bin/env bash
set -euo pipefail

echo "=== Recipe Assistant — Secrets & Deploy ==="
echo ""

# --- Inputs ---
read -rp "Key Vault name: " KV_NAME
if [[ -z "$KV_NAME" ]]; then
  echo "ERROR: Key Vault name is required." >&2
  exit 1
fi

read -rsp "Anthropic API key (sk-ant-...): " ANTHROPIC_KEY
echo ""
if [[ -z "$ANTHROPIC_KEY" ]]; then
  echo "ERROR: Anthropic API key is required." >&2
  exit 1
fi

INTERNAL_KEY="$(openssl rand -hex 32)"
echo "Generated AGENT-INTERNAL-API-KEY: ${INTERNAL_KEY:0:8}... (saved to Key Vault)"
echo ""

# --- Step 1: Set secrets ---
echo "[1/4] Setting ANTHROPIC-API-KEY in Key Vault..."
az keyvault secret set \
  --vault-name "$KV_NAME" \
  --name ANTHROPIC-API-KEY \
  --value "$ANTHROPIC_KEY" \
  --output none

echo "[2/4] Setting AGENT-INTERNAL-API-KEY in Key Vault..."
az keyvault secret set \
  --vault-name "$KV_NAME" \
  --name AGENT-INTERNAL-API-KEY \
  --value "$INTERNAL_KEY" \
  --output none

# --- Step 2: Provision ---
echo "[3/4] Running azd provision (applies latest Bicep)..."
azd provision

# Bicep sets authsettingsV2.platform.enabled=false, but belt-and-suspenders:
# disable Easy Auth explicitly in case it was reset outside of Bicep.
WEBAPP=$(azd env get-values | grep AZURE_WEBAPP_NAME | cut -d= -f2 | tr -d '"')
RG=$(azd env get-values | grep AZURE_RESOURCE_GROUP | cut -d= -f2 | tr -d '"')
SUB=$(az account show --query id -o tsv)
echo "    Ensuring Easy Auth is disabled on $WEBAPP..."
az rest --method PUT \
  --url "https://management.azure.com/subscriptions/${SUB}/resourceGroups/${RG}/providers/Microsoft.Web/sites/${WEBAPP}/config/authsettingsV2?api-version=2022-03-01" \
  --body '{"properties":{"platform":{"enabled":false}}}' \
  --output none

# --- Step 3: Deploy ---
echo "[4/4] Running azd deploy (pushes images and JARs)..."
azd deploy

echo ""
echo "Done. Open the frontend URL from the output above."
