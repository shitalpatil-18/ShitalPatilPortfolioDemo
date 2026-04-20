"""
LangGraph StateGraph — orchestrates the multi-agent recipe workflow.

Flow:
  START → supervisor → (route) → recipe/nutrition/meal_planner/shopping_list → END
"""

from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

from agents.supervisor_agent import SupervisorAgent
from agents.recipe_agent import RecipeAgent
from agents.nutrition_agent import NutritionAgent
from agents.meal_planner_agent import MealPlannerAgent
from agents.shopping_list_agent import ShoppingListAgent


# ---------- Shared State Schema ----------

class RecipeState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    session_id: str
    intent: str                        # recipe | nutrition | meal_plan | shopping_list | general
    ingredients: list[str]
    dietary_prefs: list[str]
    recipe_results: list[dict]
    nutrition_data: dict
    meal_plan: dict
    shopping_list: list[str]
    agent_trace: list[str]             # human-readable trace for UI
    final_response: str


# ---------- Node wrappers ----------

_supervisor      = SupervisorAgent()
_recipe          = RecipeAgent()
_nutrition       = NutritionAgent()
_meal_planner    = MealPlannerAgent()
_shopping_list   = ShoppingListAgent()


def supervisor_node(state: RecipeState) -> dict:
    return _supervisor.run(state)


def recipe_node(state: RecipeState) -> dict:
    return _recipe.run(state)


def nutrition_node(state: RecipeState) -> dict:
    return _nutrition.run(state)


def meal_planner_node(state: RecipeState) -> dict:
    return _meal_planner.run(state)


def shopping_list_node(state: RecipeState) -> dict:
    return _shopping_list.run(state)


def assemble_response(state: RecipeState) -> dict:
    """Final node: assemble final_response from all agent outputs."""
    parts = []
    if state.get("recipe_results"):
        parts.append(f"Found {len(state['recipe_results'])} recipe(s) for you!")
    if state.get("nutrition_data"):
        parts.append("Nutrition breakdown included.")
    if state.get("meal_plan"):
        parts.append("Your weekly meal plan is ready.")
    if state.get("shopping_list"):
        parts.append(f"Shopping list with {len(state['shopping_list'])} items generated.")

    final = state.get("final_response") or " ".join(parts) or "Here's what I found!"
    return {"final_response": final}


# ---------- Routing logic ----------

def route_after_supervisor(state: RecipeState) -> str:
    intent = state.get("intent", "general")
    routes = {
        "recipe":        "recipe_node",
        "nutrition":     "nutrition_node",
        "meal_plan":     "meal_planner_node",
        "shopping_list": "shopping_list_node",
        "general":       "recipe_node",
    }
    return routes.get(intent, "recipe_node")


def route_after_recipe(state: RecipeState) -> str:
    # Always enrich recipe results with nutrition data
    return "nutrition_node"


def route_after_meal_plan(state: RecipeState) -> str:
    # Always generate shopping list after meal plan
    return "shopping_list_node"


# ---------- Build graph ----------

def build_recipe_graph() -> StateGraph:
    graph = StateGraph(RecipeState)

    graph.add_node("supervisor_node",      supervisor_node)
    graph.add_node("recipe_node",          recipe_node)
    graph.add_node("nutrition_node",       nutrition_node)
    graph.add_node("meal_planner_node",    meal_planner_node)
    graph.add_node("shopping_list_node",   shopping_list_node)
    graph.add_node("assemble_response",    assemble_response)

    graph.add_edge(START, "supervisor_node")

    graph.add_conditional_edges(
        "supervisor_node",
        route_after_supervisor,
        {
            "recipe_node":        "recipe_node",
            "nutrition_node":     "nutrition_node",
            "meal_planner_node":  "meal_planner_node",
            "shopping_list_node": "shopping_list_node",
        }
    )

    # recipe → nutrition → assemble
    graph.add_conditional_edges("recipe_node", route_after_recipe, {"nutrition_node": "nutrition_node"})
    graph.add_edge("nutrition_node", "assemble_response")

    # meal_plan → shopping_list → assemble
    graph.add_conditional_edges("meal_planner_node", route_after_meal_plan, {"shopping_list_node": "shopping_list_node"})
    graph.add_edge("shopping_list_node", "assemble_response")

    graph.add_edge("assemble_response", END)

    return graph.compile()


# Singleton compiled graph
recipe_graph = build_recipe_graph()
