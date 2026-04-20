"""
ShoppingListAgent — Generates a consolidated shopping list from a meal plan or recipes.
Communicates with MealPlannerAgent via shared LangGraph state (reads meal_plan / recipe_results).
"""

import json
import os
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from utils.json_utils import parse_json_safe


SYSTEM_PROMPT = """You are a grocery shopping assistant for plant-based diets.
Given a meal plan or list of recipes, generate a consolidated shopping list.

Rules:
- Combine duplicate ingredients with appropriate quantities
- Group by category: Produce, Grains, Legumes, Dairy-alternatives, Pantry, Spices
- Format: "category: item (quantity)"

Respond ONLY with a valid JSON array of strings, e.g.:
[
  "Produce: Spinach (200g)",
  "Produce: Cherry tomatoes (1 punnet)",
  "Legumes: Chickpeas, canned (3 x 400g)",
  "Grains: Brown rice (500g)",
  "Pantry: Coconut milk (2 cans)"
]
"""


class ShoppingListAgent:
    def __init__(self):
        self.llm = ChatAnthropic(
            model=os.getenv("MODEL_NAME", "claude-sonnet-4-6"),
            max_tokens=1024,
            api_key=os.getenv("ANTHROPIC_API_KEY"),
        )

    def run(self, state: dict) -> dict:
        meal_plan = state.get("meal_plan", {})
        recipes = state.get("recipe_results", [])

        if meal_plan:
            subject = f"Meal plan:\n{json.dumps(meal_plan, indent=2)}"
        elif recipes:
            recipe_names = [r.get("name", "") for r in recipes]
            ingredients = [ing for r in recipes for ing in r.get("ingredients", [])]
            subject = f"Recipes: {recipe_names}\nIngredients: {ingredients}"
        else:
            messages = state.get("messages", [])
            subject = messages[-1].content if messages else "general vegan weekly shopping"

        response = self.llm.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=subject),
        ])

        shopping_list = parse_json_safe(response.content, fallback=[])
        if not isinstance(shopping_list, list):
            shopping_list = []

        final = f"🛒 Your shopping list is ready with {len(shopping_list)} items!"
        trace_entry = f"ShoppingListAgent → {len(shopping_list)} items generated"

        return {
            "shopping_list":  shopping_list,
            "final_response": final if state.get("intent") in ("shopping_list", "meal_plan") else state.get("final_response", ""),
            "agent_trace":    state.get("agent_trace", []) + [trace_entry],
        }
