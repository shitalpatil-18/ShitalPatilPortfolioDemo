"""
Centralised configuration with Azure Key Vault support.

Resolution order (principle of least privilege):
  1. Azure Key Vault (Managed Identity) — production
  2. Environment variable                — local dev / CI

Usage:
    from config import get_secret
    api_key = get_secret("ANTHROPIC_API_KEY")
"""

import logging
import os

log = logging.getLogger(__name__)

_kv_client = None


def _get_kv_client():
    global _kv_client
    if _kv_client is not None:
        return _kv_client

    kv_url = os.getenv("AZURE_KEY_VAULT_URI")
    if not kv_url:
        return None

    try:
        from azure.identity import ManagedIdentityCredential, DefaultAzureCredential
        from azure.keyvault.secrets import SecretClient

        # Use ManagedIdentityCredential in Azure; fall back to DefaultAzureCredential locally
        credential = (
            ManagedIdentityCredential()
            if os.getenv("IDENTITY_ENDPOINT")          # set inside Azure Container Apps
            else DefaultAzureCredential()
        )
        _kv_client = SecretClient(vault_url=kv_url, credential=credential)
        log.info("Azure Key Vault client initialised: %s", kv_url)
    except Exception as exc:
        log.error("Failed to initialise Key Vault client: %s", exc)

    return _kv_client


def get_secret(name: str, default: str | None = None) -> str:
    """
    Retrieve a secret. Normalises name for Key Vault (underscores → hyphens).
    Falls back to environment variable if Key Vault is unavailable.
    """
    client = _get_kv_client()
    if client:
        kv_name = name.lower().replace("_", "-")
        try:
            return client.get_secret(kv_name).value
        except Exception as exc:
            log.warning("Key Vault lookup failed for '%s': %s — falling back to env", kv_name, exc)

    value = os.getenv(name, default)
    if value is None:
        raise RuntimeError(f"Required secret '{name}' not found in Key Vault or environment.")
    return value
