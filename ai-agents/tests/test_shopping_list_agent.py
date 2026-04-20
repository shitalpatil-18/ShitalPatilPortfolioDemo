"""Unit tests for ShoppingListAgent."""

import json
import pytest
from unittest.mock import MagicMock
from langchain_core.messages import HumanMessage

from agents.shopping_list_agent import ShoppingListAgent
from tests.conftest import llm_response


@pytest.fixture
def agent():
    return ShoppingListAgent()


SAMPLE_SHOPPING_LIST = [
    "Produce: Spinach (200g)",
    "Produce: Cherry tomatoes (1 punnet)",
    "Legumes: Chickpeas, canned (3 x 400g)",
    "Grains: Brown rice (500g)",
    "Pantry: Coconut milk (2 cans)",
]


# ---------------------------------------------------------------------------
# Subject selection for LLM prompt
# ---------------------------------------------------------------------------

def test_uses_meal_plan_when_available(agent, state_with_meal_plan):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_SHOPPING_LIST)))

    agent.run(state_with_meal_plan)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "Meal plan" in human_msg.content or "meal plan" in human_msg.content.lower()


def test_uses_recipe_ingredients_when_no_meal_plan(agent, state_with_recipes):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_SHOPPING_LIST)))

    agent.run(state_with_recipes)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "Spinach Chickpea Curry" in human_msg.content


def test_falls_back_to_user_message_when_no_plan_or_recipes(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_SHOPPING_LIST)))

    agent.run(base_state)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "spinach" in human_msg.content.lower()


def test_meal_plan_takes_priority_over_recipes(agent, state_with_meal_plan):
    state_with_meal_plan["recipe_results"] = [{"name": "Lentil Soup", "ingredients": ["red lentils"]}]
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_SHOPPING_LIST)))

    agent.run(state_with_meal_plan)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    # Meal plan should be used, not individual recipe
    assert "Meal plan" in human_msg.content or "Mon" in human_msg.content


# ---------------------------------------------------------------------------
# shopping_list output
# ---------------------------------------------------------------------------

def test_returns_parsed_shopping_list(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_SHOPPING_LIST)))

    result = agent.run(base_state)

    assert len(result["shopping_list"]) == 5
    assert "Produce: Spinach (200g)" in result["shopping_list"]


def test_fallback_empty_list_on_invalid_json(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response("not json"))

    result = agent.run(base_state)

    assert result["shopping_list"] == []


def test_fallback_empty_list_when_llm_returns_non_list(agent, base_state):
    """LLM returns a dict instead of a list — should default to empty list."""
    agent.llm.invoke = MagicMock(return_value=llm_response('{"item": "spinach"}'))

    result = agent.run(base_state)

    assert result["shopping_list"] == []


# ---------------------------------------------------------------------------
# final_response based on intent
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("intent", ["shopping_list", "meal_plan"])
def test_shopping_and_meal_plan_intents_update_final_response(agent, base_state, intent):
    base_state["intent"] = intent
    base_state["final_response"] = "Old response"
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_SHOPPING_LIST)))

    result = agent.run(base_state)

    assert "5 items" in result["final_response"]


def test_other_intent_preserves_existing_final_response(agent, base_state):
    base_state["intent"] = "recipe"
    base_state["final_response"] = "I found 1 recipe(s) for you!"
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_SHOPPING_LIST)))

    result = agent.run(base_state)

    assert result["final_response"] == "I found 1 recipe(s) for you!"


# ---------------------------------------------------------------------------
# Agent trace
# ---------------------------------------------------------------------------

def test_appends_trace_with_item_count(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_SHOPPING_LIST)))

    result = agent.run(base_state)

    assert any("ShoppingListAgent" in t for t in result["agent_trace"])
    assert any("5" in t for t in result["agent_trace"])


def test_preserves_existing_trace(agent, state_with_meal_plan):
    state_with_meal_plan["agent_trace"] = ["MealPlannerAgent → generated 7-day plan"]
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_SHOPPING_LIST)))

    result = agent.run(state_with_meal_plan)

    assert result["agent_trace"][0] == "MealPlannerAgent → generated 7-day plan"
    assert len(result["agent_trace"]) == 2


def test_empty_message_fallback_uses_default_subject(agent):
    """Edge case: no messages, no meal plan, no recipes."""
    state = {
        "messages": [],
        "meal_plan": {},
        "recipe_results": [],
        "intent": "shopping_list",
        "agent_trace": [],
        "final_response": "",
    }
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_SHOPPING_LIST)))

    result = agent.run(state)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "vegan" in human_msg.content.lower()
