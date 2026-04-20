"""Unit tests for MealPlannerAgent."""

import json
import pytest
from unittest.mock import MagicMock

from agents.meal_planner_agent import MealPlannerAgent
from tests.conftest import llm_response


@pytest.fixture
def agent():
    return MealPlannerAgent()


SAMPLE_MEAL_PLAN = {
    "Mon": {"breakfast": "Oat porridge", "lunch": "Chickpea salad", "dinner": "Lentil curry"},
    "Tue": {"breakfast": "Smoothie bowl", "lunch": "Veggie wrap", "dinner": "Tofu stir-fry"},
    "Wed": {"breakfast": "Avocado toast", "lunch": "Lentil soup", "dinner": "Black bean tacos"},
    "Thu": {"breakfast": "Chia pudding", "lunch": "Falafel bowl", "dinner": "Pasta primavera"},
    "Fri": {"breakfast": "Granola", "lunch": "Buddha bowl", "dinner": "Vegetable curry"},
    "Sat": {"breakfast": "Pancakes", "lunch": "Tomato soup", "dinner": "Pizza"},
    "Sun": {"breakfast": "French toast", "lunch": "Green salad", "dinner": "Mushroom risotto"},
}


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

def test_returns_7_day_plan(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_MEAL_PLAN)))

    result = agent.run(base_state)

    assert len(result["meal_plan"]) == 7


def test_plan_contains_all_days(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_MEAL_PLAN)))

    result = agent.run(base_state)

    assert set(result["meal_plan"].keys()) == {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"}


def test_each_day_has_three_meals(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_MEAL_PLAN)))

    result = agent.run(base_state)

    for day, meals in result["meal_plan"].items():
        assert "breakfast" in meals, f"Missing breakfast on {day}"
        assert "lunch" in meals, f"Missing lunch on {day}"
        assert "dinner" in meals, f"Missing dinner on {day}"


# ---------------------------------------------------------------------------
# Fallback
# ---------------------------------------------------------------------------

def test_fallback_empty_dict_on_invalid_json(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response("definitely not json"))

    result = agent.run(base_state)

    assert result["meal_plan"] == {}


# ---------------------------------------------------------------------------
# final_response
# ---------------------------------------------------------------------------

def test_final_response_mentions_meal_plan(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_MEAL_PLAN)))

    result = agent.run(base_state)

    assert "meal plan" in result["final_response"].lower()


def test_final_response_always_set_regardless_of_content(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response("bad json"))

    result = agent.run(base_state)

    assert result["final_response"] != ""


# ---------------------------------------------------------------------------
# Prompt construction
# ---------------------------------------------------------------------------

def test_prompt_includes_dietary_prefs(agent, base_state):
    base_state["dietary_prefs"] = ["vegetarian", "low-carb"]
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_MEAL_PLAN)))

    agent.run(base_state)

    human_msg = agent.llm.invoke.call_args[0][0][1]
    assert "vegetarian" in human_msg.content
    assert "low-carb" in human_msg.content


# ---------------------------------------------------------------------------
# Agent trace
# ---------------------------------------------------------------------------

def test_appends_trace_with_day_count(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_MEAL_PLAN)))

    result = agent.run(base_state)

    assert any("MealPlannerAgent" in t for t in result["agent_trace"])
    assert any("7" in t for t in result["agent_trace"])


def test_trace_shows_zero_days_on_fallback(agent, base_state):
    agent.llm.invoke = MagicMock(return_value=llm_response("bad json"))

    result = agent.run(base_state)

    assert any("0" in t for t in result["agent_trace"])


def test_preserves_existing_trace(agent, base_state):
    base_state["agent_trace"] = ["SupervisorAgent → intent=meal_plan"]
    agent.llm.invoke = MagicMock(return_value=llm_response(json.dumps(SAMPLE_MEAL_PLAN)))

    result = agent.run(base_state)

    assert result["agent_trace"][0] == "SupervisorAgent → intent=meal_plan"
    assert len(result["agent_trace"]) == 2
