package com.portfolio.recipes.model;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.Data;

import java.util.List;

@Data
public class ChatRequest {

    @NotBlank
    private String sessionId;

    @NotBlank
    @Size(max = 1000)
    private String message;

    private List<String> preferences;
}
