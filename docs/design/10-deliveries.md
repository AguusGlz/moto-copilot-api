# Deliveries

The project is built in small PRs. First a simple chat works end to end; then one capability is added at a time. That way, the GitHub history shows how it grew and why.

## How we work

There are two repos, and each one has two permanent branches: master and develop.

| Repo | What it contains |
|---|---|
| moto-copilot-api | Backend, Garage MCP, evaluations and this design doc |
| moto-copilot-web | Front end and end-to-end tests |

This is how a change moves forward:

```
PR branch   ──►  develop   ──►  master  ──►  Vercel
 one step        validated      stable       published
```

- Every branch starts from develop and returns with a PR, once the tests pass and it has been validated.
- When a delivery is complete and stable, develop moves to master with a PR and a version tag, such as v0.1.
- Nobody pushes changes straight to develop or master.
- An urgent fix starts from master and is then brought to develop too.
- The backend publishes its OpenAPI contract, and the front end generates its types from it. A backend change cannot break the published front end.

When a step touches both repos there are two PRs, the backend first and the front end after. In total, 22 steps and 31 PRs:

| Repo | Steps |
|---|---|
| Backend only | 1, 3, 6, 10, 12 to 16, 20 and 21 |
| Front end only | 4 and 11 |
| Both | 2, 5, 7, 8, 9, 17, 18, 19 and 22 |

## Delivery 1: the chat works

| PR | What it includes | How to try it |
|---|---|---|
| 1. Documentation | Design doc, prototypes and README | It reads in full on GitHub |
| 2. Project base | FastAPI, React, PostgreSQL, Docker Compose and automated tests on every PR | Each repo starts with one command |
| 3. Chat in the backend | Conversations, history, Claude and streamed answers | You chat through the API |
| 4. Chat in the front end | Chat screen, states and errors | You chat on screen and the history is still there after reloading |
| 5. Guardrails | Topic check, fixed reply and first attacks | You ask for a fried egg recipe and it does not answer |

## Delivery 2: agents and registry

| PR | What it includes | How to try it |
|---|---|---|
| 6. Registry | Tool cards, configuration and the loop shared by the agents | You add an existing tool to an agent from the configuration |
| 7. Comparator | Catalog of five motorcycles, table and sources | You ask what the Himalayan competes with |
| 8. Comparison charts | Radar, bars and scores | You compare three motorcycles and see where each one wins |
| 9. Advisor and MCP | Profile, Garage MCP and manual agent picker | You change your height and the recommendation changes |

## Delivery 3: routing

| PR | What it includes | How to try it |
|---|---|---|
| 10. Router with Claude | Automatic mode, context and first evaluations | You ask without choosing an agent and the right one answers |
| 11. Routing details | Pop-up with confidence and reason, and buttons when in doubt | You see why each agent answered |

## Delivery 4: RAG and Workshop

| PR | What it includes | How to try it |
|---|---|---|
| 12. Manual search | Loading, passages, embeddings and hybrid search | A question finds the right passage |
| 13. Workshop | Answers with verified citations | It answers the oil change and admits when the figure is missing |

The Workshop is added through configuration. It is the proof that the registry and the router accept a new agent without changes.

## Delivery 5: quality and second router

| PR | What it includes | How to try it |
|---|---|---|
| 14. Evaluations | Both full sets and the experiments | One command generates the report with numbers |
| 15. Fallback and limits | Model switch on failures and a cost cap | You simulate an Opus failure and Sonnet answers |
| 16. Decision model | Jev or Laya as the second router | You turn it on through configuration and compare results |

## Delivery 6: access and deployment

| PR | What it includes | How to try it |
|---|---|---|
| 17. Google sign-in | Session, pending accounts and data with an owner | You sign in with your account; a new account waits |
| 18. Administrator | Users screen to approve and block | You approve an account and only then can it chat |
| 19. Usage limits | Expiry, balance, queries per day and monthly cap | You use up a test account's balance and it stops on its own |
| 20. API key in a tool | Credential stored in the backend | The tool works and the key never reaches the model |
| 21. OAuth in the MCP server | Each user accesses their own garage | One user cannot see another's data |
| 22. Deployment | Vercel, environments, keys and errors screen | You sign in from another computer and chat |

## Rules for every PR

- A single topic, with its tests and any documentation that changes.
- The develop and master branches always work.
- Small commits, with messages that explain the change. They are kept when merging.
- The description says what changes, why and how to try it. If it touches the screen, it includes a screenshot.
- If it touches prompts, tools or MCP, it repeats the attacks in [Security and accuracy](08-security.md).
- If it grows too large to review calmly, it is split.
- The next one starts when the previous one has been tested and validated.
