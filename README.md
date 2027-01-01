# Moto Copilot: API

[![CI](https://github.com/AguusGlz/moto-copilot-api/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/AguusGlz/moto-copilot-api/actions/workflows/ci.yml)

Moto Copilot is a chat that specializes in motorcycles: it helps you choose which one to buy and maintain it. This repo has the back end and the design. The screen is in [`moto-copilot-web`](https://github.com/AguusGlz/moto-copilot-web).

The project is also a showcase of AI engineering, built in the open one small PR at a time: agents, tools, MCP, RAG, model fallback and evaluations with numbers.

![Moto Copilot's home screen, with questions to compare, choose and maintain a motorcycle](docs/img/home.png)

**New here?** Read [how it was built](docs/development.md), then the [design doc](https://docs.google.com/document/d/1CA-de64H1Xc7pgjYtFURMt8uGjAdCJBoKN-Uu71LUlE/edit), or its [version in this repo](docs/design/01-vision.md).

## Where it stands

| Part | State |
|---|---|
| Chat with history and streamed answers | Works |
| Stop, retry and recovery from a lost connection | Works |
| Topic check that declines anything but motorcycles | Works; not yet measured with the real model |
| Claude as the assistant | Connected and tested with simulated responses; the first real conversation is pending |
| Agents, tools and MCP | Designed, [next delivery](docs/design/10-deliveries.md) |
| Router, RAG, evaluations, sign-in | Designed |

By default the API replies with a simulated text, so it can be tried without a key or cost. In that mode the topic check is only a demo: it declines recipes.

The charts and sources in the design are still a [prototype](docs/design/prototype/img/chat.png).

## How a message is answered

```
message ──► topic check ──► about motorcycles? ──► Claude ──► streamed answer
            (small model)          │                              │
                                   └── no ──► fixed reply         └──► saved with its cost
```

- The user's text travels to the topic check as data, never as instructions.
- If the check fails, the chat does not answer. It never lets a message through by default.
- An answer that is stopped or cut keeps what was written, and retrying does not duplicate it.

## Run it

You need [Docker](https://docs.docker.com/get-started/get-docker/). No Claude key is needed.

```bash
docker compose up --build
```

The API is at <http://localhost:8000>. [/health](http://localhost:8000/health) shows whether it and the database respond, and [/docs](http://localhost:8000/docs) lists its endpoints. To use it from the chat, [start the front end](https://github.com/AguusGlz/moto-copilot-web#run-it) too.

To watch an answer arrive bit by bit:

```bash
id=$(curl -s -X POST localhost:8000/v1/conversations | grep -oE '[0-9a-f-]{36}' | head -1)
curl -N localhost:8000/v1/conversations/$id/messages -H 'Content-Type: application/json' \
  -d '{"client_message_id": "11111111-1111-4111-8111-111111111111", "agent": "auto", "content": "Hello"}'
```

## Develop

You need [uv](https://docs.astral.sh/uv/), which also installs Python 3.13.

```bash
docker compose up -d --wait db   # PostgreSQL, with a separate database for tests
uv sync
uv run pytest
```

The checks that run on every PR:

```bash
uv run ruff check
uv run ruff format --check
uv run mypy src
uv run python scripts/export_openapi.py --check   # without --check, it updates the file
bash scripts/check_public.sh     # no keys, real emails or internal registries
```

The topic check is measured separately, with the real model. It makes 75 queries and costs money:

```bash
LLM_PROVIDER=claude ANTHROPIC_API_KEY=... uv run python -m evals.run_scope
```

## Documentation

| Document | What it covers |
|---|---|
| [How it was built](docs/development.md) | The stages, the decisions and the problems along the way |
| [Vision](docs/design/01-vision.md) | Use cases, scope and goals |
| [Architecture](docs/design/02-architecture.md) | Agents, router, registry and RAG |
| [Back end](docs/design/03-backend.md) | Domains, data, endpoints and errors |
| [Front end](docs/design/04-frontend.md) | Organization, screens and prototype |
| [Technology](docs/design/05-technology.md) | What was chosen and why |
| [Testing and evaluations](docs/design/06-testing.md) | How we know it works |
| [Access and limits](docs/design/07-access.md) | Sign-in, permissions and usage limits |
| [Security and accuracy](docs/design/08-security.md) | Guardrails, attacks and data control |
| [Deployment](docs/design/09-deploy.md) | Where and how it is published |
| [Deliveries](docs/design/10-deliveries.md) | The PRs, in order |

The main decisions are in [docs/adr](docs/adr/), and the plan for the first delivery is in [docs/plans](docs/plans/2026-12-24-delivery-1-chat.md).

## About the data

Some motorcycles and their manuals are **fictional**, created to test the search without publishing copyrighted material. They are always labeled as such, and their data is never attributed to a real motorcycle.
