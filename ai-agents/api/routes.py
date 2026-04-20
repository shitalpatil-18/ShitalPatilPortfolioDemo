"""
FastAPI routes — exposes the LangGraph agent system over HTTP.
"""

import asyncio
import json
from typing import AsyncGenerator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from graphs.recipe_graph import recipe_graph, RecipeState

router = APIRouter()

# In-memory session store (replace with Redis for production)
sessions: dict[str, list] = {}


class ChatPayload(BaseModel):
    session_id: str
    message: str
    preferences: list[str] = ["vegan"]


@router.post("/chat")
async def chat(payload: ChatPayload):
    state = _build_initial_state(payload)

    result = await asyncio.to_thread(recipe_graph.invoke, state)

    sessions[payload.session_id] = result.get("messages", [])

    return {
        "session_id":    payload.session_id,
        "intent":        result.get("intent"),
        "response":      result.get("final_response", ""),
        "recipes":       result.get("recipe_results", []),
        "nutrition":     result.get("nutrition_data", {}),
        "meal_plan":     result.get("meal_plan", {}),
        "shopping_list": result.get("shopping_list", []),
        "agent_trace":   result.get("agent_trace", []),
    }


@router.post("/stream")
async def stream(payload: ChatPayload):
    """SSE stream — emits agent_trace events then the final result."""

    async def event_generator() -> AsyncGenerator[str, None]:
        state = _build_initial_state(payload)

        for event in recipe_graph.stream(state):
            node_name = list(event.keys())[0]
            node_output = event[node_name]

            trace = node_output.get("agent_trace", [])
            if trace:
                data = json.dumps({"type": "trace", "node": node_name, "message": trace[-1]})
                yield f"data: {data}\n\n"
                await asyncio.sleep(0.05)

        # Emit final result
        final_result = recipe_graph.invoke(_build_initial_state(payload))
        data = json.dumps({
            "type":          "result",
            "intent":        final_result.get("intent"),
            "response":      final_result.get("final_response", ""),
            "recipes":       final_result.get("recipe_results", []),
            "nutrition":     final_result.get("nutrition_data", {}),
            "meal_plan":     final_result.get("meal_plan", {}),
            "shopping_list": final_result.get("shopping_list", []),
            "agent_trace":   final_result.get("agent_trace", []),
        })
        yield f"data: {data}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.delete("/session/{session_id}")
async def clear_session(session_id: str):
    sessions.pop(session_id, None)
    return {"cleared": session_id}


def _build_initial_state(payload: ChatPayload) -> RecipeState:
    prior_messages = sessions.get(payload.session_id, [])
    return RecipeState(
        messages=prior_messages + [HumanMessage(content=payload.message)],
        session_id=payload.session_id,
        intent="",
        ingredients=[],
        dietary_prefs=payload.preferences,
        recipe_results=[],
        nutrition_data={},
        meal_plan={},
        shopping_list=[],
        agent_trace=[],
        final_response="",
    )
