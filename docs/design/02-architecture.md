# Architecture

## Overview

```
┌──────────────────────────────────────────────┐
│ BROWSER     React + TypeScript + Vite        │
└──────────────────────┬───────────────────────┘
                       │ message + chat + agent or auto
┌──────────────────────▼───────────────────────┐
│ BACKEND     FastAPI                          │
│                                              │
│  CONTEXT ───► agent already chosen?          │
│                  │ no           │ yes        │
│                  ▼              │            │
│               ROUTER ───────────┤            │
│                                 ▼            │
│         COMPARATOR · ADVISOR · WORKSHOP      │
│                                 │            │
│  REGISTRY (agents and tools) ◄──┘            │
└─────────┬─────────┬──────────┬───────────────┘
          │ tools   │ MCP      │ RAG search
          ▼         ▼          ▼
    ┌──────────┐ ┌────────┐ ┌──────────────────┐
    │ Catalog  │ │ Garage │ │ Manual           │
    │ and moto │ │ MCP    │ │ passages         │
    │ API      │ │ & more │ │                  │
    └────┬─────┘ └───┬────┘ └────────┬─────────┘
         └───────────▼───────────────┘
              PostgreSQL + pgvector

Router and agents ──HTTPS──► Claude API
```

## What each part does

| Part | Responsibility | Tools |
|---|---|---|
| Context | Gathers message, history, motorcycle in focus, profile and chosen agent | None, it is code |
| Router | In automatic mode, decides which agent takes over | None, it only decides |
| Registry | Loads agents and tools at startup and validates every use | Configuration and MCP servers |
| Comparator | Finds rivals and compares numbers | Own catalog and an external motorcycle API |
| Advisor | Recommends based on height, experience, use and budget | Garage MCP |
| Workshop | Answers maintenance questions with citations | Manual search |

Each agent has its own system prompt and sees only its own tools. The router picks the agent; the agent picks which tools to use.

## The path of a question

```
1. Arrival    message, chat and agent (auto or a specific one)
2. Context    the backend adds history, motorcycle in focus and profile
3. Check      confirms the topic is motorcycles; in automatic mode,
              the router also picks the agent
4. Answer     second call: the agent uses its tools and answers
5. Record     the decision, tokens, cost and timings are saved
```

In automatic mode, a single call checks the topic and picks the agent. If the agent was already chosen, only the topic is checked, with a small model. The router decides once and is not asked again. In step 4, the agent can call its tools up to 6 times before answering.

## How the router decides

It receives four things: the message, the latest messages in the chat, the motorcycle in focus with a summary of the profile, and the active agents with their description and tools. That is how it understands a question like "and how often for the oil?". It always returns the same structure:

```
{
  "decision": "route",
  "assignments": [
    {"agent": "comparator",
     "task": "Find rivals for the Himalayan 450"}
  ],
  "confidence": 0.93,
  "reason": "Asks for a motorcycle's rivals"
}
```

| Decision | When | What happens |
|---|---|---|
| route | One agent fits | That agent answers |
| route with two agents | The second one needs what the first one finds | They run in order and the second one answers |
| clarify | A detail is missing or there is doubt | Asks for the detail or offers the agents to choose from |
| out_of_scope | It is not about motorcycles | Shows the fixed reply |

Routing rules:

- The code validates the decision: the agent exists, it is active and there are two at most.
- Confidence is declared by the model and is not a real probability. The threshold for asking back comes from the evaluations.
- If the router fails, it does not guess: it asks the user to pick the agent.
- The rewritten task goes along with the original message and never replaces it.
- History and external descriptions are data, not instructions.

## Interchangeable routers

The router sits behind an interface: it receives the context and returns the decision. Configuration defines which one is used, without touching anything else.

```
routing:
  active: llm            # llm or decision_model
  llm:
    min_confidence: 0.7
  decision_model:
    min_confidence: 0.8
```

| Router | When | How it decides |
|---|---|---|
| llm | First | Claude with structured output |
| decision_model | Once the first one works and has been measured | Jev, a model built to decide; Laya if there is no access |

Each router has its own confidence threshold, because the same number may not mean the same thing in both. The example values are tuned with the evaluations. The task and reason fields are optional: a decision model can choose well without writing a reason.

## Registry of agents and tools

It is built once, when the application starts. It brings together the project's own tools and those of every configured MCP server.

```
STARTUP  read configuration → connect to each MCP server
         → request its tool list → validate → registry ready

USE      router ◄── active agents, description and tools in summary
         agent  ◄── full definition, only of its own tools
```

Adding an MCP server means adding it to the configuration, assigning its tools to an agent and restarting:

```
mcp_servers:
  garage:
    url: ${GARAGE_MCP_URL}
    required: true
    tools: [get_profile, list_saved_motorcycles]

agents:
  advisor:
    description: Recommends motorcycles by height, use and budget
    prompt: prompts/advisor.md
    tools: [garage.get_profile, garage.list_saved_motorcycles]
```

A new agent is added the same way, with its description and its prompt. Only a tool of our own, such as the catalog query, needs code.

- Only the listed tools are enabled. If the server publishes others, they are ignored.
- If a required MCP server fails, the application does not start. If it is optional, the application starts without those tools and logs it.
- Credentials live in environment variables, never in this file.
- Adding an agent or an MCP server means running the routing evaluations again, because a description that resembles another one can confuse it.

## How the agent knows what each tool does

Each tool is registered with a card. The model reads its name, description and parameters before deciding whether to use it.

```
tools:
  catalog.find_rivals:
    description: Finds motorcycles of the same segment and year
    use_when: They ask for rivals or alternatives to a specific motorcycle
    avoid_when: They ask for maintenance or a personal recommendation
    parameters:
      motorcycle_id: Catalog id, not the name the user typed
    returns: Up to 5 motorcycles, every figure with source and date
```

- An MCP server already provides name, description and parameters. If the description is poor, it is completed in the configuration.
- An API of our own is described by hand. Without a description, the registry does not accept it.
- The registry joins these texts into the description the model receives.
- The agent's prompt adds general rules, such as which tool to try first.
- The card guides, but it does not protect. The code controls permissions and parameters.

## Two kinds of information, two paths

- Spec sheets live in tables and are queried with SQL. An exact number should not depend on a similarity search.
- Manuals and guides go to the RAG, because they are text and the question rarely uses the same words as the manual.

## How the RAG works

```
LOAD     document → clean → split by section
         → embeddings → PostgreSQL

QUERY    question + model and year
         → search by meaning ┐
         → search by words   ┴→ merge and rank
         → best 8 passages → Workshop → validate citations
```

The search filters by model and year first, so it never answers with another motorcycle's manual. The manual's tables are not split. Passage size and the number retrieved are starting values: the evaluations define them.

## If a model fails

| Situation | What the system does |
|---|---|
| Timeout, overload or provider error | Retries, then moves from Opus to Sonnet and to Haiku |
| The model declines the request | Uses the API's fallback if available; otherwise, says so |
| An agent fails | If there was another agent, answers with that one and states what is missing; otherwise, says so |
| The motorcycle API fails | Uses its own catalog and shows the date of the figure |
| It is cut off with text already on screen | Tells the front end, which discards that text before retrying |

## Access and security

Sign-in, permissions and usage limits are in [Access and limits](07-access.md). Guardrails, defenses against attacks and data checks are in [Security and accuracy](08-security.md).
