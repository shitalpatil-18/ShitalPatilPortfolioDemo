# Implementation Plan

## Use Case: Smart Vegan/Vegetarian Recipe Assistant

### User Stories

1. **Recipe Discovery** — "I have spinach, chickpeas, and coconut milk. What can I make?"
2. **Meal Planning** — "Plan me a healthy vegan meal plan for this week."
3. **Nutrition Query** — "How much protein is in a black bean burrito bowl?"
4. **Shopping List** — "Generate a shopping list for 5 days of vegetarian lunches."
5. **Quick Meals** — "Give me a 15-minute vegan dinner idea."

---

## Phase 1: Project Scaffold (Current)

- [x] Create directory structure
- [x] Write README files for each module
- [x] Write PLAN.md
- [ ] Create skeleton source files with TODOs

## Phase 2: Frontend (Angular 19)

- [x] Angular 19 standalone components with `input()`, `output()`, `signal()` APIs
- [x] Lazy-loaded routes — `/` Chat, `/architecture`, `/contact`
- [x] `ChatComponent` — multi-turn conversation, signal-based state, scroll management
- [x] `SidebarComponent` — quick prompts, dietary preference toggles
- [x] `RecipeCardComponent`, `NutritionBlockComponent`, `MealPlanGridComponent`, `ShoppingListComponent`
- [x] `RecipePanelComponent` — slide-in detail panel
- [x] `ChatService` — POST `/api/chat`, DELETE `/api/session/{id}`
- [x] `SessionService` — `crypto.randomUUID()` session IDs
- [x] Angular dev proxy (`proxy.conf.json`) forwarding `/api/*` → `http://localhost:8080`
- [x] `staticwebapp.config.json` — SPA fallback routing + security headers
- [ ] SSE / streaming agent responses (future)

## Phase 3: Spring Boot Backend

- [ ] `TravelApplication.java` → `RecipeApplication.java`
- [ ] `ChatController` — POST /api/chat, GET /api/session
- [ ] `AgentService` — HTTP client to Python agent service
- [ ] `ChatMessage`, `RecipeResponse` models
- [ ] `application.yml` — config for agent service URL, CORS

## Phase 4: AI Agent Service (Python)

### Agents
| Agent               | Responsibility                              | Tools                        |
|---------------------|---------------------------------------------|------------------------------|
| SupervisorAgent     | Parse intent, route to sub-agents           | IntentClassifierTool         |
| RecipeAgent         | Generate/search recipes from ingredients    | RecipeGeneratorTool          |
| NutritionAgent      | Analyze nutritional content of a recipe     | NutritionCalculatorTool      |
| MealPlannerAgent    | Build weekly meal plans                     | MealPlanTool                 |
| ShoppingListAgent   | Generate ingredient shopping lists          | ShoppingListTool             |

### LangGraph State
```python
class RecipeState(TypedDict):
    messages: list[BaseMessage]
    intent: str           # recipe | nutrition | meal_plan | shopping_list
    ingredients: list[str]
    dietary_preferences: list[str]
    recipe_results: list[dict]
    nutrition_data: dict
    meal_plan: dict
    shopping_list: list[str]
    final_response: str
```

### Graph Flow
```
START → supervisor → (route by intent)
  ├── recipe_agent → nutrition_agent → END
  ├── meal_planner_agent → shopping_list_agent → END
  ├── nutrition_agent → END
  └── shopping_list_agent → END
```

## Phase 5: Integration & Testing

- [ ] End-to-end chat flow test
- [ ] Multi-turn conversation memory
- [ ] Error handling and fallbacks
- [ ] CORS configuration

## Phase 6: Polish

- [ ] Streaming responses (SSE)
- [ ] Recipe image placeholders
- [ ] Session history panel
- [ ] Dark/light mode toggle

---

## Key Design Decisions

1. **Python for AI agents** — LangChain/LangGraph ecosystem is mature in Python; Spring Boot handles the web layer cleanly
2. **FastAPI for agent service** — lightweight, async, easy SSE support
3. **Angular 19 frontend** — standalone components, signal-based state, lazy-loaded routes; dev proxy eliminates CORS complexity locally
4. **Claude as LLM** — Anthropic claude-sonnet-4-6 for recipe generation quality
5. **In-memory state** — no DB needed for portfolio demo; conversation state lives in LangGraph
