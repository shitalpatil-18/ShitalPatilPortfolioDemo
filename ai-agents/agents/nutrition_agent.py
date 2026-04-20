"""
NutritionAgent — Calculates/estimates nutritional breakdown.
Input: recipe_results from RecipeAgent (or direct user query)
Output: nutrition_data dict with calories, protein, carbs, fat
"""

import os
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from utils.json_utils import parse_json_safe


SYSTEM_PROMPT = """You are a nutritionist specializing in plant-based diets.
Given a recipe or food item, estimate its nutritional content per serving.

Respond ONLY with valid JSON in this format:
{
  "calories": 320,
  "protein": 18,
  "carbs": 42,
  "fat": 8,
  "fiber": 12,
  "notes": "High in plant protein and fiber"
}
All numeric values are per serving. Use integers.
"""


class NutritionAgent:
    def __init__(self):
        self.llm = ChatAnthropic(
            model=os.getenv("MODEL_NAME", "claude-sonnet-4-6"),
            max_tokens=512,
            api_key=os.getenv("ANTHROPIC_API_KEY"),
        )

    def run(self, state: dict) -> dict:
        recipes = state.get("recipe_results", [])
        messages = state.get("messages", [])
        user_message = messages[-1].content if messages else ""

        if recipes:
            subject = f"Recipe: {recipes[0].get('name', 'Unknown')}\nIngredients: {recipes[0].get('ingredients', [])}"
        else:
            subject = f"Food/dish from user query: {user_message}"

        response = self.llm.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=subject),
        ])

        nutrition = parse_json_safe(
            response.content,
            fallback={"calories": 0, "protein": 0, "carbs": 0, "fat": 0},
        )

        if state.get("intent") == "nutrition":
            recipe_name = recipes[0].get("name", "this dish") if recipes else "this dish"
            final = (
                f"Nutritional breakdown per serving: "
                f"{nutrition.get('calories')} kcal, "
                f"{nutrition.get('protein')}g protein, "
                f"{nutrition.get('carbs')}g carbs, "
                f"{nutrition.get('fat')}g fat. "
                f"{nutrition.get('notes', '')}"
            )
        else:
            final = state.get("final_response", "")

        trace_entry = f"NutritionAgent → {nutrition.get('calories')} kcal, {nutrition.get('protein')}g protein"

        return {
            "nutrition_data": nutrition,
            "final_response":  final if state.get("intent") == "nutrition" else state.get("final_response", ""),
            "agent_trace":     state.get("agent_trace", []) + [trace_entry],
        }
