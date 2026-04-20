"""
Shared fixtures and environment setup for all tests.

MUST be imported first — sets env vars before any agent module is loaded
so ChatAnthropic can be instantiated without a real API key.
"""

import os
os.environ.setdefault("ANTHROPIC_API_KEY", "test-anthropic-key-for-unit-tests")
os.environ.setdefault("AGENT_INTERNAL_API_KEY", "test-internal-key")
os.environ.setdefault("MODEL_NAME", "claude-sonnet-4-6")

import pytest
from unittest.mock import MagicMock
from langchain_core.messages import HumanMessage


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def llm_response(content: str) -> MagicMock:
    """Create a mock LLM response with the given content string."""
    mock = MagicMock()
    mock.content = content
    return mock


# ---------------------------------------------------------------------------
# Shared state fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def base_state():
    """Minimal valid RecipeState dict with a single user message."""
    return {
        "messages": [HumanMessage(content="I want a vegan recipe with spinach and chickpeas")],
        "session_id": "test-session-123",
        "intent": "",
        "ingredients": ["spinach", "chickpeas"],
        "dietary_prefs": ["vegan"],
        "recipe_results": [],
        "nutrition_data": {},
        "meal_plan": {},
        "shopping_list": [],
        "agent_trace": [],
        "final_response": "",
    }


@pytest.fixture
def state_with_recipes(base_state):
    """State that already has recipe results (for NutritionAgent / ShoppingListAgent tests)."""
    base_state["recipe_results"] = [
        {
            "name": "Spinach Chickpea Curry",
            "time": 25,
            "servings": 2,
            "calories": 380,
            "ingredients": ["200g spinach", "400g chickpeas", "1 can coconut milk"],
            "steps": ["Sauté onions", "Add spices", "Add chickpeas and spinach", "Simmer 15 min"],
            "tags": ["vegan", "high-protein"],
        }
    ]
    base_state["agent_trace"] = ["RecipeAgent → generated 1 recipe(s)"]
    return base_state


@pytest.fixture
def state_with_meal_plan(base_state):
    """State that already has a meal plan (for ShoppingListAgent tests)."""
    base_state["meal_plan"] = {
        "Mon": {"breakfast": "Oat porridge with berries", "lunch": "Chickpea salad", "dinner": "Lentil curry"},
        "Tue": {"breakfast": "Smoothie bowl", "lunch": "Veggie wrap", "dinner": "Tofu stir-fry"},
        "Wed": {"breakfast": "Avocado toast", "lunch": "Lentil soup", "dinner": "Black bean tacos"},
        "Thu": {"breakfast": "Chia pudding", "lunch": "Falafel bowl", "dinner": "Pasta primavera"},
        "Fri": {"breakfast": "Granola with oat milk", "lunch": "Buddha bowl", "dinner": "Vegetable curry"},
        "Sat": {"breakfast": "Pancakes with maple syrup", "lunch": "Tomato soup", "dinner": "Pizza with veggies"},
        "Sun": {"breakfast": "French toast", "lunch": "Green salad", "dinner": "Mushroom risotto"},
    }
    return base_state
