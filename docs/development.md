# How it was built

This page tells how Moto Copilot got to where it is: what was done at each stage, which decisions were made and what went wrong. Each step links to the PR or document that backs it.

## The method

1. **Design first.** The [design](design/), a clickable [prototype](design/prototype/index.html) and the first [decision records](adr/) were written before any code.
2. **Then a plan.** The [plan for delivery 1](plans/2026-12-24-delivery-1-chat.md) splits the work into tasks, each with its tests. It also lists what was most likely to fail.
3. **Small PRs.** Each one covers a single topic, with its tests, and says what changes, why and how to try it. CI has to pass before it is merged.
4. **Free by default.** Tests and local development use a simulated model. Calling the real one is a separate, deliberate step, because it costs money.

The code was written with [Claude Code](https://claude.com/claude-code), an AI coding assistant, as the commits and PRs state. The project's author set the direction and approved what was merged.

## The stages

| Date | Stage | API | Web |
|---|---|---|---|
| December 22–27, 2026 | Design, prototype, plan and first decisions | [PR 1](https://github.com/AguusGlz/moto-copilot-api/pull/1) | |
| December 27–28 | Project base: database, errors, theme and CI | [PR 2](https://github.com/AguusGlz/moto-copilot-api/pull/2) | [PR 1](https://github.com/AguusGlz/moto-copilot-web/pull/1) |
| December 28–31 | Chat with history and streamed answers | [PR 3](https://github.com/AguusGlz/moto-copilot-api/pull/3) | [PR 2](https://github.com/AguusGlz/moto-copilot-web/pull/2) |
| December 28–31 | First deployment on Vercel | [PR 4](https://github.com/AguusGlz/moto-copilot-api/pull/4) | [PR 3](https://github.com/AguusGlz/moto-copilot-web/pull/3) |
| December 31 | Stopping an answer, also behind a proxy | [PR 5](https://github.com/AguusGlz/moto-copilot-api/pull/5) | [PR 4](https://github.com/AguusGlz/moto-copilot-web/pull/4) |
| December 31 | Topic check | [PR 6](https://github.com/AguusGlz/moto-copilot-api/pull/6) | [PR 5](https://github.com/AguusGlz/moto-copilot-web/pull/5) |
| December 31 | Delivery 1 reaches `master` | [PR 7](https://github.com/AguusGlz/moto-copilot-api/pull/7) | [PR 6](https://github.com/AguusGlz/moto-copilot-web/pull/6) |

The project was built in Spanish and moved to English on December 31, 2026. That is why older commits are in Spanish. The PR descriptions were translated afterwards.

## Decisions that shaped it

| Decision | Why | What it costs |
|---|---|---|
| [Two repos](adr/0001-two-repos.md), API and web | Each one has its own tools, tests and releases | A change that touches both needs two PRs |
| [Back end by domain](adr/0002-domains.md) | Everything about a topic is together | The structure repeats in every domain |
| [Our own agent loop](adr/0003-own-orchestration.md) | Full control, and it shows how an agent system works | Limits and retries have to be written and tested |
| Claude behind an interface | Tests make no real calls, and a simulated model runs by default | One more layer to keep in step with the SDK |
| Types generated from `openapi.json` | The front end finds out about a contract change when it compiles | The file has to be updated; CI fails if it is not |
| No exact figures without sources | A wrong torque is dangerous | For now the chat says it does not have the spec sheets |

## Problems along the way

**Stopping did not stop.** On Vercel, when the user pressed Stop, the web app closed the connection, but its proxy did not tell the API. The answer kept being generated and was saved in full. An explicit request to stop was added: it is recorded in the database, so it is seen even if another process is answering. ([API PR 5](https://github.com/AguusGlz/moto-copilot-api/pull/5), [web PR 4](https://github.com/AguusGlz/moto-copilot-web/pull/4))

**Would long answers arrive in one block?** A proxy can hold events back and deliver them together. This was tested on Vercel with a 45-second answer that sent one event per second: all 45 arrived one by one. The result is in [Deployment](design/09-deploy.md).

**Retrying could duplicate or reorder.** Each message carries an identifier chosen by the browser. Repeating it returns the saved answer, or generates it again if it was cut. If the conversation has already moved on, the API says so instead of answering out of order. ([API PR 3](https://github.com/AguusGlz/moto-copilot-api/pull/3))

**Checking for private names without publishing them.** A list of forbidden names in a public repo would reveal them. The CI check looks for shapes instead: keys, real emails and dependencies from any registry other than the public one. ([API PR 2](https://github.com/AguusGlz/moto-copilot-api/pull/2))

## How it is tested

- **API:** 87 tests against a real PostgreSQL. Disconnections and simultaneous messages run against a real server.
- **Web:** 56 component and logic tests, and 6 walkthroughs in a real browser, each on desktop and phone sizes.
- **Topic check:** 60 questions and 15 attacks are written and ready to run. There are no results yet.

## What is still missing

- The first conversation with the real model.
- The topic check's numbers, with a goal of no off-topic question accepted and at most 5% of valid ones declined.
- A full manual walkthrough on desktop and phone, and then the `v0.1.0` tag.

After that comes [delivery 2](design/10-deliveries.md): the tool registry and the first agents.
