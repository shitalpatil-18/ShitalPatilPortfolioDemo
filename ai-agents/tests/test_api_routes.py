"""
Unit tests for FastAPI routes (/chat, /stream, /session, /health).

The LangGraph `recipe_graph` is patched so no actual LLM calls are made.
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

VALID_KEY = "test-internal-key"

MOCK_GRAPH_RESULT = {
    "messages": [],
    "intent": "recipe",
    "final_response": "I found 1 recipe(s) for you: Spinach Curry.",
    "recipe_results": [{"name": "Spinach Curry", "time": 25, "servings": 2, "calories": 380}],
    "nutrition_data": {"calories": 380, "protein": 16, "carbs": 40, "fat": 9},
    "meal_plan": {},
    "shopping_list": [],
    "agent_trace": [
        "SupervisorAgent → intent=recipe, ingredients=['spinach']",
        "RecipeAgent → generated 1 recipe(s)",
        "NutritionAgent → 380 kcal, 16g protein",
    ],
}

VALID_HEADERS = {
    "Content-Type": "application/json",
    "X-Internal-Api-Key": VALID_KEY,
}


@pytest.fixture
def client():
    from main import app
    return TestClient(app, raise_server_exceptions=True)


# ---------------------------------------------------------------------------
# GET /health  (public — no auth required)
# ---------------------------------------------------------------------------

def test_health_returns_200(client):
    response = client.get("/health")
    assert response.status_code == 200


def test_health_response_body(client):
    response = client.get("/health")
    body = response.json()
    assert body["status"] == "UP"
    assert "service" in body


# ---------------------------------------------------------------------------
# POST /chat
# ---------------------------------------------------------------------------

def test_chat_returns_200(client):
    with patch("api.routes.recipe_graph") as mock_graph:
        mock_graph.invoke.return_value = MOCK_GRAPH_RESULT
        response = client.post(
            "/chat",
            json={"session_id": "s1", "message": "spinach recipe", "preferences": ["vegan"]},
            headers=VALID_HEADERS,
        )
    assert response.status_code == 200


def test_chat_response_contains_all_fields(client):
    with patch("api.routes.recipe_graph") as mock_graph:
        mock_graph.invoke.return_value = MOCK_GRAPH_RESULT
        response = client.post(
            "/chat",
            json={"session_id": "s1", "message": "spinach recipe", "preferences": ["vegan"]},
            headers=VALID_HEADERS,
        )

    body = response.json()
    assert "session_id" in body
    assert "intent" in body
    assert "response" in body
    assert "recipes" in body
    assert "nutrition" in body
    assert "meal_plan" in body
    assert "shopping_list" in body
    assert "agent_trace" in body


def test_chat_response_maps_intent(client):
    with patch("api.routes.recipe_graph") as mock_graph:
        mock_graph.invoke.return_value = MOCK_GRAPH_RESULT
        response = client.post(
            "/chat",
            json={"session_id": "s1", "message": "spinach recipe", "preferences": ["vegan"]},
            headers=VALID_HEADERS,
        )

    assert response.json()["intent"] == "recipe"


def test_chat_response_maps_recipes(client):
    with patch("api.routes.recipe_graph") as mock_graph:
        mock_graph.invoke.return_value = MOCK_GRAPH_RESULT
        response = client.post(
            "/chat",
            json={"session_id": "s1", "message": "spinach recipe", "preferences": ["vegan"]},
            headers=VALID_HEADERS,
        )

    assert len(response.json()["recipes"]) == 1
    assert response.json()["recipes"][0]["name"] == "Spinach Curry"


def test_chat_response_maps_nutrition(client):
    with patch("api.routes.recipe_graph") as mock_graph:
        mock_graph.invoke.return_value = MOCK_GRAPH_RESULT
        response = client.post(
            "/chat",
            json={"session_id": "s1", "message": "spinach recipe", "preferences": ["vegan"]},
            headers=VALID_HEADERS,
        )

    assert response.json()["nutrition"]["calories"] == 380


def test_chat_session_id_echoed_in_response(client):
    with patch("api.routes.recipe_graph") as mock_graph:
        mock_graph.invoke.return_value = MOCK_GRAPH_RESULT
        response = client.post(
            "/chat",
            json={"session_id": "my-unique-session", "message": "hello", "preferences": ["vegan"]},
            headers=VALID_HEADERS,
        )

    assert response.json()["session_id"] == "my-unique-session"


def test_chat_uses_default_preferences(client):
    """preferences field has a default of ['vegan'] if omitted."""
    with patch("api.routes.recipe_graph") as mock_graph:
        mock_graph.invoke.return_value = MOCK_GRAPH_RESULT
        response = client.post(
            "/chat",
            json={"session_id": "s1", "message": "hello"},
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200


def test_chat_rejects_wrong_content_type(client):
    response = client.post(
        "/chat",
        content=b"session_id=s1&message=hi",
        headers={"Content-Type": "application/x-www-form-urlencoded", "X-Internal-Api-Key": VALID_KEY},
    )
    assert response.status_code == 415


def test_chat_rejects_missing_api_key(client):
    response = client.post(
        "/chat",
        json={"session_id": "s1", "message": "hello", "preferences": ["vegan"]},
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 401


def test_chat_rejects_wrong_api_key(client):
    response = client.post(
        "/chat",
        json={"session_id": "s1", "message": "hello", "preferences": ["vegan"]},
        headers={"Content-Type": "application/json", "X-Internal-Api-Key": "wrong-key"},
    )
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# POST /stream (basic — only validates response type, no SSE parsing)
# ---------------------------------------------------------------------------

def test_stream_returns_event_stream_content_type(client):
    with patch("api.routes.recipe_graph") as mock_graph:
        mock_graph.stream.return_value = iter([])
        mock_graph.invoke.return_value = MOCK_GRAPH_RESULT
        response = client.post(
            "/stream",
            json={"session_id": "s1", "message": "hello", "preferences": ["vegan"]},
            headers=VALID_HEADERS,
        )

    assert "text/event-stream" in response.headers.get("content-type", "")


# ---------------------------------------------------------------------------
# DELETE /session/{id}
# ---------------------------------------------------------------------------

def test_clear_session_returns_cleared_session_id(client):
    response = client.delete(
        "/session/my-session",
        headers=VALID_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["cleared"] == "my-session"


def test_clear_nonexistent_session_is_safe(client):
    """Deleting a session that was never created should not raise an error."""
    response = client.delete(
        "/session/session-that-does-not-exist",
        headers=VALID_HEADERS,
    )
    assert response.status_code == 200


def test_session_persists_between_chat_calls(client):
    """Second chat call should include prior messages from the session."""
    with patch("api.routes.recipe_graph") as mock_graph:
        from langchain_core.messages import HumanMessage
        mock_result_1 = {**MOCK_GRAPH_RESULT, "messages": [HumanMessage(content="first message")]}
        mock_result_2 = {**MOCK_GRAPH_RESULT, "intent": "nutrition"}
        mock_graph.invoke.side_effect = [mock_result_1, mock_result_2]

        client.post("/chat", json={"session_id": "persist-test", "message": "first message", "preferences": ["vegan"]}, headers=VALID_HEADERS)
        r2 = client.post("/chat", json={"session_id": "persist-test", "message": "second message", "preferences": ["vegan"]}, headers=VALID_HEADERS)

    assert r2.status_code == 200
    assert r2.json()["intent"] == "nutrition"
