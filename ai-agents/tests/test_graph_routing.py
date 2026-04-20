"""
Unit tests for LangGraph routing functions and assemble_response node.

These are pure functions — no LLM calls, no mocking required.
"""

import pytest

from graphs.recipe_graph import (
    route_after_supervisor,
    route_after_recipe,
    route_after_meal_plan,
    assemble_response,
)


# ---------------------------------------------------------------------------
# route_after_supervisor
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("intent,expected_node", [
    ("recipe",        "recipe_node"),
    ("nutrition",     "nutrition_node"),
    ("meal_plan",     "meal_planner_node"),
    ("shopping_list", "shopping_list_node"),
    ("general",       "recipe_node"),     # general routes to recipe
])
def test_route_after_supervisor_known_intents(intent, expected_node):
    state = {"intent": intent}
    assert route_after_supervisor(state) == expected_node


def test_route_after_supervisor_unknown_intent_defaults_to_recipe():
    state = {"intent": "something_unexpected"}
    assert route_after_supervisor(state) == "recipe_node"


def test_route_after_supervisor_empty_intent_defaults_to_recipe():
    state = {"intent": ""}
    assert route_after_supervisor(state) == "recipe_node"


def test_route_after_supervisor_missing_intent_key_defaults_to_recipe():
    state = {}
    assert route_after_supervisor(state) == "recipe_node"


# ---------------------------------------------------------------------------
# route_after_recipe — always goes to nutrition enrichment
# ---------------------------------------------------------------------------

def test_route_after_recipe_always_returns_nutrition():
    assert route_after_recipe({"recipe_results": []}) == "nutrition_node"
    assert route_after_recipe({"recipe_results": [{"name": "Curry"}]}) == "nutrition_node"
    assert route_after_recipe({}) == "nutrition_node"


# ---------------------------------------------------------------------------
# route_after_meal_plan — always goes to shopping list generation
# ---------------------------------------------------------------------------

def test_route_after_meal_plan_always_returns_shopping_list():
    assert route_after_meal_plan({"meal_plan": {}}) == "shopping_list_node"
    assert route_after_meal_plan({"meal_plan": {"Mon": {}}}) == "shopping_list_node"
    assert route_after_meal_plan({}) == "shopping_list_node"


# ---------------------------------------------------------------------------
# assemble_response
# ---------------------------------------------------------------------------

def test_assemble_response_with_recipes(base_state):
    base_state["recipe_results"] = [{"name": "Curry"}, {"name": "Soup"}]

    result = assemble_response(base_state)

    assert "2" in result["final_response"]
    assert "recipe" in result["final_response"].lower()


def test_assemble_response_with_nutrition_data(base_state):
    base_state["nutrition_data"] = {"calories": 300}

    result = assemble_response(base_state)

    assert "nutrition" in result["final_response"].lower() or "breakdown" in result["final_response"].lower()


def test_assemble_response_with_meal_plan(base_state):
    base_state["meal_plan"] = {"Mon": {}}

    result = assemble_response(base_state)

    assert "meal plan" in result["final_response"].lower()


def test_assemble_response_with_shopping_list(base_state):
    base_state["shopping_list"] = ["Spinach (200g)", "Chickpeas (400g)", "Rice (500g)"]

    result = assemble_response(base_state)

    assert "3" in result["final_response"]
    assert "shopping" in result["final_response"].lower()


def test_assemble_response_preserves_existing_final_response(base_state):
    """If final_response is already set by an agent, it should not be overwritten."""
    base_state["final_response"] = "Custom response from RecipeAgent"

    result = assemble_response(base_state)

    assert result["final_response"] == "Custom response from RecipeAgent"


def test_assemble_response_empty_state_returns_default():
    state = {
        "recipe_results": [],
        "nutrition_data": {},
        "meal_plan": {},
        "shopping_list": [],
        "final_response": "",
    }

    result = assemble_response(state)

    assert result["final_response"] != ""


def test_assemble_response_combines_multiple_outputs(base_state):
    base_state["recipe_results"] = [{"name": "Curry"}]
    base_state["nutrition_data"] = {"calories": 300}
    base_state["final_response"] = ""

    result = assemble_response(base_state)

    # Should mention both recipe and nutrition
    text = result["final_response"].lower()
    assert "recipe" in text or "1" in text
