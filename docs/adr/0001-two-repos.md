# 0001. Two repos: API and web

Status: accepted. Date: December 27, 2026.

## Context

Moto Copilot has a Python backend and a TypeScript front end. They use different tools, tests and release schedules.

## Decision

Use two repos:

- `moto-copilot-api`: backend, Garage MCP, evaluations and design documentation.
- `moto-copilot-web`: front end and end-to-end tests.

The API publishes its contract in `openapi.json` and the front end generates its types from it.

## Alternatives

- **A single repo.** A change that touches both parts goes into one PR, but it mixes two ecosystems and two releases.

## Consequences

- Each part is versioned, tested and published separately.
- A change that touches both sides needs two PRs: the API first and the front end after.
- The API cannot break the front end that is already published.
- The decision is reviewed if coordinating changes costs too much.
