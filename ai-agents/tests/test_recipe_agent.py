"""Unit tests for RecipeAgent."""

import json
import pytest
from unittest.mock import MagicMock

from agents.recipe_agent import RecipeAgent
from tests.conftest import llm_response


@pytest.fixture
def agent():
    return RecipeAgent()


SAMPLE_RECIPES = [
    {
        "name": "Spinach Chickpea Curry",
        "time": 25,
        "servings": 2,
        "calories": 380,
        "ingredients": ["200g spinach", "400g chickpeas"],
        "steps": ["Sauté onion", "Add spices", "Add chickpeas", "Simmer"],
        "tags": ["vegan", "high-protein"],
    }
]


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

def test_returns_parsed_recipe_list(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_RECIPES)))

    result = agent.run(base_state)

    assert len(result["recipe_results"]) == 1
    assert result["recipe_results"][0]["name"] == "Spinach Chickpea Curry"


def test_returns_multiple_recipes(agent, base_state):
    two_recipes = SAMPLE_RECIPES + [
        {"name": "Lentil Soup", "time": 30, "servings": 4, "calories": 220,
         "ingredients": ["red lentils"], "steps": ["boil"], "tags": ["vegan"]}
    ]
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(two_recipes)))

    result = agent.run(base_state)

    assert len(result["recipe_results"]) == 2


def test_wraps_single_dict_in_list(agent, base_state):
    """LLM sometimes returns a single object instead of an array — must be wrapped."""
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_RECIPES[0])))

    result = agent.run(base_state)

    assert isinstance(result["recipe_results"], list)
    assert len(result["recipe_results"]) == 1


# ---------------------------------------------------------------------------
# Fallback on malformed output
# ---------------------------------------------------------------------------

def test_fallback_empty_list_on_invalid_json(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response("not json"))

    result = agent.run(base_state)

    assert result["recipe_results"] == []


def test_fallback_final_response_message(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response("bad json"))

    result = agent.run(base_state)

    assert "stir-fry" in result["final_response"].lower() or "couldn't" in result["final_response"].lower()


# ---------------------------------------------------------------------------
# final_response construction
# ---------------------------------------------------------------------------

def test_final_response_names_recipes(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_RECIPES)))

    result = agent.run(base_state)

    assert "Spinach Chickpea Curry" in result["final_response"]


def test_final_response_includes_count(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_RECIPES)))

    result = agent.run(base_state)

    assert "1" in result["final_response"]


# ---------------------------------------------------------------------------
# Prompt construction
# ---------------------------------------------------------------------------

def test_prompt_includes_ingredients(agent, base_state):
    base_state["ingredients"] = ["tofu", "bok choy"]
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_RECIPES)))

    agent.run(base_state)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "tofu" in human_msg.content
    assert "bok choy" in human_msg.content


def test_prompt_includes_dietary_prefs(agent, base_state):
    base_state["dietary_prefs"] = ["vegan", "gluten-free"]
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_RECIPES)))

    agent.run(base_state)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "gluten-free" in human_msg.content


def test_prompt_handles_no_ingredients(agent, base_state):
    base_state["ingredients"] = []
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_RECIPES)))

    agent.run(base_state)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "not specified" in human_msg.content


# ---------------------------------------------------------------------------
# Agent trace
# ---------------------------------------------------------------------------

def test_appends_trace_entry_with_count(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_RECIPES)))

    result = agent.run(base_state)

    assert any("RecipeAgent" in t for t in result["agent_trace"])
    assert any("1" in t for t in result["agent_trace"])


def test_preserves_existing_trace(agent, base_state):
    base_state["agent_trace"] = ["SupervisorAgent → intent=recipe"]
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_RECIPES)))

    result = agent.run(base_state)

    assert result["agent_trace"][0] == "SupervisorAgent → intent=recipe"
    assert len(result["agent_trace"]) == 2
