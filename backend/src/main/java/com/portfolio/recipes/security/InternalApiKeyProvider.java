package com.portfolio.recipes.security;

import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

/**
 * Provides the internal API key used for Spring Boot → Python agent service calls.
 *
 * In Azure: value is resolved from Key Vault via spring-cloud-azure-starter-keyvault-secrets.
 * The Key Vault secret name "agent-internal-api-key" maps to property
 * "agent.service.internal-api-key" after Spring Cloud Azure's name normalisation.
 *
 * Locally: set AGENT_INTERNAL_API_KEY env var.
 */
@Slf4j
@Component
public class InternalApiKeyProvider {

    @Value("${agent.service.internal-api-key}")
    private String internalApiKey;

    public String getKey() {
        return internalApiKey;
    }

    /**
     * Constant-time comparison — prevents timing-attack key leakage.
     */
    public boolean isValid(String candidate) {
        if (candidate == null || internalApiKey == null) return false;
        if (candidate.length() != internalApiKey.length()) return false;

        int diff = 0;
        for (int i = 0; i < candidate.length(); i++) {
            diff |= candidate.charAt(i) ^ internalApiKey.charAt(i);
        }
        return diff == 0;
    }
}
