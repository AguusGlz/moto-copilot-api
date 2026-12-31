# 0002. Backend organized by domain

Status: accepted. Date: December 27, 2026.

## Context

The backend will grow by product topic: chat, agents, tools, motorcycles, manuals, profile and access. Each topic has to be easy to find and change without going through all the code.

## Decision

Group the code by domain. Each one has its own routes, logic and data access.

- A domain uses another one only through its `service`, never its `repository`.
- `shared` imports nothing from the domains.
- Claude, the embeddings and the motorcycle API are used behind an interface.

## Alternatives

- **Layered hexagonal.** It strictly separates logic from infrastructure, but a small change means going through several layers. We take from it the idea of using interfaces for external services.

## Consequences

- Everything about a topic is together, in small files.
- The same structure is repeated in every domain.
- Tests can replace the external services and make no real calls.
- The decision is reviewed if the logic grows so much that it needs strict layers.
