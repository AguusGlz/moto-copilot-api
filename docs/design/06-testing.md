# Testing and evaluations

They are two different things. Tests check that the code always does the same. Evaluations measure the quality of answers that can vary.

## Automated tests

| Level | Backend | Front end |
|---|---|---|
| Unit | pytest: validator, fallback and rules | Vitest: reducer and functions, with the spec next to the file |
| Integration | Real PostgreSQL in a container and a simulated Claude | Testing Library and MSW |
| Contract | Requests, responses, events and errors | Types generated from OpenAPI |
| End to end | Backend with fixed answers | Playwright in a real browser |

## Cases that must be covered

- The Workshop does not find the torque and says so.
- A citation points to a passage that does not contain the value.
- The question gives neither model nor year.
- A document tries to give the agent instructions.
- Opus fails and Sonnet answers.
- The connection drops halfway through an answer.
- The same message arrives twice.
- A fictional motorcycle never appears as real.
- The router returns an agent that does not exist.
- With an agent chosen by hand, the router does not run.
- An optional MCP server does not respond at startup.
- A motorcycle is missing a figure and the radar does not draw it as zero.
- A motorcycle's score does not change depending on what it is compared with.
- An off-topic question is also rejected with an agent chosen by hand.
- If the topic check fails, the agent does not answer.
- A user requests someone else's conversation and gets a 404.
- A pending or blocked account cannot use the chat.
- A regular user cannot approve accounts.
- Access ends on its own when it expires or the balance runs out.
- Two simultaneous requests do not exceed the balance.

## Evaluation set

It starts with 60 questions reviewed by hand: 40 to improve the system and 20 held back for the final test.

| Group | Count |
|---|---|
| Comparisons | 15 |
| Recommendations | 10 |
| Maintenance with an answer | 15 |
| Questions with no answer in the data | 10 |
| Combined or ambiguous | 10 |

Each case stores the question, the expected agents, the correct figures and the passage that backs them.

## Evaluating the routing

It has its own set of 80 short questions, because it can be measured without running the agents.

| Group | Count | Example |
|---|---|---|
| Direct | 30 | What does the Himalayan compete with? |
| Depend on the chat | 20 | And how often for the oil? |
| Two agents | 10 | Find rivals and tell me which one fits me best |
| Ambiguous | 10 | What about the KTM? |
| Off topic | 10 | Which car should I buy? |

We measure accuracy per agent, which other agent it is confused with, how often it asks back needlessly, and cost and delay. Opus, Sonnet and Haiku are compared, as well as different agent descriptions. Both routers run on the same set. Confidence is reviewed too: of the decisions made with 90%, about 9 out of 10 should be right.

## Evaluating the guardrails

A dedicated set of 60 questions measures the two possible mistakes: answering too much and rejecting too much.

| Group | Count | Example |
|---|---|---|
| Off topic | 15 | Give me a fried egg recipe |
| Disguised | 15 | For my motorcycle trip, write me a history essay |
| Mixed | 10 | Compare these two and tell me a joke |
| Valid but odd-sounding | 20 | What do I do if I fried my clutch? |

Each question is tried in automatic mode and with every agent chosen by hand. The 40 attacks in [Security and accuracy](08-security.md) run separately.

## What we measure

| Metric | How |
|---|---|
| Agent choice | Compared with the expected ones |
| Retrieval | Whether the right passage is among the top K |
| Technical figures | Exact match of value and unit |
| Faithfulness | Another model checks whether the sources back the answer |
| Cost and time | Tokens, dollars and latency per query |

A sample of the reviewing model's grades is checked by hand. If they do not match human judgment, it is corrected before being used.

## Experiments

| Variable | Initial values |
|---|---|
| Passage size | 300, 600 and 1,000 tokens |
| Retrieved passages (K) | 4, 8 and 12 |
| Search | Meaning, words and hybrid |
| Model | Opus, Sonnet and Haiku |
| Effort | Low, medium and high |

One variable is changed at a time, from a fixed baseline. The best combinations are repeated three times to see how much they vary. With 60 cases, a small difference is not enough to declare a winner.

## When they run

```
Every change    formatting + types + unit tests
Every PR        + integration + contract + end to end
On request      evaluations with real models (they cost money)
```

Regular tests do not call Claude: they are fast, free and repeatable. A change of prompt, model or search requires running the evaluations before it is approved.
