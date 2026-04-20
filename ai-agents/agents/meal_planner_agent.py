"""
MealPlannerAgent — Builds a 7-day vegan/vegetarian meal plan.
Output: meal_plan dict keyed by day abbreviation.
"""

import os
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from utils.json_utils import parse_json_safe


SYSTEM_PROMPT = """You are a plant-based meal planning expert.
Create a healthy 7-day meal plan with breakfast, lunch, and dinner for each day.

Respond ONLY with valid JSON in this format:
{
  "Mon": {"breakfast": "Oat porridge with berries", "lunch": "Chickpea salad", "dinner": "Lentil curry"},
  "Tue": {"breakfast": "...", "lunch": "...", "dinner": "..."},
  "Wed": {"breakfast": "...", "lunch": "...", "dinner": "..."},
  "Thu": {"breakfast": "...", "lunch": "...", "dinner": "..."},
  "Fri": {"breakfast": "...", "lunch": "...", "dinner": "..."},
  "Sat": {"breakfast": "...", "lunch": "...", "dinner": "..."},
  "Sun": {"breakfast": "...", "lunch": "...", "dinner": "..."}
}
Keep meal names short (max 5 words). Vary meals across the week.
"""


class MealPlannerAgent:
    def __init__(self):
        self.llm = ChatAnthropic(
            model=os.getenv("MODEL_NAME", "claude-sonnet-4-6"),
            max_tokens=1024,
            api_key=os.getenv("ANTHROPIC_API_KEY"),
        )

    def run(self, state: dict) -> dict:
        prefs = state.get("dietary_prefs", ["vegan"])
        messages = state.get("messages", [])
        user_message = messages[-1].content if messages else ""

        prompt = (
            f"Dietary preferences: {', '.join(prefs)}\n"
            f"User request: {user_message}"
        )

        response = self.llm.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])

        meal_plan = parse_json_safe(response.content, fallback={})

        final = "Your personalised 7-day meal plan is ready! 📅 Check out each day below."
        trace_entry = f"MealPlannerAgent → generated {len(meal_plan)}-day plan"

        return {
            "meal_plan":      meal_plan,
            "final_response": final,
            "agent_trace":    state.get("agent_trace", []) + [trace_entry],
        }
