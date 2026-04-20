package com.portfolio.recipes.service;

import com.portfolio.recipes.model.AgentPayload;
import com.portfolio.recipes.model.ChatResponse;
import com.portfolio.recipes.security.InternalApiKeyProvider;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.List;
import java.util.Map;

/**
 * Calls the Python LangGraph agent service.
 * Every outbound request carries X-Internal-Api-Key — validated by the Python service.
 * The agent service is NOT publicly reachable (Azure VNet internal ingress).
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class AgentService {

    private final WebClient agentWebClient;
    private final InternalApiKeyProvider apiKeyProvider;

    @Value("${agent.service.chat-path}")
    private String chatPath;

    @Value("${agent.service.stream-path}")
    private String streamPath;

    public Mono<ChatResponse> chat(AgentPayload payload) {
        log.info("Agent call: session={}", payload.getSession_id());

        return agentWebClient.post()
                .uri(chatPath)
                .header("X-Internal-Api-Key", apiKeyProvider.getKey())
                .bodyValue(payload)
                .retrieve()
                .onStatus(
                    status -> status.is4xxClientError() || status.is5xxServerError(),
                    resp -> resp.bodyToMono(String.class)
                            .map(body -> new RuntimeException("Agent service error (status " + resp.statusCode() + ")"))
                )
                .bodyToMono(Map.class)
                .map(this::mapToResponse)
                .doOnError(e -> log.error("Agent service call failed for session {}", payload.getSession_id()));
    }

    public Flux<String> stream(AgentPayload payload) {
        return agentWebClient.post()
                .uri(streamPath)
                .header("X-Internal-Api-Key", apiKeyProvider.getKey())
                .bodyValue(payload)
                .retrieve()
                .bodyToFlux(String.class)
                .doOnError(e -> log.error("Agent stream failed for session {}", payload.getSession_id()));
    }

    @SuppressWarnings("unchecked")
    private ChatResponse mapToResponse(Map<?, ?> raw) {
        return ChatResponse.builder()
                .sessionId(safeString(raw, "session_id"))
                .reply(safeString(raw, "response"))
                .intent(safeString(raw, "intent"))
                .recipes((List<Map<String, Object>>) raw.get("recipes"))
                .nutrition((Map<String, Object>) raw.get("nutrition"))
                .mealPlan((Map<String, Object>) raw.get("meal_plan"))
                .shoppingList((List<String>) raw.get("shopping_list"))
                .agentTrace((List<String>) raw.get("agent_trace"))
                .build();
    }

    private String safeString(Map<?, ?> map, String key) {
        Object val = map.get(key);
        return val instanceof String s ? s : "";
    }
}
