# AI Agent Service — LangChain + LangGraph

## Overview

Python-based multi-agent system using LangChain and LangGraph. A SupervisorAgent orchestrates four specialized sub-agents that communicate via a shared LangGraph state graph. Exposed via FastAPI.

## Tech Stack

- **Python 3.11+**
- **LangChain** — LLM abstraction, tool use, prompt templates
- **LangGraph** — stateful multi-agent orchestration
- **FastAPI** — REST + SSE API server
- **Anthropic SDK** — Claude as the LLM backbone

## File Structure

```
ai-agents/
├── README.md
├── requirements.txt            ← Python dependencies
├── main.py                     ← FastAPI app entry point
├── api/
│   ├── __init__.py
│   └── routes.py               ← /chat and /stream endpoints
├── agents/
│   ├── __init__.py
│   ├── supervisor_agent.py     ← Routes intent to sub-agents
│   ├── recipe_agent.py         ← Generates recipes from ingredients
│   ├── nutrition_agent.py      ← Calculates nutritional info
│   ├── meal_planner_agent.py   ← Builds weekly meal plans
│   └── shopping_list_agent.py  ← Creates shopping lists
├── graphs/
│   ├── __init__.py
│   └── recipe_graph.py         ← LangGraph StateGraph definition
└── tools/
    ├── __init__.py
    ├── recipe_tools.py          ← RecipeGeneratorTool
    ├── nutrition_tools.py       ← NutritionCalculatorTool
    └── meal_plan_tools.py       ← MealPlanTool, ShoppingListTool
```

## Setup

```bash
cd ai-agents
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Environment Variables

The service reads from environment variables or the root `.env` file. Required variables:

```env
ANTHROPIC_API_KEY=sk-ant-api03-...        # required — from console.anthropic.com
MODEL_NAME=claude-sonnet-4-6              # model to use
AGENT_INTERNAL_API_KEY=<random-hex>       # shared secret with Spring Boot backend
ALLOWED_ORIGINS=http://localhost:8080     # CORS — Spring Boot origin
ENV=development                           # enables /docs UI; set to production in prod
```

Load from the root `.env` and start:

```bash
export $(grep -v '^#' ../.env | xargs)
uvicorn main:app --reload --port 8000
```

Or set vars inline:

```bash
ANTHROPIC_API_KEY=sk-ant-... uvicorn main:app --reload --port 8000
```

### Run

```bash
uvicorn main:app --reload --port 8000
```

Interactive API docs (development only): http://localhost:8000/docs

## Agent Architecture

### State Schema

```python
class RecipeState(TypedDict):
    messages: list[BaseMessage]       # conversation history
    session_id: str                   # session identifier
    intent: str                       # classified intent
    ingredients: list[str]            # parsed ingredients
    dietary_prefs: list[str]          # vegan, gluten-free, etc.
    recipe_results: list[dict]        # from RecipeAgent
    nutrition_data: dict              # from NutritionAgent
    meal_plan: dict                   # from MealPlannerAgent
    shopping_list: list[str]          # from ShoppingListAgent
    final_response: str               # assembled response to user
```

### Graph Flow

```
START
  └── supervisor_node
        ├── "recipe"        → recipe_node → nutrition_node → END
        ├── "meal_plan"     → meal_planner_node → shopping_list_node → END
        ├── "nutrition"     → nutrition_node → END
        ├── "shopping_list" → shopping_list_node → END
        └── "general"       → recipe_node → END
```

### Agent Responsibilities

| Agent               | Input                        | Output                     |
|---------------------|------------------------------|----------------------------|
| SupervisorAgent     | User message                 | Intent + extracted entities|
| RecipeAgent         | Ingredients + preferences    | List of recipe objects     |
| NutritionAgent      | Recipe or food items         | Nutrition breakdown        |
| MealPlannerAgent    | Days + preferences           | Weekly meal plan           |
| ShoppingListAgent   | Meal plan or recipes         | Consolidated shopping list |

## API Endpoints

| Method | Path       | Description                           |
|--------|------------|---------------------------------------|
| POST   | /chat      | Full response (sync)                  |
| POST   | /stream    | SSE streaming response                |
| GET    | /health    | Health check                          |
| DELETE | /session/{id} | Clear session state               |

### POST /chat

Request:
```json
{
  "session_id": "abc-123",
  "message": "I have spinach and chickpeas, suggest a vegan meal",
  "preferences": ["vegan"]
}
```

Response:
```json
{
  "session_id": "abc-123",
  "intent": "recipe",
  "response": "Here are 2 recipes you can make...",
  "recipes": [...],
  "nutrition": {...}
}
```

## Agent-to-Agent Communication

Agents communicate through **shared LangGraph state** — each agent reads from and writes to the `RecipeState` TypedDict. The SupervisorAgent sets the routing decision; downstream agents enrich the state with their results. The final node assembles the `final_response` from all agent outputs.

This is the core of the agentic demo — no direct agent-to-agent calls; instead, the graph topology defines the communication contract.
