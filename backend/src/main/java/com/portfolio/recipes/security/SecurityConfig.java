package com.portfolio.recipes.security;

import com.portfolio.recipes.config.CorsProperties;
import lombok.RequiredArgsConstructor;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;
import org.springframework.security.web.header.writers.ReferrerPolicyHeaderWriter;
import org.springframework.security.web.header.writers.XXssProtectionHeaderWriter;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.CorsConfigurationSource;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;

import java.util.List;

/**
 * Spring Security configuration.
 *
 * Threat model:
 *  - Browser clients call /api/chat and /api/session (public, rate-limited).
 *  - /actuator/* is health-only; sensitive endpoints are blocked.
 *  - CSRF disabled — REST API, stateless, no session cookies.
 *  - Security headers added on every response.
 *  - Rate limiting enforced before any business logic (see RateLimitingFilter).
 */
@Configuration
@EnableWebSecurity
@RequiredArgsConstructor
public class SecurityConfig {

    private final RateLimitingFilter rateLimitingFilter;
    private final CorsProperties corsProperties;

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
        http
            // --- Session: stateless REST API ---
            .sessionManagement(session ->
                session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))

            // --- CSRF: disabled for stateless REST + SPA ---
            .csrf(csrf -> csrf.disable())

            // --- CORS: strict whitelist ---
            .cors(cors -> cors.configurationSource(corsConfigurationSource()))

            // --- Authorization ---
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/api/health").permitAll()
                .requestMatchers(HttpMethod.OPTIONS, "/**").permitAll()   // preflight
                .requestMatchers("/api/**").permitAll()                   // public API (rate-limited)
                .requestMatchers("/actuator/health").permitAll()
                .anyRequest().denyAll()                                   // deny all unlisted paths
            )

            // --- Security Headers ---
            // Block lambda avoids Spring Security 6.2.x chaining type-inference issue where
            // permissionsPolicy(Customizer) returns PermissionsPolicyConfig, not HeadersConfigurer.
            .headers(headers -> {
                headers.contentTypeOptions(ct -> {});
                headers.frameOptions(frame -> frame.deny());
                headers.xssProtection(xss ->
                    xss.headerValue(XXssProtectionHeaderWriter.HeaderValue.ENABLED_MODE_BLOCK));
                headers.httpStrictTransportSecurity(hsts -> hsts
                    .includeSubDomains(true)
                    .maxAgeInSeconds(63072000)
                    .preload(true));
                headers.referrerPolicy(ref ->
                    ref.policy(ReferrerPolicyHeaderWriter.ReferrerPolicy.STRICT_ORIGIN_WHEN_CROSS_ORIGIN));
                headers.permissionsPolicy(pp ->
                    pp.policy("camera=(), microphone=(), geolocation=(), payment=()"));
                headers.contentSecurityPolicy(csp ->
                    csp.policyDirectives(
                        "default-src 'none'; " +
                        "script-src 'self'; " +
                        "style-src 'self'; " +
                        "connect-src 'self'; " +
                        "img-src 'self' data:; " +
                        "font-src 'self'; " +
                        "frame-ancestors 'none'; " +
                        "form-action 'self'; " +
                        "base-uri 'self';"
                    ));
            })

            // --- Rate limiting runs first, before any auth filter ---
            .addFilterBefore(rateLimitingFilter, UsernamePasswordAuthenticationFilter.class);

        return http.build();
    }

    @Bean
    public CorsConfigurationSource corsConfigurationSource() {
        CorsConfiguration config = new CorsConfiguration();
        config.setAllowedOrigins(corsProperties.getAllowedOrigins());
        config.setAllowedMethods(List.of("GET", "POST", "DELETE", "OPTIONS"));
        config.setAllowedHeaders(List.of("Content-Type", "X-Requested-With"));
        config.setExposedHeaders(List.of());
        config.setAllowCredentials(false);
        config.setMaxAge(3600L);

        UrlBasedCorsConfigurationSource source = new UrlBasedCorsConfigurationSource();
        source.registerCorsConfiguration("/api/**", config);
        return source;
    }
}
