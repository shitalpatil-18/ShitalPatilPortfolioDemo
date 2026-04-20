package com.portfolio.recipes.security;

import com.portfolio.recipes.controller.ChatController;
import com.portfolio.recipes.service.AgentService;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletRequest;
import jakarta.servlet.ServletResponse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.servlet.MockMvc;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doAnswer;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(ChatController.class)
@Import(SecurityConfig.class)
class SecurityHeadersTest {

    @Autowired
    private MockMvc mockMvc;

    @MockBean
    private AgentService agentService;

    @MockBean
    private RateLimitingFilter rateLimitingFilter;

    @BeforeEach
    void setUp() throws Exception {
        doAnswer(inv -> {
            FilterChain chain = inv.getArgument(2);
            chain.doFilter(inv.getArgument(0, ServletRequest.class),
                           inv.getArgument(1, ServletResponse.class));
            return null;
        }).when(rateLimitingFilter).doFilter(any(), any(), any());
    }

    // ---------------------------------------------------------------------------
    // Security headers on /api/health (public endpoint, no auth)
    // ---------------------------------------------------------------------------

    @Test
    void health_hasXContentTypeOptionsNosniff() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(header().string("X-Content-Type-Options", "nosniff"));
    }

    @Test
    void health_hasXFrameOptionsDeny() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(header().string("X-Frame-Options", "DENY"));
    }

    @Test
    void health_hasStrictTransportSecurity() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(header().exists("Strict-Transport-Security"));
    }

    @Test
    void health_strictTransportSecurityIncludesMaxAge() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(header().string("Strict-Transport-Security",
                org.hamcrest.Matchers.containsString("max-age=63072000")));
    }

    @Test
    void health_strictTransportSecurityIncludesSubDomains() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(header().string("Strict-Transport-Security",
                org.hamcrest.Matchers.containsString("includeSubDomains")));
    }

    @Test
    void health_hasContentSecurityPolicy() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(header().exists("Content-Security-Policy"));
    }

    @Test
    void health_cspHasDefaultSrcNone() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(header().string("Content-Security-Policy",
                org.hamcrest.Matchers.containsString("default-src 'none'")));
    }

    @Test
    void health_hasPermissionsPolicy() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(header().exists("Permissions-Policy"));
    }

    @Test
    void health_permissionsPolicyBlocksCamera() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(header().string("Permissions-Policy",
                org.hamcrest.Matchers.containsString("camera=()")));
    }

    // ---------------------------------------------------------------------------
    // Authorization rules
    // ---------------------------------------------------------------------------

    @Test
    void apiHealth_isPublic() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(status().isOk());
    }

    @Test
    void actuatorHealth_isPublic() throws Exception {
        mockMvc.perform(get("/actuator/health"))
            .andExpect(status().isOk());
    }

    @ParameterizedTest
    @ValueSource(strings = {"/admin", "/management", "/internal", "/actuator/env", "/actuator/beans"})
    void unlistedPaths_areDenied(String path) throws Exception {
        mockMvc.perform(get(path))
            .andExpect(status().isForbidden());
    }

    // ---------------------------------------------------------------------------
    // Session management — stateless (no Set-Cookie header)
    // ---------------------------------------------------------------------------

    @Test
    void health_doesNotSetSessionCookie() throws Exception {
        mockMvc.perform(get("/api/health"))
            .andExpect(header().doesNotExist("Set-Cookie"));
    }

    // ---------------------------------------------------------------------------
    // CORS — preflight request is allowed
    // ---------------------------------------------------------------------------

    @Test
    void corsPreflightOptions_isAllowed() throws Exception {
        mockMvc.perform(
            org.springframework.test.web.servlet.request.MockMvcRequestBuilders.options("/api/chat")
                .header("Origin", "http://localhost:3000")
                .header("Access-Control-Request-Method", "POST")
                .header("Access-Control-Request-Headers", "Content-Type"))
            .andExpect(status().isOk());
    }

    @Test
    void corsPreflightFromAllowedOrigin_includesAccessControlAllowOrigin() throws Exception {
        mockMvc.perform(
            org.springframework.test.web.servlet.request.MockMvcRequestBuilders.options("/api/chat")
                .header("Origin", "http://localhost:3000")
                .header("Access-Control-Request-Method", "POST"))
            .andExpect(header().exists("Access-Control-Allow-Origin"));
    }
}
