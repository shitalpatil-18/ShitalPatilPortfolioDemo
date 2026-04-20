# Security Architecture

## Principle of Least Privilege

Every component has exactly the access it needs — nothing more.

---

## Trust Zones

```
┌──────────────────────────────────────────────────────────┐
│  Public Internet                                          │
│                                                          │
│   Browser ──HTTPS──► Azure Static Web Apps (Frontend)   │
│                              │ /api/* proxy              │
│                              ▼                           │
│          Azure App Service (Spring Boot — HTTPS only)    │
│                              │ X-Internal-Api-Key        │
│                   ┌──────────┘                           │
│  Internal         │                                      │
│  (VNet only)      ▼                                      │
│         Azure Container Apps (Python Agents)             │
│                   │ Managed Identity                     │
│                   ▼                                      │
│         Azure Key Vault   Azure Container Registry       │
└──────────────────────────────────────────────────────────┘
```

---

## Security Controls by Layer

### Frontend (Azure Static Web Apps — Angular 19)
| Control | Implementation |
|---------|----------------|
| CSP | `staticwebapp.config.json` global headers — `default-src 'none'`, no `unsafe-inline` |
| No XSS | Angular template binding uses safe DOM APIs — no `innerHTML`; `DomSanitizer` for any dynamic HTML |
| HTTPS | Enforced at CDN edge; HSTS `max-age=63072000; preload` |
| Clickjacking | `X-Frame-Options: DENY`, `frame-ancestors 'none'` |
| Input sanitisation | Control characters stripped; max 1,000 chars before any API call (in `ChatComponent.send()`) |
| Session IDs | Generated with `crypto.randomUUID()` in `SessionService` — cryptographically random |

### Spring Boot Backend (Azure App Service)
| Control | Implementation |
|---------|----------------|
| Security headers | `SecurityConfig.java` — HSTS, CSP, X-Frame-Options, Referrer-Policy, Permissions-Policy |
| Rate limiting | `RateLimitingFilter.java` — 20 req/min per IP (Bucket4j token bucket) |
| CORS | Strict origin whitelist from `application.yml`; no wildcard |
| Input validation | `@Valid` + Jakarta Validation on all request bodies |
| Outbound auth | `X-Internal-Api-Key` header on every call to Python agent service |
| Secrets | Azure Key Vault via `spring-cloud-azure-starter-keyvault-secrets` + Managed Identity |
| Session | Stateless (`SessionCreationPolicy.STATELESS`); no cookies |
| TLS | `httpsOnly: true`; `minTlsVersion: 1.2`; FTP disabled |
| Error messages | Generic errors returned to clients; details logged server-side only |

### Python AI Agent Service (Azure Container Apps)
| Control | Implementation |
|---------|----------------|
| Network isolation | Internal ingress only — no public internet exposure |
| API key | `SecurityMiddleware` validates `X-Internal-Api-Key` using `hmac.compare_digest` (constant-time) |
| Content-Type | Enforced on POST/PUT — rejects non-JSON |
| Request size | 64 KB max body limit |
| Security headers | Added to every response in middleware |
| Secrets | Azure Key Vault via `azure-identity` `ManagedIdentityCredential` |
| Docs UI | Disabled in production (`docs_url=None`) |
| Logging | `DEBUG` disabled; PII/prompt content never logged |

### Azure Infrastructure
| Control | Implementation |
|---------|----------------|
| No stored credentials | Managed Identity everywhere — no API keys in config files or env vars in Azure |
| Key Vault RBAC | Each service gets `Key Vault Secrets User` (read-only) scoped to its own identity only |
| ACR access | `AcrPull` role via Managed Identity; admin user disabled |
| Container runtime | Non-root user (`appuser`); `cap_drop: ALL`; `no-new-privileges: true` |
| CI/CD auth | OIDC Workload Identity Federation — no stored Azure credentials in GitHub |
| Docker images | Multi-stage builds; no dev dependencies in runtime image |

---

## Secrets Inventory

| Secret | Stored In | Accessed By |
|--------|-----------|-------------|
| `ANTHROPIC_API_KEY` | Azure Key Vault | Python agent service (Managed Identity) |
| `AGENT_INTERNAL_API_KEY` | Azure Key Vault | Spring Boot (Managed Identity) + Python (Managed Identity) |
| `AZURE_SWA_DEPLOYMENT_TOKEN` | GitHub Secret | GitHub Actions (deploy-frontend job only) |
| `AZURE_CLIENT_ID / TENANT_ID / SUBSCRIPTION_ID` | GitHub Secret | GitHub Actions OIDC (no long-lived credential) |

---

## Local Development

1. Copy `.env.example` → `.env`
2. Generate a strong internal API key: `openssl rand -hex 32`
3. **Never** commit `.env` — it is in `.gitignore`
4. The Python agent service is not port-exposed in `docker-compose.yml` (mirrors Azure isolation)

---

## What Is NOT In Scope (Portfolio Demo)

- **WAF** — Add Azure Front Door + WAF rules before production
- **DDoS** — Azure DDoS Standard recommended for production
- **Private endpoints** — Key Vault and ACR should use private endpoints in production
- **Vulnerability scanning** — Add Trivy or Microsoft Defender for Containers to CI
- **Penetration testing** — Engage a security team before public launch
