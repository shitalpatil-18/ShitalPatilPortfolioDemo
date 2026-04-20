package com.portfolio.recipes.controller;

import com.portfolio.recipes.model.AgentPayload;
import com.portfolio.recipes.model.ChatRequest;
import com.portfolio.recipes.model.ChatResponse;
import com.portfolio.recipes.service.AgentService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.Map;

@Slf4j
@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class ChatController {

    private final AgentService agentService;

    /**
     * POST /api/chat
     * Full synchronous response from the multi-agent system.
     */
    @PostMapping("/chat")
    public Mono<ResponseEntity<ChatResponse>> chat(@Valid @RequestBody ChatRequest request) {
        log.info("Chat request: session={}, intent-hint={}", request.getSessionId(), request.getMessage().substring(0, Math.min(50, request.getMessage().length())));

        AgentPayload payload = AgentPayload.builder()
                .session_id(request.getSessionId())
                .message(request.getMessage())
                .preferences(request.getPreferences())
                .build();

        return agentService.chat(payload)
                .map(ResponseEntity::ok)
                .onErrorResume(e -> {
                    log.error("Chat failed for session {}", request.getSessionId(), e);
                    return Mono.just(ResponseEntity.internalServerError().<ChatResponse>build());
                });
    }

    /**
     * GET /api/chat/stream
     * Server-Sent Events stream — agent emits progress events in real time.
     */
    @GetMapping(value = "/chat/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public Flux<String> stream(@RequestParam String sessionId,
                               @RequestParam String message,
                               @RequestParam(required = false) String preferences) {
        AgentPayload payload = AgentPayload.builder()
                .session_id(sessionId)
                .message(message)
                .preferences(preferences != null ? java.util.List.of(preferences.split(",")) : java.util.List.of())
                .build();

        return agentService.stream(payload);
    }

    /**
     * GET /api/health
     * Health check endpoint.
     */
    @GetMapping("/health")
    public ResponseEntity<Map<String, String>> health() {
        return ResponseEntity.ok(Map.of("status", "UP", "service", "recipe-assistant"));
    }

    /**
     * DELETE /api/session/{sessionId}
     * Clears conversation memory for a session in the agent service.
     */
    @DeleteMapping("/session/{sessionId}")
    public ResponseEntity<Void> clearSession(@PathVariable String sessionId) {
        log.info("Clearing session: {}", sessionId);
        // TODO: Delegate session clear to agent service
        return ResponseEntity.noContent().build();
    }
}
