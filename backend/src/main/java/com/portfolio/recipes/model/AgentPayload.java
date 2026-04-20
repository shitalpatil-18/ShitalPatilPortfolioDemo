package com.portfolio.recipes.model;

import lombok.Builder;
import lombok.Data;

import java.util.List;

/**
 * Payload sent from Spring Boot → Python agent service.
 */
@Data
@Builder
public class AgentPayload {

    private String session_id;
    private String message;
    private List<String> preferences;
}
