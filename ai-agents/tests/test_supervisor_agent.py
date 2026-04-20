"""
Unit tests for SupervisorAgent.

Strategy: mock `agent.llm.invoke` on the already-instantiated agent so no
real Anthropic API calls are made. All tests are pure Python — no I/O.
"""

import json
import pytest
from unittest.mock import MagicMock
from langchain_core.messages import HumanMessage

from agents.supervisor_agent import SupervisorAgent
from tests.conftest import llm_response


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def agent():
    return SupervisorAgent()


# ---------------------------------------------------------------------------
# Happy-path intent classification
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("intent", ["recipe", "nutrition", "meal_plan", "shopping_list", "general"])
def test_classifies_all_valid_intents(agent, base_state, intent):
    payload = {"intent": intent, "ingredients": [], "dietary_prefs": ["vegan"], "summary": "test"}
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(payload)))

    result = agent.run(base_state)

    assert result["intent"] == intent


def test_extracts_ingredients_from_llm_response(agent, base_state):
    payload = {"intent": "recipe", "ingredients": ["spinach", "chickpeas", "garlic"], "dietary_prefs": ["vegan"], "summary": ""}
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(payload)))

    result = agent.run(base_state)

    assert result["ingredients"] == ["spinach", "chickpeas", "garlic"]


def test_extracts_dietary_prefs_from_llm_response(agent, base_state):
    payload = {"intent": "recipe", "ingredients": [], "dietary_prefs": ["vegan", "gluten-free"], "summary": ""}
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(payload)))

    result = agent.run(base_state)

    assert "vegan" in result["dietary_prefs"]
    assert "gluten-free" in result["dietary_prefs"]


# ---------------------------------------------------------------------------
# Fallback on malformed LLM output
# ---------------------------------------------------------------------------

def test_falls_back_to_general_on_invalid_json(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response("This is not JSON at all"))

    result = agent.run(base_state)

    assert result["intent"] == "general"


def test_fallback_preserves_existing_dietary_prefs(agent, base_state):
    base_state["dietary_prefs"] = ["vegetarian", "high-protein"]
    agent.llm.invoke = MagicMock(return_value=llm_response("invalid json"))

    result = agent.run(base_state)

    assert result["dietary_prefs"] == ["vegetarian", "high-protein"]


def test_fallback_returns_empty_ingredients(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response("{broken"))

    result = agent.run(base_state)

    assert result["ingredients"] == []


# ---------------------------------------------------------------------------
# Agent trace
# ---------------------------------------------------------------------------

def test_appends_trace_entry(agent, base_state):
    payload = {"intent": "recipe", "ingredients": ["tofu"], "dietary_prefs": ["vegan"], "summary": ""}
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(payload)))

    result = agent.run(base_state)

    assert len(result["agent_trace"]) == 1
    assert "SupervisorAgent" in result["agent_trace"][0]
    assert "recipe" in result["agent_trace"][0]


def test_trace_entry_includes_ingredients(agent, base_state):
    payload = {"intent": "meal_plan", "ingredients": ["lentils", "rice"], "dietary_prefs": ["vegan"], "summary": ""}
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(payload)))

    result = agent.run(base_state)

    trace = result["agent_trace"][0]
    assert "lentils" in trace
    assert "rice" in trace


def test_preserves_existing_trace_entries(agent, base_state):
    base_state["agent_trace"] = ["PreviousAgent → step 1"]
    payload = {"intent": "recipe", "ingredients": [], "dietary_prefs": ["vegan"], "summary": ""}
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(payload)))

    result = agent.run(base_state)

    assert result["agent_trace"][0] == "PreviousAgent → step 1"
    assert len(result["agent_trace"]) == 2


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

def test_handles_empty_messages_list(agent):
    state = {
        "messages": [],
        "dietary_prefs": ["vegan"],
        "agent_trace": [],
    }
    payload = {"intent": "general", "ingredients": [], "dietary_prefs": ["vegan"], "summary": ""}
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(payload)))

    result = agent.run(state)

    assert result["intent"] == "general"


def test_llm_receives_user_message_content(agent, base_state):
    base_state["messages"] = [HumanMessage(content="Make me a lentil soup")]
    payload = {"intent": "recipe", "ingredients": [], "dietary_prefs": ["vegan"], "summary": ""}
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(payload)))

    agent.run(base_state)

    call_args = agent.llm.invoke.call_args[0][0]
    human_msg = call_args[1]
    assert "lentil soup" in human_msg.content


def test_llm_receives_dietary_prefs_in_prompt(agent, base_state):
    base_state["dietary_prefs"] = ["gluten-free", "high-protein"]
    payload = {"intent": "recipe", "ingredients": [], "dietary_prefs": ["gluten-free"], "summary": ""}
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(payload)))

    agent.run(base_state)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "gluten-free" in human_msg.content
    assert "high-protein" in human_msg.content
