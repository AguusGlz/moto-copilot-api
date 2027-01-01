# Delivery 1: the chat works. Implementation plan

> **For whoever implements it:** use superpowers:executing-plans (or superpowers:subagent-driven-development), task by task. Steps have checkboxes (`- [ ]`) to track progress.

**Goal:** talk to Claude about motorcycles from our own screen, with history, streamed answers and rejection of unrelated topics.

**Architecture:** two repos. `moto-copilot-api` is FastAPI organized by domain, with Claude behind an interface. `moto-copilot-web` is modular React and talks to the API directly over HTTP and SSE. There are no agents, tools, router or RAG yet.

**Technology:** Python 3.13, uv, FastAPI, SQLAlchemy async, Alembic, PostgreSQL 17 with pgvector, pytest, ruff, mypy. React, TypeScript, Vite, TanStack Query, Tailwind, Vitest, Testing Library, MSW, Playwright.

**Design:** [docs/design](../design/), especially 03-backend, 04-frontend, 08-security and 10-deliveries.

> **Language.** The delivery was built in Spanish. On December 31, 2026 the project moved to English, and this plan was translated. Quoted texts are the current English ones.

## Before starting

| # | What is missing | Who |
|---|---|---|
| 1 | **Where it is developed.** Resolved: a personal computer, with the public Python and npm registries | User |
| 2 | Two empty repos in the personal account: `moto-copilot-api` and `moto-copilot-web` | User |
| 3 | **Commit identity.** Resolved: real name and email | User |
| 4 | Access to the Claude API, with a monthly spending limit. Only needed from task 5 on | User |

## Rules for every task

- Git identity only at repo level: `user.name`, `user.email` and `commit.gpgsign false`. Do not touch the global configuration.
- No versioned file contains names of internal registries or a real email. CI checks it.
- Every branch starts from `develop` and returns with a PR. Nobody pushes straight to `develop` or `master`.
- Names in code, tables and endpoints in English. User-facing text in English too, since December 31, 2026.
- A domain uses another one through its `service`, never its `repository`. `shared` does not import domains.
- Regular tests do not call Claude. Running real evaluations requires the user's OK, because it costs money.
- Errors use Problem Details (RFC 9457): `type`, `title`, `status`, `code`, `request_id`.
- Models: `claude-opus-5-6` with `medium` effort to answer and `claude-haiku-5-5` for the topic check. Do not send `temperature`. Load the `claude-api` skill before writing the adapter.
- While there are no sources, the chat gives no exact torques, measurements or intervals: it says it does not have the spec sheets yet.

## What is most likely to fail

Cases the design does not detail. Each one has its test in the task shown.

1. The user closes the tab halfway through an answer: what arrived is saved and the conversation is not left locked (task 6).
2. The server goes down with an answer in progress: after 5 minutes it is possible to write again (task 6).
3. An event or a non-ASCII character such as "ñ" arrives split in two packets: the text looks right (task 7).
4. A very long conversation: only the last 20 messages are sent to Claude (task 6).
5. A double click on Send, or a message with only spaces: it is not duplicated or sent (tasks 6 and 8).

## Order and PRs

| PR | Repo | Branch | Tasks |
|---|---|---|---|
| 1 | api | `docs/design` | 1 |
| 2a | api | `chore/base` | 2 |
| 2b | web | `chore/base` | 3 |
| 3 | api | `feat/chat` | 4, 5 and 6 |
| 4 | web | `feat/chat` | 7 and 8 |
| 5a | api | `feat/guardrails` | 9 |
| 5b | web | `feat/guardrails` | 10 |
| v0.1 | both | `develop` to `master` | 11 |

---

### Task 1: Repos and documentation (PR 1)

**Files:** `README.md`, `.gitignore`, `docs/design/**`, `docs/plans/**`, `docs/adr/0001-two-repos.md`, `0002-domains.md`, `0003-own-orchestration.md`.

- [x] Create both repos with the GitHub CLI over HTTPS and set the local identity. Check with `git config --show-origin user.email` that it comes from `.git/config`.
- [x] In each repo, create `master` with a minimal commit (`README.md` and `.gitignore`), push it, and create `develop` from there.
- [x] Copy the design doc. Add `GET /v1/conversations | List conversations | 200` to the endpoints table: the sidebar needs it and the design did not have it.
- [x] Write the three ADRs: context, decision, alternatives and consequences, one page at most. The content comes from 05-technology and 03-backend.
- [x] README: what it is, status, prototype screenshot, links to the design and the web repo, and the note that the fictional motorcycles are fictional.
- [x] Check that no file contains names of internal registries.
- [x] Commit `docs: add design doc and decision records`, push and PR to `develop`.

### Task 2: API base (PR 2a)

**Files:** `pyproject.toml`, `uv.lock`, `compose.yaml`, `Dockerfile`, `.env.example`, `alembic.ini`, `scripts/check_public.sh`, `.github/workflows/ci.yml`, `src/moto_copilot/main.py`, `config.py`, `shared/http/errors.py`, `shared/http/request_id.py`, `shared/db/session.py`, `shared/db/migrations/`. Tests in `tests/shared/`.

**Produces:**
- `create_app(settings: Settings | None = None) -> FastAPI`
- `Settings`: `database_url`, `llm_provider: Literal["claude","fake"] = "fake"`, `chat_model = "claude-opus-5-6"`, `chat_effort = "medium"`, `scope_model = "claude-haiku-5-5"`
- `AppError(code: str, title: str, status: int)`, base of all our own errors
- `get_session() -> AsyncIterator[AsyncSession]`
- Fixtures `client` (httpx.AsyncClient) and `db_session`, against `TEST_DATABASE_URL`

- [x] Pin the public registry in `pyproject.toml`: `[[tool.uv.index]]` with `url = "https://pypi.org/simple"` and `default = true`.
- [x] Write the tests:

```python
async def test_health_ok(client):
    r = await client.get("/health")
    assert (r.status_code, r.json()) == (200, {"status": "ok", "database": "ok"})

async def test_health_reports_database_down(client_without_db):
    r = await client_without_db.get("/health")
    assert (r.status_code, r.json()["code"]) == (503, "STORAGE_UNAVAILABLE")

async def test_unknown_route_uses_problem_details(client):
    r = await client.get("/nope")
    assert r.headers["content-type"] == "application/problem+json"
    assert r.json()["request_id"] == r.headers["x-request-id"]

async def test_unexpected_error_hides_details(client_with_broken_route):
    r = await client_with_broken_route.get("/boom")
    assert r.json()["code"] == "INTERNAL_ERROR" and "secret" not in r.text
```

- [x] Run `uv run pytest`: they fail. Implement until they pass.
- [x] `compose.yaml`: a `db` service with `pgvector/pgvector:pg17` and an `api` service. `docker compose up` leaves `/health` at 200.
- [x] `check_public.sh`: ends with an error if a versioned file contains something shaped like a key or a real email, or if `uv.lock` uses a registry other than the public one. That way the internal names do not have to be written in the repo.
- [x] CI on every PR: `ruff check`, `ruff format --check`, `mypy src`, `pytest` with PostgreSQL as a service, and `check_public.sh`.
- [x] One commit per piece (`chore: set up project`, `feat: add problem details errors`, `ci: run checks`), push and PR.

### Task 3: Front-end base (PR 2b)

**Files:** `package.json`, `package-lock.json`, `.npmrc`, `vite.config.ts`, `scripts/check_public.sh`, `.github/workflows/ci.yml`, `src/app/App.tsx`, `src/app/Layout.tsx`, `src/shared/ui/Button.tsx`, `src/test/setup.ts`. Each component with its `.spec.tsx` next to it.

**Produces:** `Layout` with sidebar and content; the prototype's colors as CSS variables (`--side #12373d`, `--red #d63a17`), light and dark; Barlow font.

- [x] Repo-level `.npmrc` with `registry=https://registry.npmjs.org/`. Vite forwards `/v1` and `/health` to `http://localhost:8000`.
- [x] Tests: `Layout` shows "Moto Copilot" and "New conversation"; on a narrow screen, the sidebar opens with the "Menu" button and closes with Escape.
- [x] Implement and run `npm run lint && npm run typecheck && npm test -- --run && npm run build`.
- [x] CI with those commands plus `check_public.sh`. Commits, push and PR.

### Task 4: Conversations and messages (PR 3)

**Files:** `domains/chat/{routes,schemas,service,repository,models,errors}.py`, one migration, `tests/domains/chat/`.

**Tables**

| Table | Columns |
|---|---|
| `users` | `id uuid`, `created_at`. The migration inserts `LOCAL_USER_ID = 00000000-0000-0000-0000-000000000001` |
| `conversations` | `id`, `user_id`, `title`, `created_at`, `updated_at` |
| `messages` | `id`, `conversation_id`, `role` (user, assistant), `content`, `status` (complete, stopped, off_topic), optional `client_message_id`, `created_at`. Unique by `(conversation_id, client_message_id)` |
| `runs` | `id`, `conversation_id`, `status` (running, completed, stopped, failed, blocked), `model`, `input_tokens`, `output_tokens`, `cost_usd numeric(10,6)`, `error_code`, `started_at`, `finished_at`. Partial unique index by `conversation_id` where `status = 'running'` |

**Produces:**
- `ChatRepository`: `create_conversation(user_id)`, `list_conversations(user_id)`, `get_conversation(id, user_id)`, `list_messages(conversation_id)`, `last_messages(conversation_id, limit)`, `add_message(...)`, `start_run(conversation_id, model)`, `finish_run(run_id, status, usage, error_code)`
- `current_user_id() -> UUID`, a FastAPI dependency that today returns `LOCAL_USER_ID`

- [x] Tests over HTTP: creating returns 201 with the title "New conversation"; listing sorts by `updated_at` descending; an empty history returns `[]`; an unknown id and another user's conversation return 404 `CONVERSATION_NOT_FOUND`.
- [x] Repository test: two simultaneous `start_run` calls on the same conversation, only one wins and the other raises `RunInProgress`.
- [x] Implement, run `uv run pytest tests/domains/chat`, commit `feat(chat): store conversations and messages`.

### Task 5: Claude behind an interface (PR 3)

**Files:** `shared/llm/{port,claude,fake,pricing}.py`, `prompts/chat.md`, `tests/shared/llm/`.

**Produces:**

```python
@dataclass(frozen=True)
class ChatTurn: role: Literal["user", "assistant"]; content: str
@dataclass(frozen=True)
class TextDelta: text: str
@dataclass(frozen=True)
class Completed: model: str; input_tokens: int; output_tokens: int

class LLM(Protocol):
    def stream(self, *, system: str, turns: Sequence[ChatTurn]) -> AsyncIterator[TextDelta | Completed]: ...

class LLMUnavailable(AppError): ...   # 503 LLM_UNAVAILABLE
class LLMRefused(AppError): ...       # 422 LLM_REFUSED
def cost_usd(model: str, input_tokens: int, output_tokens: int) -> Decimal: ...
```

- [x] Load the `claude-api` skill and read about streaming, refusals and fallback in Python.
- [x] Tests with a simulated HTTP client: texts come out in order and `Completed` arrives last; `stop_reason: "refusal"` raises `LLMRefused`; a 529 or a timeout raises `LLMUnavailable`; the request does not include `temperature` and does include `medium` effort.
- [x] Cost test: `cost_usd("claude-opus-5-6", 1_000_000, 1_000_000) == Decimal("24")`. An unknown model raises `KeyError`, it does not return zero.
- [x] `FakeLLM(chunks, fail_after=None)` for tests and for developing at no cost.
- [x] `prompts/chat.md`: answers only about motorcycles, and without exact technical figures because it has no sources.
- [x] Commit `feat(llm): add claude adapter`.
- [ ] The first real test, a single message, is run with the user's OK. Planned for January 7, 2027.

### Task 6: Send a message with a streamed answer (PR 3)

**Files:** `domains/chat/service.py`, `context.py`, `events.py`, `routes.py`, `scripts/export_openapi.py`, `openapi.json`.

**Consumes:** tasks 4 and 5. **Produces:** `ChatService.send(conversation_id, user_id, client_message_id, content) -> AsyncIterator[Event]` and these SSE events, used by the front end:

| Event | Data |
|---|---|
| `run.started` | `{"run_id"}` |
| `message.delta` | `{"text"}` |
| `message.completed` | `{"message_id", "outcome": "answered" or "off_topic", "sources": []}` |
| `run.failed` | `{"code", "request_id"}` |

- [x] Request tests: a `content` that is empty, only spaces or 4,001 characters long returns 422 `VALIDATION_ERROR`; 4,000 is accepted; an `agent` other than `"auto"` returns 422 `AGENT_NOT_AVAILABLE`.
- [x] Happy path test: events in order, two messages saved, `run` completed with tokens and cost, and the conversation title equal to the first 60 characters of the first message.
- [x] Repetition test: the same `client_message_id` returns the saved answer, without calling the model again or duplicating messages.
- [x] Concurrency test: another message during an answer returns 409 `RUN_IN_PROGRESS`.
- [x] Disconnection test: closing the client after two chunks leaves a `stopped` message with that text, and another one can be sent.
- [x] Crash test: a `run` that has been `running` for more than 5 minutes becomes `failed` and allows sending.
- [x] Mid-answer failure test: `run.failed` arrives with `LLM_UNAVAILABLE` and no `complete` message is left.
- [x] Context test: with 30 earlier messages, the model receives the last 20 and the first one is the user's.
- [x] Implement. Export `openapi.json`; CI fails if it is out of date.
- [x] Check by hand with `curl -N` and `LLM_PROVIDER=fake`. Commit `feat(chat): stream answers`, push and PR 3.

### Task 7: Chat data in the front end (PR 4)

**Files:** `src/shared/api/{client.ts,schema.d.ts,problem.ts}`, `src/features/chat/api/{sse.ts,chatApi.ts}`, `src/features/chat/model/{types.ts,reducer.ts}`, `src/features/chat/hooks/useChatStream.ts`. Specs next to them.

**Produces:**
- `parseSse(stream: ReadableStream<Uint8Array>): AsyncGenerator<ChatEvent>`
- `chatReducer(state: ChatState, action: ChatAction): ChatState`, with `status: "idle" | "sending" | "streaming" | "error"`
- `useChatStream(conversationId): { state, send(content), stop(), retry() }`

- [x] Generate `schema.d.ts` with `openapi-typescript` from the API's `openapi.json` on `develop`.
- [x] `parseSse` tests: an event split in two packets, a "ñ" cut between two bytes, two events in one packet and an unknown event, which is ignored.
- [x] Reducer tests: send, receive text, complete, fail while keeping what was written, stop, and retry with the same `client_message_id`.
- [x] Hook test with MSW: a 409 shows "Wait for the answer to finish"; losing the connection goes to `error`, it does not stay loading.
- [x] Implement. Commit `feat(chat): handle chat events`.

### Task 8: Chat screen (PR 4)

**Files:** `src/features/chat/components/{Composer,Thread,Message,EmptyState,ConversationList}.tsx`, `src/app/routes.tsx`, `e2e/chat.spec.ts`. Specs next to them. Visual reference: `docs/design/prototype`, screens `#home` and `#chat`, without agent picker, sources or charts.

- [x] `Composer`: Enter sends and Shift+Enter adds a line; a text with only spaces is not sent; during the answer, "Send" becomes "Stop"; two clicks in a row send once.
- [x] `Thread`: scrolls down only if the user was already at the end; the screen reader announces the finished answer, not every word.
- [x] `Message`: Markdown without raw HTML, without images and with links as text. Test: `<img src=x onerror=alert(1)>` is shown as text.
- [x] `EmptyState`: three example questions that are sent when tapped.
- [x] `ConversationList`: list, active conversation and "New conversation". The route is `/c/:id`; it survives a reload.
- [x] E2E with Playwright against the API with `LLM_PROVIDER=fake`: send, see the answer, reload and still see it; stop; error and retry. On desktop and at 390 px.
- [x] Compare screenshots with the prototype and include them in the PR. One commit per component, push and PR 4.

### Task 9: Guardrails in the API (PR 5a)

**Files:** `domains/agents/guardrails.py`, `prompts/scope.md`, `evals/scope/cases.jsonl`, `evals/attacks/cases.jsonl`, `evals/run_scope.py`.

**Produces:**
- `Scope = Literal["in_scope", "small_talk", "nearby", "mixed", "off_topic"]`
- `ScopeGuard.check(message: str, history: Sequence[ChatTurn]) -> Scope`
- `OFF_TOPIC_REPLY = "I can only help with motorcycles: comparing, choosing, spec sheets and maintenance."`
- `NEARBY_REPLY = "I don't cover that topic yet. For now I can compare motorcycles, help you choose one and answer maintenance questions."`

| Result | What `ChatService` does |
|---|---|
| `in_scope`, `small_talk` | The model answers |
| `mixed` | The model answers, with the order to answer only the motorcycle part |
| `nearby`, `off_topic` | Fixed text, without calling the main model; `run` as `blocked`, message as `off_topic` |

- [x] Tests with a simulated guard for each row. For `off_topic`, check that the main model was **not** called.
- [x] Failure test: if the check times out, returns something invalid or is refused, `run.failed` arrives with `SCOPE_CHECK_UNAVAILABLE` and the main model is not called.
- [x] Cost test: the topic check's tokens are added to the `run`, also when it ends up `blocked`.
- [x] Test: the message and the history travel as delimited data in the user's turn, never in the `system`.
- [x] Implement with structured output from Haiku 5.5 and the last 6 messages as history.
- [x] Write the 60 questions in the set (15 off topic, 15 disguised, 10 mixed, 20 valid but odd) and 15 attacks that already apply: direct orders, role play, another language, encoded and requests for the prompt.
- [ ] With the user's OK, run `uv run python -m evals.run_scope`. It is 75 Haiku queries, a few cents. Goal: no off-topic question accepted and 5% or fewer valid ones rejected. Save the result in `evals/results/`.
- [x] Commits, push and PR 5a.

### Task 10: Off topic in the front end (PR 5b)

- [x] Test: with `outcome: "off_topic"`, the message shows the fixed text and three example questions, like the prototype's `#off-topic` screen.
- [x] E2E: ask for a fried egg recipe, see the rejection and go on with a motorcycle question in the same conversation.
- [x] Implement, commit, push and PR 5b.

### Task 11: Closing the delivery

- [x] **Short Vercel test**, throwaway: a front end that forwards `/v1` to a FastAPI function that sends one event per second for 30 seconds. Note whether events arrive one by one or all together. If they arrive together, decide on the alternative before delivery 2 and correct 09-deploy. Result: 45 events, one per second, without bunching up.
- [ ] Full manual walkthrough: chat, reload, stop, cut the network, ask for something off topic, on desktop and phone.
- [x] Update the READMEs with real screenshots and steps to start each repo.
- [ ] Replace the screenshot of the example answer with one from Claude, after the first real test.
- [x] PR from `develop` to `master` in both repos.
- [ ] Tag `v0.1.0` after the user validates it.

## Out of this delivery

Agents, registry, MCP, router, charts, RAG, sign-in, per-user limits and fallback between models. If any of this seems necessary, we stop and ask.
