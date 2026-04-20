package com.portfolio.recipes.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.portfolio.recipes.model.AgentPayload;
import com.portfolio.recipes.model.ChatResponse;
import com.portfolio.recipes.security.InternalApiKeyProvider;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okhttp3.mockwebserver.RecordedRequest;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.test.StepVerifier;

import java.io.IOException;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class AgentServiceTest {

    private MockWebServer mockWebServer;
    private AgentService agentService;
    private final ObjectMapper objectMapper = new ObjectMapper();

    private static final String TEST_API_KEY = "test-internal-key";

    @BeforeEach
    void setUp() throws IOException {
        mockWebServer = new MockWebServer();
        mockWebServer.start();

        WebClient webClient = WebClient.builder()
            .baseUrl(mockWebServer.url("/").toString())
            .defaultHeader("Content-Type", "application/json")
            .build();

        InternalApiKeyProvider keyProvider = mock(InternalApiKeyProvider.class);
        when(keyProvider.getKey()).thenReturn(TEST_API_KEY);

        agentService = new AgentService(webClient, keyProvider);
        ReflectionTestUtils.setField(agentService, "chatPath", "/chat");
        ReflectionTestUtils.setField(agentService, "streamPath", "/stream");
    }

    @AfterEach
    void tearDown() throws IOException {
        mockWebServer.shutdown();
    }

    // ---------------------------------------------------------------------------
    // chat() — happy path
    // ---------------------------------------------------------------------------

    @Test
    void chat_returnsMappedChatResponse() throws Exception {
        mockWebServer.enqueue(agentJsonResponse(Map.of(
            "session_id", "sess-1",
            "response",   "Here are some recipes!",
            "intent",     "recipe",
            "recipes",    List.of(Map.of("name", "Spinach Curry")),
            "nutrition",  Map.of("calories", 380),
            "meal_plan",  Map.of(),
            "shopping_list", List.of(),
            "agent_trace", List.of("SupervisorAgent → intent=recipe")
        )));

        AgentPayload payload = payload("sess-1", "vegan recipe", List.of("vegan"));

        ChatResponse response = agentService.chat(payload).block();

        assertThat(response).isNotNull();
        assertThat(response.getSessionId()).isEqualTo("sess-1");
        assertThat(response.getReply()).isEqualTo("Here are some recipes!");
        assertThat(response.getIntent()).isEqualTo("recipe");
        assertThat(response.getRecipes()).hasSize(1);
        assertThat(response.getNutrition()).containsEntry("calories", 380);
        assertThat(response.getAgentTrace()).contains("SupervisorAgent → intent=recipe");
    }

    @Test
    void chat_sendsInternalApiKeyHeader() throws Exception {
        mockWebServer.enqueue(agentJsonResponse(emptyAgentResponse("sess-1")));

        agentService.chat(payload("sess-1", "hello", List.of())).block();

        RecordedRequest req = mockWebServer.takeRequest();
        assertThat(req.getHeader("X-Internal-Api-Key")).isEqualTo(TEST_API_KEY);
    }

    @Test
    void chat_postsToCorrectPath() throws Exception {
        mockWebServer.enqueue(agentJsonResponse(emptyAgentResponse("sess-1")));

        agentService.chat(payload("sess-1", "hello", List.of())).block();

        RecordedRequest req = mockWebServer.takeRequest();
        assertThat(req.getMethod()).isEqualTo("POST");
        assertThat(req.getPath()).isEqualTo("/chat");
    }

    @Test
    void chat_sendsSessionIdInRequestBody() throws Exception {
        mockWebServer.enqueue(agentJsonResponse(emptyAgentResponse("sess-99")));

        agentService.chat(payload("sess-99", "hello", List.of("vegan"))).block();

        RecordedRequest req = mockWebServer.takeRequest();
        String body = req.getBody().readUtf8();
        assertThat(body).contains("sess-99");
    }

    @Test
    void chat_sendsPreferencesInRequestBody() throws Exception {
        mockWebServer.enqueue(agentJsonResponse(emptyAgentResponse("sess-1")));

        agentService.chat(payload("sess-1", "hello", List.of("vegan", "gluten-free"))).block();

        RecordedRequest req = mockWebServer.takeRequest();
        String body = req.getBody().readUtf8();
        assertThat(body).contains("vegan").contains("gluten-free");
    }

    // ---------------------------------------------------------------------------
    // chat() — field mapping edge cases
    // ---------------------------------------------------------------------------

    @Test
    void chat_handlesNullRecipesFieldGracefully() throws Exception {
        mockWebServer.enqueue(agentJsonResponse(Map.of(
            "session_id", "sess-1",
            "response", "ok",
            "intent", "general"
        )));

        ChatResponse response = agentService.chat(payload("sess-1", "hi", List.of())).block();

        assertThat(response).isNotNull();
        assertThat(response.getRecipes()).isNull();
        assertThat(response.getShoppingList()).isNull();
    }

    @Test
    void chat_handlesNonStringFieldsWithSafeString() throws Exception {
        mockWebServer.enqueue(agentJsonResponse(Map.of(
            "session_id", 12345,  // integer, not string
            "response", "ok",
            "intent", "general"
        )));

        ChatResponse response = agentService.chat(payload("sess-1", "hi", List.of())).block();

        assertThat(response).isNotNull();
        assertThat(response.getSessionId()).isEmpty(); // safeString returns "" for non-strings
    }

    // ---------------------------------------------------------------------------
    // chat() — error handling
    // ---------------------------------------------------------------------------

    @Test
    void chat_propagatesErrorOn4xxResponse() {
        mockWebServer.enqueue(new MockResponse().setResponseCode(400).setBody("{\"error\":\"bad request\"}"));

        StepVerifier.create(agentService.chat(payload("sess-1", "hello", List.of())))
            .expectErrorMatches(e -> e.getMessage().contains("400"))
            .verify();
    }

    @Test
    void chat_propagatesErrorOn5xxResponse() {
        mockWebServer.enqueue(new MockResponse().setResponseCode(503).setBody("{\"error\":\"unavailable\"}"));

        StepVerifier.create(agentService.chat(payload("sess-1", "hello", List.of())))
            .expectErrorMatches(e -> e.getMessage().contains("503"))
            .verify();
    }

    // ---------------------------------------------------------------------------
    // stream()
    // ---------------------------------------------------------------------------

    @Test
    void stream_postsToStreamPath() throws Exception {
        mockWebServer.enqueue(new MockResponse()
            .setBody("data: {\"type\":\"trace\"}\n\ndata: [DONE]\n\n")
            .addHeader("Content-Type", "text/event-stream"));

        agentService.stream(payload("sess-1", "hello", List.of())).collectList().block();

        RecordedRequest req = mockWebServer.takeRequest();
        assertThat(req.getMethod()).isEqualTo("POST");
        assertThat(req.getPath()).isEqualTo("/stream");
    }

    @Test
    void stream_sendsInternalApiKeyHeader() throws Exception {
        mockWebServer.enqueue(new MockResponse()
            .setBody("data: [DONE]\n\n")
            .addHeader("Content-Type", "text/event-stream"));

        agentService.stream(payload("sess-1", "hello", List.of())).collectList().block();

        RecordedRequest req = mockWebServer.takeRequest();
        assertThat(req.getHeader("X-Internal-Api-Key")).isEqualTo(TEST_API_KEY);
    }

    @Test
    void stream_returnsFluxOfStrings() throws Exception {
        mockWebServer.enqueue(new MockResponse()
            .setBody("line1\nline2\nline3\n")
            .addHeader("Content-Type", "text/event-stream"));

        StepVerifier.create(agentService.stream(payload("sess-1", "hello", List.of())))
            .thenConsumeWhile(s -> true)  // MockWebServer sends complete response; consume whatever arrives
            .verifyComplete();
    }

    // ---------------------------------------------------------------------------
    // Helpers
    // ---------------------------------------------------------------------------

    private AgentPayload payload(String sessionId, String message, List<String> prefs) {
        return AgentPayload.builder()
            .session_id(sessionId)
            .message(message)
            .preferences(prefs)
            .build();
    }

    private MockResponse agentJsonResponse(Object body) throws Exception {
        return new MockResponse()
            .setBody(objectMapper.writeValueAsString(body))
            .addHeader("Content-Type", "application/json");
    }

    private Map<String, Object> emptyAgentResponse(String sessionId) {
        return Map.of(
            "session_id", sessionId,
            "response", "",
            "intent", "general"
        );
    }
}
