"""Unit tests for NutritionAgent."""

import json
import pytest
from unittest.mock import MagicMock

from agents.nutrition_agent import NutritionAgent
from tests.conftest import llm_response


@pytest.fixture
def agent():
    return NutritionAgent()


SAMPLE_NUTRITION = {
    "calories": 320,
    "protein": 18,
    "carbs": 42,
    "fat": 8,
    "fiber": 12,
    "notes": "High in plant protein and fiber",
}


# ---------------------------------------------------------------------------
# Subject selection for LLM prompt
# ---------------------------------------------------------------------------

def test_uses_first_recipe_when_available(agent, state_with_recipes):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_NUTRITION)))

    agent.run(state_with_recipes)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "Spinach Chickpea Curry" in human_msg.content


def test_uses_user_message_when_no_recipes(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_NUTRITION)))

    agent.run(base_state)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "spinach" in human_msg.content.lower()


# ---------------------------------------------------------------------------
# nutrition_data output
# ---------------------------------------------------------------------------

def test_returns_nutrition_data_dict(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_NUTRITION)))

    result = agent.run(base_state)

    assert result["nutrition_data"]["calories"] == 320
    assert result["nutrition_data"]["protein"] == 18
    assert result["nutrition_data"]["fiber"] == 12


def test_fallback_on_invalid_json(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response("not json"))

    result = agent.run(base_state)

    assert result["nutrition_data"] == {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}


# ---------------------------------------------------------------------------
# final_response behaviour depends on intent
# ---------------------------------------------------------------------------

def test_nutrition_intent_builds_detailed_response(agent, base_state):
    base_state["intent"] = "nutrition"
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_NUTRITION)))

    result = agent.run(base_state)

    assert "320" in result["final_response"]
    assert "18g protein" in result["final_response"]
    assert "42g carbs" in result["final_response"]
    assert "8g fat" in result["final_response"]


def test_nutrition_intent_includes_notes(agent, base_state):
    base_state["intent"] = "nutrition"
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_NUTRITION)))

    result = agent.run(base_state)

    assert "High in plant protein" in result["final_response"]


def test_other_intent_preserves_existing_final_response(agent, base_state):
    base_state["intent"] = "recipe"
    base_state["final_response"] = "I found 1 recipe(s) for you!"
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_NUTRITION)))

    result = agent.run(base_state)

    assert result["final_response"] == "I found 1 recipe(s) for you!"


def test_empty_intent_preserves_existing_final_response(agent, base_state):
    base_state["intent"] = ""
    base_state["final_response"] = "Existing response text"
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_NUTRITION)))

    result = agent.run(base_state)

    assert result["final_response"] == "Existing response text"


# ---------------------------------------------------------------------------
# Agent trace
# ---------------------------------------------------------------------------

def test_appends_trace_with_calorie_info(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_NUTRITION)))

    result = agent.run(base_state)

    assert any("NutritionAgent" in t for t in result["agent_trace"])
    assert any("320" in t for t in result["agent_trace"])
    assert any("18g protein" in t for t in result["agent_trace"])


def test_preserves_existing_trace(agent, state_with_recipes):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_NUTRITION)))

    result = agent.run(state_with_recipes)

    assert result["agent_trace"][0] == "RecipeAgent → generated 1 recipe(s)"
    assert len(result["agent_trace"]) == 2
