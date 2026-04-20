package com.portfolio.recipes.model;

import jakarta.validation.ConstraintViolation;
import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import java.util.List;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;

class ChatRequestValidationTest {

    private static Validator validator;

    @BeforeAll
    static void setUp() {
        validator = Validation.buildDefaultValidatorFactory().getValidator();
    }

    // ---------------------------------------------------------------------------
    // Valid requests
    // ---------------------------------------------------------------------------

    @Test
    void validRequest_hasNoViolations() {
        ChatRequest req = request("sess-1", "I want a vegan recipe", List.of("vegan"));
        assertThat(validator.validate(req)).isEmpty();
    }

    @Test
    void validRequest_withNullPreferences_hasNoViolations() {
        ChatRequest req = request("sess-1", "hello", null);
        assertThat(validator.validate(req)).isEmpty();
    }

    @Test
    void validRequest_messageExactly1000Chars_hasNoViolations() {
        ChatRequest req = request("sess-1", "a".repeat(1000), null);
        assertThat(validator.validate(req)).isEmpty();
    }

    // ---------------------------------------------------------------------------
    // sessionId violations
    // ---------------------------------------------------------------------------

    @Test
    void blankSessionId_producesConstraintViolation() {
        ChatRequest req = request("", "hello", null);
        Set<ConstraintViolation<ChatRequest>> violations = validator.validate(req);

        assertThat(violations).isNotEmpty();
        assertThat(fieldNames(violations)).contains("sessionId");
    }

    @Test
    void nullSessionId_producesConstraintViolation() {
        ChatRequest req = request(null, "hello", null);
        Set<ConstraintViolation<ChatRequest>> violations = validator.validate(req);

        assertThat(violations).isNotEmpty();
        assertThat(fieldNames(violations)).contains("sessionId");
    }

    @Test
    void whitespaceOnlySessionId_producesConstraintViolation() {
        ChatRequest req = request("   ", "hello", null);
        Set<ConstraintViolation<ChatRequest>> violations = validator.validate(req);

        assertThat(fieldNames(violations)).contains("sessionId");
    }

    // ---------------------------------------------------------------------------
    // message violations
    // ---------------------------------------------------------------------------

    @Test
    void blankMessage_producesConstraintViolation() {
        ChatRequest req = request("sess-1", "", null);
        Set<ConstraintViolation<ChatRequest>> violations = validator.validate(req);

        assertThat(violations).isNotEmpty();
        assertThat(fieldNames(violations)).contains("message");
    }

    @Test
    void nullMessage_producesConstraintViolation() {
        ChatRequest req = request("sess-1", null, null);
        Set<ConstraintViolation<ChatRequest>> violations = validator.validate(req);

        assertThat(violations).isNotEmpty();
        assertThat(fieldNames(violations)).contains("message");
    }

    @Test
    void messageTooLong_producesConstraintViolation() {
        ChatRequest req = request("sess-1", "a".repeat(1001), null);
        Set<ConstraintViolation<ChatRequest>> violations = validator.validate(req);

        assertThat(violations).isNotEmpty();
        assertThat(fieldNames(violations)).contains("message");
    }

    @ParameterizedTest
    @ValueSource(ints = {1001, 1500, 5000})
    void messageLongerThan1000Chars_alwaysProducesViolation(int length) {
        ChatRequest req = request("sess-1", "a".repeat(length), null);
        assertThat(validator.validate(req)).isNotEmpty();
    }

    // ---------------------------------------------------------------------------
    // Multiple violations at once
    // ---------------------------------------------------------------------------

    @Test
    void bothBlank_producesTwoViolations() {
        ChatRequest req = request("", "", null);
        Set<ConstraintViolation<ChatRequest>> violations = validator.validate(req);

        assertThat(violations).hasSizeGreaterThanOrEqualTo(2);
        assertThat(fieldNames(violations)).contains("sessionId", "message");
    }

    // ---------------------------------------------------------------------------
    // Helpers
    // ---------------------------------------------------------------------------

    private ChatRequest request(String sessionId, String message, List<String> preferences) {
        ChatRequest req = new ChatRequest();
        req.setSessionId(sessionId);
        req.setMessage(message);
        req.setPreferences(preferences);
        return req;
    }

    private Set<String> fieldNames(Set<ConstraintViolation<ChatRequest>> violations) {
        Set<String> names = new java.util.HashSet<>();
        violations.forEach(v -> names.add(v.getPropertyPath().toString()));
        return names;
    }
}
