# Backend — Spring Boot API

## Overview

Spring Boot 3.x REST API that acts as the gateway between the frontend and the Python AI agent service. Handles sessions, CORS, request routing, and streaming.

## Tech Stack

- **Java 21**
- **Spring Boot 3.x**
- **Spring WebFlux** (for SSE / reactive streaming)
- **Maven**
- **Lombok** (reduce boilerplate)

## File Structure

```
backend/
├── pom.xml
└── src/main/
    ├── java/com/portfolio/recipes/
    │   ├── RecipeApplication.java          ← Entry point
    │   ├── controller/
    │   │   └── ChatController.java         ← REST endpoints
    │   ├── service/
    │   │   └── AgentService.java           ← HTTP client → Python agents
    │   ├── model/
    │   │   ├── ChatRequest.java            ← Incoming message DTO
    │   │   ├── ChatResponse.java           ← Outgoing response DTO
    │   │   └── AgentPayload.java           ← Payload sent to Python service
    │   └── config/
    │       └── WebConfig.java              ← CORS configuration
    └── resources/
        └── application.yml                 ← App config
```

## Setup

### Prerequisites
- Java 21+
- Maven 3.9+
- Python AI agent service running on port 8000

### Environment Variables

The backend reads these from the environment (or system properties). Set them before running:

```env
AGENT_SERVICE_URL=http://localhost:8000   # URL of the Python agent service
AGENT_INTERNAL_API_KEY=<random-hex>       # shared secret — must match ai-agents value
FRONTEND_ORIGIN=http://localhost:3000     # CORS allowed origin
FRONTEND_ORIGIN_ALT=http://127.0.0.1:5500
```

### Run

```bash
# Load from root .env file then start
export $(grep -v '^#' ../.env | xargs)
cd backend
mvn spring-boot:run
```

Server starts on `http://localhost:8080`.

### Build JAR

```bash
mvn clean package
java -jar target/recipes-0.0.1-SNAPSHOT.jar
```

## API Endpoints

| Method | Path              | Description                          |
|--------|-------------------|--------------------------------------|
| POST   | /api/chat         | Send message, get full response      |
| GET    | /api/chat/stream  | SSE stream from agent service        |
| GET    | /api/health       | Health check                         |
| DELETE | /api/session/{id} | Clear a conversation session         |

### POST /api/chat

Request:
```json
{
  "sessionId": "abc-123",
  "message": "I have spinach, chickpeas, what can I cook?",
  "preferences": ["vegan", "gluten-free"]
}
```

Response:
```json
{
  "sessionId": "abc-123",
  "reply": "Here's a great recipe for you...",
  "type": "recipe",
  "data": { }
}
```

## Configuration (application.yml)

```yaml
agent:
  service:
    url: http://localhost:8000   # Python FastAPI agent service
    timeout: 30s

spring:
  application:
    name: recipe-assistant
```

## Key Design Decisions

- **Spring WebFlux** used only for SSE endpoint; rest is Spring MVC for simplicity
- **No database** — session state delegated to Python agent service (LangGraph memory)
- **WebClient** for non-blocking HTTP calls to the Python service
