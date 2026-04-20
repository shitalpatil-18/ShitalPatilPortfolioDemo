"""
RecipeAgent — Generates vegan/vegetarian recipes from ingredients and preferences.
Returns a list of structured recipe objects.
"""

import os
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from utils.json_utils import parse_json_safe


SYSTEM_PROMPT = """You are a creative vegan and vegetarian chef.
Given a list of ingredients and dietary preferences, suggest 1-2 recipes.

Respond ONLY with valid JSON array in this format:
[
  {
    "name": "Recipe Name",
    "time": 20,
    "servings": 2,
    "calories": 350,
    "ingredients": ["1 cup spinach", "400g chickpeas"],
    "steps": ["Step 1...", "Step 2..."],
    "tags": ["vegan", "high-protein"]
  }
]
"""


class RecipeAgent:
    def __init__(self):
        self.llm = ChatAnthropic(
            model=os.getenv("MODEL_NAME", "claude-sonnet-4-6"),
            max_tokens=2048,
            api_key=os.getenv("ANTHROPIC_API_KEY"),
        )

    def run(self, state: dict) -> dict:
        ingredients = state.get("ingredients", [])
        prefs = state.get("dietary_prefs", ["vegan"])
        messages = state.get("messages", [])
        user_message = messages[-1].content if messages else ""

        prompt = (
            f"Dietary preferences: {', '.join(prefs)}\n"
            f"Available ingredients: {', '.join(ingredients) if ingredients else 'not specified'}\n"
            f"User request: {user_message}"
        )

        response = self.llm.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])

        recipes = parse_json_safe(response.content, fallback=[])
        if isinstance(recipes, dict):
            recipes = [recipes]
        elif not isinstance(recipes, list):
            recipes = []

        # Build a human-friendly response text
        if recipes:
            names = ", ".join(r.get("name", "Recipe") for r in recipes)
            final_response = f"I found {len(recipes)} recipe(s) for you: {names}. Check out the details below! 🌿"
        else:
            final_response = "I couldn't find specific recipes, but try combining your ingredients in a stir-fry with your favourite spices!"

        trace_entry = f"RecipeAgent → generated {len(recipes)} recipe(s)"

        return {
            "recipe_results":  recipes,
            "final_response":  final_response,
            "agent_trace":     state.get("agent_trace", []) + [trace_entry],
        }
