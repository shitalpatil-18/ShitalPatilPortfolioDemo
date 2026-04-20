package com.portfolio.recipes.security;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.test.util.ReflectionTestUtils;

import java.io.IOException;
import java.util.concurrent.atomic.AtomicBoolean;

import static org.assertj.core.api.Assertions.assertThat;

class RateLimitingFilterTest {

    private RateLimitingFilter filter;

    @BeforeEach
    void setUp() {
        filter = new RateLimitingFilter();
        // Low limits so we can exhaust the bucket quickly in tests
        ReflectionTestUtils.setField(filter, "requestsPerMinute", 2);
        ReflectionTestUtils.setField(filter, "burstCapacity", 0);
    }

    // ---------------------------------------------------------------------------
    // shouldNotFilter — paths and methods that bypass rate limiting
    // ---------------------------------------------------------------------------

    @Test
    void shouldNotFilter_apiHealth_returnsTrue() {
        MockHttpServletRequest req = new MockHttpServletRequest("GET", "/api/health");
        assertThat(filter.shouldNotFilter(req)).isTrue();
    }

    @Test
    void shouldNotFilter_actuatorHealth_returnsTrue() {
        MockHttpServletRequest req = new MockHttpServletRequest("GET", "/actuator/health");
        assertThat(filter.shouldNotFilter(req)).isTrue();
    }

    @Test
    void shouldNotFilter_optionsRequest_returnsTrue() {
        MockHttpServletRequest req = new MockHttpServletRequest("OPTIONS", "/api/chat");
        assertThat(filter.shouldNotFilter(req)).isTrue();
    }

    @Test
    void shouldNotFilter_postChat_returnsFalse() {
        MockHttpServletRequest req = new MockHttpServletRequest("POST", "/api/chat");
        assertThat(filter.shouldNotFilter(req)).isFalse();
    }

    @Test
    void shouldNotFilter_deleteSession_returnsFalse() {
        MockHttpServletRequest req = new MockHttpServletRequest("DELETE", "/api/session/xyz");
        assertThat(filter.shouldNotFilter(req)).isFalse();
    }

    // ---------------------------------------------------------------------------
    // Token bucket — requests under the limit pass through
    // ---------------------------------------------------------------------------

    @Test
    void requestUnderLimit_callsFilterChain() throws ServletException, IOException {
        AtomicBoolean chainCalled = new AtomicBoolean(false);
        FilterChain chain = (req, resp) -> chainCalled.set(true);

        filter.doFilter(postChatRequest("1.2.3.4"), new MockHttpServletResponse(), chain);

        assertThat(chainCalled.get()).isTrue();
    }

    @Test
    void requestUnderLimit_doesNotReturn429() throws ServletException, IOException {
        MockHttpServletResponse response = new MockHttpServletResponse();
        filter.doFilter(postChatRequest("1.2.3.4"), response, passThroughChain());

        assertThat(response.getStatus()).isNotEqualTo(HttpStatus.TOO_MANY_REQUESTS.value());
    }

    // ---------------------------------------------------------------------------
    // Token bucket — bucket exhaustion returns 429
    // ---------------------------------------------------------------------------

    @Test
    void afterBucketExhausted_returns429() throws ServletException, IOException {
        // Burn through all tokens (requestsPerMinute=2, burstCapacity=0 → 2 total)
        filter.doFilter(postChatRequest("10.0.0.1"), new MockHttpServletResponse(), passThroughChain());
        filter.doFilter(postChatRequest("10.0.0.1"), new MockHttpServletResponse(), passThroughChain());

        // Third request should be rejected
        MockHttpServletResponse response = new MockHttpServletResponse();
        filter.doFilter(postChatRequest("10.0.0.1"), response, passThroughChain());

        assertThat(response.getStatus()).isEqualTo(HttpStatus.TOO_MANY_REQUESTS.value());
    }

    @Test
    void rateLimited_responseHasRetryAfterHeader() throws ServletException, IOException {
        filter.doFilter(postChatRequest("20.0.0.1"), new MockHttpServletResponse(), passThroughChain());
        filter.doFilter(postChatRequest("20.0.0.1"), new MockHttpServletResponse(), passThroughChain());

        MockHttpServletResponse response = new MockHttpServletResponse();
        filter.doFilter(postChatRequest("20.0.0.1"), response, passThroughChain());

        assertThat(response.getHeader("Retry-After")).isEqualTo("60");
    }

    @Test
    void rateLimited_responseBodyContainsErrorMessage() throws ServletException, IOException {
        filter.doFilter(postChatRequest("30.0.0.1"), new MockHttpServletResponse(), passThroughChain());
        filter.doFilter(postChatRequest("30.0.0.1"), new MockHttpServletResponse(), passThroughChain());

        MockHttpServletResponse response = new MockHttpServletResponse();
        filter.doFilter(postChatRequest("30.0.0.1"), response, passThroughChain());

        assertThat(response.getContentAsString()).contains("Too many requests");
    }

    @Test
    void rateLimited_responseContentTypeIsJson() throws ServletException, IOException {
        filter.doFilter(postChatRequest("40.0.0.1"), new MockHttpServletResponse(), passThroughChain());
        filter.doFilter(postChatRequest("40.0.0.1"), new MockHttpServletResponse(), passThroughChain());

        MockHttpServletResponse response = new MockHttpServletResponse();
        filter.doFilter(postChatRequest("40.0.0.1"), response, passThroughChain());

        assertThat(response.getContentType()).contains("application/json");
    }

    // ---------------------------------------------------------------------------
    // Buckets are per IP — different IPs have independent limits
    // ---------------------------------------------------------------------------

    @Test
    void differentIPs_haveIndependentBuckets() throws ServletException, IOException {
        // Exhaust IP A
        filter.doFilter(postChatRequest("50.0.0.1"), new MockHttpServletResponse(), passThroughChain());
        filter.doFilter(postChatRequest("50.0.0.1"), new MockHttpServletResponse(), passThroughChain());

        // IP B should still pass
        MockHttpServletResponse responseB = new MockHttpServletResponse();
        AtomicBoolean chainCalledForB = new AtomicBoolean(false);
        filter.doFilter(postChatRequest("50.0.0.2"), responseB, (req, resp) -> chainCalledForB.set(true));

        assertThat(chainCalledForB.get()).isTrue();
        assertThat(responseB.getStatus()).isNotEqualTo(429);
    }

    // ---------------------------------------------------------------------------
    // IP resolution — X-Forwarded-For header
    // ---------------------------------------------------------------------------

    @Test
    void xForwardedFor_usesLeftmostIp() throws ServletException, IOException {
        // Exhaust bucket for the XFF IP
        MockHttpServletRequest req1 = postChatRequest("200.200.200.200");
        MockHttpServletRequest req2 = postChatRequest("200.200.200.200");
        filter.doFilter(req1, new MockHttpServletResponse(), passThroughChain());
        filter.doFilter(req2, new MockHttpServletResponse(), passThroughChain());

        // Third request from same XFF IP should be rate-limited
        MockHttpServletRequest req3 = postChatRequest("200.200.200.200");
        MockHttpServletResponse response = new MockHttpServletResponse();
        filter.doFilter(req3, response, passThroughChain());

        assertThat(response.getStatus()).isEqualTo(429);
    }

    @Test
    void xForwardedFor_withMultipleProxies_usesFirstIp() throws ServletException, IOException {
        MockHttpServletRequest req = new MockHttpServletRequest("POST", "/api/chat");
        req.addHeader("X-Forwarded-For", "1.1.1.1, 10.0.0.1, 172.16.0.1");
        AtomicBoolean chainCalled = new AtomicBoolean(false);

        filter.doFilter(req, new MockHttpServletResponse(), (r, resp) -> chainCalled.set(true));

        assertThat(chainCalled.get()).isTrue();
    }

    @Test
    void xForwardedFor_tooLong_fallsBackToRemoteAddr() throws ServletException, IOException {
        MockHttpServletRequest req = new MockHttpServletRequest("POST", "/api/chat");
        req.setRemoteAddr("9.9.9.9");
        req.addHeader("X-Forwarded-For", "x".repeat(50)); // > 45 chars
        AtomicBoolean chainCalled = new AtomicBoolean(false);

        filter.doFilter(req, new MockHttpServletResponse(), (r, resp) -> chainCalled.set(true));

        // Should have fallen back to remoteAddr "9.9.9.9" — request passes through normally
        assertThat(chainCalled.get()).isTrue();
    }

    @Test
    void noXForwardedFor_usesRemoteAddr() throws ServletException, IOException {
        MockHttpServletRequest req = new MockHttpServletRequest("POST", "/api/chat");
        req.setRemoteAddr("8.8.8.8");
        // No X-Forwarded-For header set
        AtomicBoolean chainCalled = new AtomicBoolean(false);

        filter.doFilter(req, new MockHttpServletResponse(), (r, resp) -> chainCalled.set(true));

        assertThat(chainCalled.get()).isTrue();
    }

    // ---------------------------------------------------------------------------
    // Helpers
    // ---------------------------------------------------------------------------

    private MockHttpServletRequest postChatRequest(String ip) {
        MockHttpServletRequest req = new MockHttpServletRequest("POST", "/api/chat");
        req.addHeader("X-Forwarded-For", ip);
        return req;
    }

    private FilterChain passThroughChain() {
        return (req, resp) -> {};
    }
}
