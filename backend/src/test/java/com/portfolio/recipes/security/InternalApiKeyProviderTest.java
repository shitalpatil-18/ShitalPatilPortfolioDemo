package com.portfolio.recipes.security;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;

import static org.assertj.core.api.Assertions.assertThat;

class InternalApiKeyProviderTest {

    private InternalApiKeyProvider provider;

    private static final String CONFIGURED_KEY = "super-secret-key-abc123";

    @BeforeEach
    void setUp() {
        provider = new InternalApiKeyProvider();
        ReflectionTestUtils.setField(provider, "internalApiKey", CONFIGURED_KEY);
    }

    // ---------------------------------------------------------------------------
    // getKey()
    // ---------------------------------------------------------------------------

    @Test
    void getKey_returnsConfiguredKey() {
        assertThat(provider.getKey()).isEqualTo(CONFIGURED_KEY);
    }

    // ---------------------------------------------------------------------------
    // isValid() — matching keys
    // ---------------------------------------------------------------------------

    @Test
    void isValid_returnsTrueForExactMatch() {
        assertThat(provider.isValid(CONFIGURED_KEY)).isTrue();
    }

    // ---------------------------------------------------------------------------
    // isValid() — non-matching keys
    // ---------------------------------------------------------------------------

    @Test
    void isValid_returnsFalseForWrongKey() {
        assertThat(provider.isValid("wrong-key")).isFalse();
    }

    @Test
    void isValid_returnsFalseForPrefixOfConfiguredKey() {
        String prefix = CONFIGURED_KEY.substring(0, CONFIGURED_KEY.length() - 1);
        assertThat(provider.isValid(prefix)).isFalse();
    }

    @Test
    void isValid_returnsFalseForSupersetOfConfiguredKey() {
        assertThat(provider.isValid(CONFIGURED_KEY + "x")).isFalse();
    }

    @Test
    void isValid_isCaseSensitive() {
        assertThat(provider.isValid(CONFIGURED_KEY.toUpperCase())).isFalse();
    }

    @Test
    void isValid_returnsFalseForEmptyString() {
        assertThat(provider.isValid("")).isFalse();
    }

    @Test
    void isValid_returnsFalseForNullCandidate() {
        assertThat(provider.isValid(null)).isFalse();
    }

    // ---------------------------------------------------------------------------
    // isValid() — timing safety (different-length keys are rejected early)
    // ---------------------------------------------------------------------------

    @Test
    void isValid_returnsFalseWhenLengthsDiffer() {
        assertThat(provider.isValid("short")).isFalse();
        assertThat(provider.isValid(CONFIGURED_KEY + CONFIGURED_KEY)).isFalse();
    }

    @Test
    void isValid_returnsFalseWhenConfiguredKeyIsNull() {
        ReflectionTestUtils.setField(provider, "internalApiKey", null);
        assertThat(provider.isValid("anything")).isFalse();
    }

    @Test
    void isValid_returnsFalseForOneDifferentCharacter() {
        char[] chars = CONFIGURED_KEY.toCharArray();
        chars[chars.length - 1] = (chars[chars.length - 1] == 'a') ? 'b' : 'a';
        assertThat(provider.isValid(new String(chars))).isFalse();
    }
}
