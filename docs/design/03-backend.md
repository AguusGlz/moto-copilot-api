# Backend

## Project architecture

Domain-oriented: code is grouped by product topic, not by file type. Each domain has its own routes, logic and data access.

```
main ──► domains
         ├── chat ──► agents ──► tools ──► motorcycles
         │                         ├─────► manuals
         │                         └─────► MCP servers
         └── every domain uses ──► shared (Claude, database, HTTP)
```

The rules: a domain uses another one only through its service, never its repository, and shared imports nothing from the domains.

## Why by domain

| Option | For | Against |
|---|---|---|
| By domain (chosen) | Everything about a topic is together, with small files and clear responsibilities | The same structure is repeated in every domain |
| Layered hexagonal | Strict separation between logic and infrastructure | A small change means going through several layers |

We accept repeating files in exchange for finding and changing each topic in one place. We keep one idea from hexagonal: Claude, the embeddings and the motorcycle API sit behind an interface, so they can be tested without real calls.

## Folders

```
moto-copilot-api/
├── src/moto_copilot/
│   ├── main.py              startup and dependencies
│   ├── config.py            environment variables
│   ├── domains/
│   │   ├── chat/            conversations, messages and events
│   │   │   ├── routes.py        endpoints
│   │   │   ├── schemas.py       requests and responses
│   │   │   ├── service.py       logic
│   │   │   ├── context.py       builds the context
│   │   │   ├── repository.py    SQL
│   │   │   ├── models.py
│   │   │   └── errors.py
│   │   ├── agents/          routing and execution
│   │   │   ├── routers/         llm and decision_model
│   │   │   ├── guardrails.py    allowed topic and sources
│   │   │   ├── runner.py        loop shared by every agent
│   │   │   └── registry.py      active agents
│   │   ├── tools/           registry, MCP loading and execution
│   │   ├── motorcycles/     catalog and comparison
│   │   ├── manuals/         search, sources and citations
│   │   ├── profile/         profile and saved motorcycles
│   │   └── auth/            sign-in, session, roles and approvals
│   └── shared/
│       ├── llm/             Claude and fallback
│       ├── embeddings/
│       ├── db/              connection and migrations
│       ├── moto_api/
│       ├── mcp/             MCP client
│       └── http/            errors and request_id
├── config/                  agents, MCP servers and routing
├── prompts/                 router and one file per agent
├── mcp_servers/garage/      our own MCP server
├── ingestion/               loading of spec sheets and manuals
├── evals/                   cases, metrics and results
└── tests/                   same split by domain
```

The motorcycles, manuals and profile domains repeat whichever chat files they need.

## Patterns

| Pattern | Where | What for |
|---|---|---|
| Interface and adapter | Claude, embeddings, motorcycle API | Replace a piece without touching the logic |
| Repository | Motorcycles, conversations, profile | Isolate SQL |
| Strategy | Text splitting and search | Compare variants in the evaluations |
| Registry | Agents | Add an MCP server or an agent without touching the code |
| Dependency injection | FastAPI | Use test doubles |

## Main data

| Table | Stores |
|---|---|
| motorcycles | Brand, model, year, segment and whether it is fictional |
| specs | Figure, value, unit, source, date and whether there is a conflict |
| reference_prices | Country, currency, value, date and source |
| documents and chunks | Manual, visibility, page, text and embedding |
| conversations and messages | Chat history |
| runs | Router decision, agents, tools, model, tokens, cost and timings |
| app_errors | request_id, route, code and date |
| profiles and saved_motorcycles | User profile and saved motorcycles |
| users and sessions | Google user, role, status, expiry, balance and sessions, from the second stage on |

## Endpoints

| Method and path | Use | Success |
|---|---|---|
| POST /v1/conversations | Create a conversation | 201 |
| GET /v1/conversations | List conversations | 200 |
| GET /v1/conversations/{id}/messages | Read the history | 200 |
| POST /v1/conversations/{id}/messages | Send a message | 200, events |
| POST /v1/conversations/{id}/messages/stop | Stop the answer | 204 |
| GET /v1/agents | Active agents for the picker | 200 |
| GET /v1/motorcycles | Search motorcycles | 200 |
| GET /v1/motorcycles/compare | Compare 2 to 4 | 200 |
| GET and PUT /v1/profile | Read or save the profile | 200 |
| GET /v1/sources/{id} | View a cited passage | 200 |
| GET /health | Service status | 200 |
| GET /v1/auth/google | Start sign-in | 302 |
| GET /v1/auth/google/callback | Return from Google | 302 |
| POST /v1/auth/logout | Sign out | 204 |
| GET /v1/me | Current user | 200 |
| GET /v1/admin/users | List accounts | 200 |
| PATCH /v1/admin/users/{id} | Approve, renew or block | 200 |

## Sending a message

Request:

```
POST /v1/conversations/c_123/messages
Accept: text/event-stream

{
  "client_message_id": "7f0c...",
  "agent": "auto",
  "content": "I want a Himalayan 450. What does it compete with?"
}
```

The client's identifier prevents processing the same message twice if it is retried. The text can be 1 to 4,000 characters long. The agent field accepts auto or an agent's id. The backend looks up the history, the user and the profile: it does not trust what the browser sends.

Response:

```
event: run.started
data: {"run_id":"r_9"}

event: route.decided
data: {"mode":"auto","router":"llm","agents":["comparator"],
       "confidence":0.93,"reason":"Asks for a motorcycle's rivals"}

event: agent.started
data: {"agent":"comparator"}

event: tool.called
data: {"agent":"comparator","tool":"find_rivals"}

event: message.delta
data: {"text":"It competes mainly with..."}

event: component.ready
data: {"type":"motorcycle_comparison","ids":[1,2,3]}

event: message.completed
data: {"message_id":"m_2","agents":["comparator"],
       "sources":[{"id":"s_4","title":"Spec sheet"}]}
```

Other events are agent.finished, message.reset, when partial text has to be discarded, and run.failed.

## Comparing motorcycles

```
GET /v1/motorcycles/compare?ids=1,2

{
  "motorcycles": [
    {"id": 1, "name": "Himalayan 450"},
    {"id": 2, "name": "390 Adventure"}
  ],
  "scores": [
    {"category": "range", "values": [77, null]}
  ],
  "rows": [{
    "field": "kerb_weight", "unit": "kg",
    "values": [
      {"motorcycle_id": 1, "value": 196, "source_id": "s_4",
       "conflict": false},
      {"motorcycle_id": 2, "value": null, "source_id": null,
       "conflict": false}
    ]
  }]
}
```

The model only chooses which motorcycles to compare; the code calculates the scores. A missing figure is returned empty and is never filled in with an estimate. The example values are illustrative.

## Saving the profile

```
PUT /v1/profile

{
  "height_cm": 170,
  "experience": "intermediate",
  "uses": ["touring", "gravel"],
  "budget": {"amount": 9000, "currency": "USD"}
}
```

It returns the saved profile. In the first version the Garage MCP is read-only: the user makes changes from the screen, not the model.

## Errors

They all use the same format, based on the Problem Details standard (RFC 9457):

```
{
  "type": "/errors/conversation-not-found",
  "title": "Conversation not found",
  "status": 404,
  "code": "CONVERSATION_NOT_FOUND",
  "request_id": "req_81"
}
```

| Internal error | HTTP | Code | What the user sees |
|---|---|---|---|
| Invalid data | 422 | VALIDATION_ERROR | The field to correct |
| No session | 401 | UNAUTHENTICATED | Sign-in screen |
| Pending account | 403 | ACCESS_PENDING | Waiting screen |
| Access expired or out of balance | 403 | ACCESS_EXPIRED | That they can request a renewal |
| Daily limit reached | 429 | DAILY_LIMIT | When they can ask again |
| Blocked account or no permission | 403 | FORBIDDEN | That they do not have permission |
| Agent missing or inactive | 422 | AGENT_NOT_AVAILABLE | Offers the active agents |
| Conversation does not exist | 404 | CONVERSATION_NOT_FOUND | Offers to start a new one |
| Motorcycle does not exist | 404 | MOTORCYCLE_NOT_FOUND | Suggests looking for another |
| An answer is already in progress | 409 | RUN_IN_PROGRESS | Asks them to wait |
| Retry of a message after the conversation moved on | 409 | MESSAGE_SUPERSEDED | Offers to send it again |
| Too many messages | 429 | RATE_LIMITED | When to retry |
| Every model failed | 503 | LLM_UNAVAILABLE | Retry button |
| Database unavailable | 503 | STORAGE_UNAVAILABLE | Temporary error |
| Unexpected error | 500 | INTERNAL_ERROR | General message and request_id |

If the error happens once the events have started, the HTTP status can no longer change. In that case it arrives as run.failed, with the same code.
