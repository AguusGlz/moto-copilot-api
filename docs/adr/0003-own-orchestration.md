# 0003. Agent orchestration with our own code

Status: accepted. Date: December 27, 2026.

## Context

The chat will have three agents: Comparator, Advisor and Workshop. A router decides once who answers, with two agents at most per question. The project also aims to show an understanding of how an agent system works.

## Decision

Write the agent loop with our own code on top of the Claude API.

## Alternatives

- **LangGraph.** It already solves flow, state and retries, but adds another layer to learn and debug.
- **Managed Agents.** Anthropic runs the loop and the environment, but it is in beta and ties the project more to the provider.

## Consequences

- Full control of the flow, which is also easy to explain.
- The loop, the limits and the retries have to be written and tested.
- Claude sits behind an interface, so the tests do not call the real model.
- Moving to LangGraph would make sense if long flows with pauses and approvals appear.
