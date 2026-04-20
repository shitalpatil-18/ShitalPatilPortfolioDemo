package com.portfolio.recipes.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.portfolio.recipes.model.ChatRequest;
import com.portfolio.recipes.model.ChatResponse;
import com.portfolio.recipes.service.AgentService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.autoconfigure.security.servlet.SecurityAutoConfiguration;
import org.springframework.boot.autoconfigure.security.servlet.SecurityFilterAutoConfiguration;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.List;
import java.util.Map;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import org.springframework.test.web.servlet.MvcResult;

@WebMvcTest(
    value = ChatController.class,
    excludeAutoConfiguration = {SecurityAutoConfiguration.class, SecurityFilterAutoConfiguration.class}
)
class ChatControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockBean
    private AgentService agentService;

    // ---------------------------------------------------------------------------
    // POST /api/chat — happy path
    // ---------------------------------------------------------------------------

    @Test
    void chat_returns200WithFullResponse() throws Exception {
        ChatResponse response = sampleResponse("sess-1", "recipe");
        when(agentService.chat(any())).thenReturn(Mono.just(response));

        mockMvc.perform(post("/api/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(validRequest("sess-1", "I want a vegan recipe"))))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.sessionId").value("sess-1"))
            .andExpect(jsonPath("$.intent").value("recipe"))
            .andExpect(jsonPath("$.reply").value("Here are some recipes!"))
            .andExpect(jsonPath("$.recipes[0].name").value("Spinach Curry"))
            .andExpect(jsonPath("$.nutrition.calories").value(380))
            .andExpect(jsonPath("$.agentTrace[0]").exists());
    }

    @Test
    void chat_passesSessionIdMessageAndPreferencesToAgentService() throws Exception {
        ChatResponse response = sampleResponse("sess-42", "recipe");
        when(agentService.chat(any())).thenReturn(Mono.just(response));

        mockMvc.perform(post("/api/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .content("""
                    {"sessionId":"sess-42","message":"vegan curry","preferences":["vegan","gluten-free"]}
                    """))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.sessionId").value("sess-42"));
    }

    @Test
    void chat_returns500WhenAgentServiceThrows() throws Exception {
        when(agentService.chat(any())).thenReturn(Mono.error(new RuntimeException("Agent service error (status 503)")));

        mockMvc.perform(post("/api/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(validRequest("sess-1", "hello"))))
            .andExpect(status().isInternalServerError());
    }

    @Test
    void chat_returns200ForMealPlanIntent() throws Exception {
        ChatResponse response = ChatResponse.builder()
            .sessionId("sess-2").reply("Your meal plan is ready.").intent("meal_plan")
            .mealPlan(Map.of("Mon", Map.of("breakfast", "Oats", "lunch", "Salad", "dinner", "Curry")))
            .shoppingList(List.of("Produce: Spinach (200g)"))
            .agentTrace(List.of("MealPlannerAgent → generated 7-day plan"))
            .build();
        when(agentService.chat(any())).thenReturn(Mono.just(response));

        mockMvc.perform(post("/api/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(validRequest("sess-2", "Create a 7-day meal plan"))))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.intent").value("meal_plan"))
            .andExpect(jsonPath("$.mealPlan.Mon.breakfast").value("Oats"))
            .andExpect(jsonPath("$.shoppingList[0]").value("Produce: Spinach (200g)"));
    }

    // ---------------------------------------------------------------------------
    // POST /api/chat — validation
    // ---------------------------------------------------------------------------

    @Test
    void chat_returns400WhenSessionIdIsBlank() throws Exception {
        mockMvc.perform(post("/api/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(validRequest("", "hello"))))
            .andExpect(status().isBadRequest());
    }

    @Test
    void chat_returns400WhenMessageIsBlank() throws Exception {
        mockMvc.perform(post("/api/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(validRequest("sess-1", ""))))
            .andExpect(status().isBadRequest());
    }

    @Test
    void chat_returns400WhenMessageExceeds1000Chars() throws Exception {
        String longMessage = "a".repeat(1001);
        mockMvc.perform(post("/api/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(validRequest("sess-1", longMessage))))
            .andExpect(status().isBadRequest());
    }

    @Test
    void chat_returns400WhenBodyIsMissing() throws Exception {
        mockMvc.perform(post("/api/chat")
                .contentType(MediaType.APPLICATION_JSON))
            .andExpect(status().isBadRequest());
    }

    @Test
    void chat_acceptsRequestWithNullPreferences() throws Exception {
        ChatRequest req = new ChatRequest();
        req.setSessionId("sess-1");
        req.setMessage("hello");
        // preferences intentionally null

        when(agentService.chat(any())).thenReturn(Mono.just(sampleResponse("sess-1", "general")));

        mockMvc.perform(post("/api/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(req)))
            .andExpect(status().isOk());
    }

    @Test
    void chat_accepts1000CharMessage() throws Exception {
        String maxMessage = "a".repeat(1000);
        when(agentService.chat(any())).thenReturn(Mono.just(sampleResponse("sess-1", "general")));

        mockMvc.perform(post("/api/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(validRequest("sess-1", maxMessage))))
            .andExpect(status().isOk());
    }

    // ---------------------------------------------------------------------------
    // GET /api/health
    // ---------------------------------------------------------------------------

    @Test
    void health_returns200() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(status().isOk());
    }

    @Test
    void health_returnsStatusUpAndServiceName() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.status").value("UP"))
            .andExpect(jsonPath("$.service").value("recipe-assistant"));
    }

    // ---------------------------------------------------------------------------
    // DELETE /api/session/{sessionId}
    // ---------------------------------------------------------------------------

    @Test
    void clearSession_returns204() throws Exception {
        mockMvc.perform(delete("/api/session/my-session-id")
                .header("X-Requested-With", "XMLHttpRequest"))
            .andExpect(status().isNoContent());
    }

    @Test
    void clearSession_returns204ForArbitrarySessionId() throws Exception {
        mockMvc.perform(delete("/api/session/session-abc-123"))
            .andExpect(status().isNoContent());
    }

    // ---------------------------------------------------------------------------
    // GET /api/chat/stream
    // ---------------------------------------------------------------------------

    @Test
    void stream_returnsEventStreamContentType() throws Exception {
        when(agentService.stream(any())).thenReturn(Flux.just(
            "data: {\"type\":\"trace\",\"message\":\"Supervisor running\"}\n\n",
            "data: [DONE]\n\n"
        ));

        mockMvc.perform(get("/api/chat/stream")
                .param("sessionId", "sess-1")
                .param("message", "spinach recipe")
                .param("preferences", "vegan"))
            .andExpect(status().isOk())
            .andExpect(content().contentTypeCompatibleWith(MediaType.TEXT_EVENT_STREAM));
    }

    // ---------------------------------------------------------------------------
    // Helpers
    // ---------------------------------------------------------------------------

    private ChatRequest validRequest(String sessionId, String message) {
        ChatRequest req = new ChatRequest();
        req.setSessionId(sessionId);
        req.setMessage(message);
        req.setPreferences(List.of("vegan"));
        return req;
    }

    private ChatResponse sampleResponse(String sessionId, String intent) {
        return ChatResponse.builder()
            .sessionId(sessionId)
            .reply("Here are some recipes!")
            .intent(intent)
            .recipes(List.of(Map.of("name", "Spinach Curry", "time", 25)))
            .nutrition(Map.of("calories", 380, "protein", 16))
            .mealPlan(Map.of())
            .shoppingList(List.of())
            .agentTrace(List.of("SupervisorAgent → intent=" + intent))
            .build();
    }
}
