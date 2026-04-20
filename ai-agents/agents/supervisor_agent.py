"""
SupervisorAgent — Classifies user intent and extracts entities.
Routes to: recipe | nutrition | meal_plan | shopping_list | general
"""

import os
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from utils.json_utils import parse_json_safe


SYSTEM_PROMPT = """You are the supervisor of a vegan/vegetarian recipe assistant.
Your job is to:
1. Classify the user's intent into exactly one of: recipe, nutrition, meal_plan, shopping_list, general
2. Extract ingredients mentioned (list of strings)
3. Extract dietary preferences (vegan, vegetarian, gluten-free, high-protein, low-carb, quick)

Respond ONLY with valid JSON in this exact format:
{
  "intent": "recipe",
  "ingredients": ["spinach", "chickpeas"],
  "dietary_prefs": ["vegan"],
  "summary": "User wants a recipe using spinach and chickpeas"
}
"""


class SupervisorAgent:
    def __init__(self):
        self.llm = ChatAnthropic(
            model=os.getenv("MODEL_NAME", "claude-sonnet-4-6"),
            max_tokens=512,
            api_key=os.getenv("ANTHROPIC_API_KEY"),
        )

    def run(self, state: dict) -> dict:
        messages = state.get("messages", [])
        prefs = state.get("dietary_prefs", [])

        last_message = messages[-1].content if messages else ""

        response = self.llm.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"User preferences: {prefs}\n\nUser message: {last_message}"),
        ])

        parsed = parse_json_safe(
            response.content,
            fallback={"intent": "general", "ingredients": [], "dietary_prefs": prefs, "summary": ""},
        )

        trace_entry = f"SupervisorAgent → intent={parsed.get('intent')}, ingredients={parsed.get('ingredients')}"

        return {
            "intent":        parsed.get("intent", "general"),
            "ingredients":   parsed.get("ingredients", []),
            "dietary_prefs": parsed.get("dietary_prefs", prefs),
            "agent_trace":   state.get("agent_trace", []) + [trace_entry],
        }
