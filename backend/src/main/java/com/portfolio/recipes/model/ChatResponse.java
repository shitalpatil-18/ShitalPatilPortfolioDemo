package com.portfolio.recipes.model;

import lombok.Builder;
import lombok.Data;

import java.util.List;
import java.util.Map;

@Data
@Builder
public class ChatResponse {

    private String sessionId;
    private String reply;
    private String intent;

    // Populated based on intent
    private List<Map<String, Object>> recipes;
    private Map<String, Object> nutrition;
    private Map<String, Object> mealPlan;
    private List<String> shoppingList;
    private List<String> agentTrace;
}
