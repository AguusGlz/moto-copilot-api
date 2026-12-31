# Technology decisions

The criterion is to choose the simplest thing that does the job and write down what would make us change. In the repo, every important decision has its [ADR](../adr/).

## Summary

| Choice | Why | When it would change |
|---|---|---|
| Python | Strong ecosystem for RAG and evaluations; official Claude and MCP SDKs | If the whole team worked in TypeScript |
| FastAPI | Asynchronous, typed, with OpenAPI and streamed responses | Django, if a large admin panel were needed |
| Architecture by domain | Each topic together, with small files; details in [Backend](03-backend.md) | Strict layers, if the logic grew a lot |
| React, TypeScript and Vite | Handles an interface with a lot of state well, without another server | Next.js, if there were public pages for Google |
| Recharts | Radar and bars in React with little code | D3, if very particular charts were needed |
| PostgreSQL and pgvector | Spec sheets, history and vectors in a single database | A dedicated vector database, if measurements call for it |
| Server-Sent Events | The server sends and the user only listens; it is plain HTTP | WebSocket, if there were voice or live collaboration |
| Docker Compose | Starts everything the same way on any machine | Defined with the deployment |
| Two repos, front and back | Each part is versioned and published separately | A single repo, if coordinating changes cost too much |
| Google sign-in | Nobody creates another password; a known standard (OpenID Connect) | An identity provider, if more ways to sign in were needed |

## Decision: orchestration

| Option | For | Against |
|---|---|---|
| Own code on the Claude API | Full control and easy to explain | The loop has to be written and tested |
| LangGraph | Flow, state and retries already solved | Another layer to learn and debug |
| Managed Agents | Anthropic runs the loop and the environment | It is in beta and ties the project more to the provider |

We use our own code, as recorded in [ADR 0003](../adr/0003-own-orchestration.md). There are three agents with a short flow, and the goal is to show an understanding of how it works. LangGraph would make sense if long flows with pauses and approvals appeared.

## Decision: how to route

| Option | For | Against |
|---|---|---|
| Model with structured output (first router) | Understands context and combined requests; explains its choice | Adds one call per message |
| Decision model, such as Jev (second router) | Built to choose between options with a probability | Requires access; not yet measured with our questions |
| Embedding similarity | Very fast and cheap | Fails with short questions that depend on the chat |
| Rules and keywords | Predictable and free | Breaks with every new way of asking |

An orchestrator that asks back over several rounds is ruled out: with three agents it adds cost and waiting, and it is harder to evaluate. If routing turned out slow, a smaller model is tried first.

## Models

The router and the agents start with Claude Opus 5.6 at medium effort, to have a quality baseline. The evaluations then compare Sonnet 5.6 and Haiku 5.5 in each role. The router is the first candidate for a smaller model. We use the cheapest one that keeps the quality.

| Model | Input per million tokens | Output per million tokens |
|---|---|---|
| Claude Opus 5.6 | USD 4 | USD 20 |
| Claude Sonnet 5.6 | USD 2 | USD 10 |
| Claude Haiku 5.5 | USD 0.10 | USD 0.50 |

Reference prices from December 2026; Haiku costs more for requests over 100,000 tokens. We do not experiment with temperature, because the current API rejects that parameter. We compare effort levels instead.

## Embeddings

Initial proposal: BGE-M3, an open multilingual model that runs on the machine. It avoids a cost per query and does not send private manuals to another provider for indexing. The retrieved passages are sent to Claude to answer. It does not fit on Vercel: the model weighs over 2 GB and the limit for Python is 500 MB. That is why it is compared with an API alternative, which is the likely option if we publish there.

## External motorcycle API

Candidate: API Ninjas. It lists more than 20,000 models, and its free plan does not allow commercial use. Three points have to be confirmed before integrating it:

- Whether it includes the five chosen motorcycles.
- How many queries the free plan allows.
- Whether its terms allow storing the results.

## Risks

| Risk | How it is reduced |
|---|---|
| Sources disagree on a figure | Store both, flag the conflict and give priority to the manufacturer |
| Malicious instructions inside a document | Treat the text as data and give agents no write tools |
| Higher cost than expected | A limit per conversation and a token record per agent |
| Evaluations tailored to the system | Keep development cases apart from final test cases |
| Too much scope | Finish and validate one agent before adding another |
