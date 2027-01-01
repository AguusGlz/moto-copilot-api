# Moto Copilot: design doc

Status: draft, under validation. Date: December 22, 2026. The name is provisional.

## The idea

A chat specialized in motorcycles that helps you choose which one to buy and how to look after it. You pick a specialist agent or leave it on automatic, and a router decides who answers based on the question and its context. Each answer shows who took part, which tools were used and where every figure came from.

The project is also a showcase of AI engineering: RAG, agents, tools, MCP, model fallback and evaluations with numbers.

## Use cases

| Case | Example | Who takes part |
|---|---|---|
| Find rivals | I want a Himalayan 450. What does it compete with? | Comparator |
| Choose a motorcycle | I'm 1.70 m tall and ride on road and gravel. Which one suits me? | Comparator and Advisor |
| Do maintenance | How often do I change the oil? | Workshop |
| Combined question | Which of these two is easier to maintain? | Comparator and Workshop |
| Missing detail | What torque does the axle take? (without naming the motorcycle) | The chat asks for model and year |

## Scope of the first version

- A chat in English with streamed answers, history and sources.
- Three agents: Comparator, Advisor and Workshop, chosen by hand or automatically.
- MCP servers and agents added through configuration, without touching the code.
- Five motorcycles: Himalayan 450, KTM 390 Adventure, CFMOTO 450MT, BMW G 310 GS and Triumph Scrambler 400 X.
- Real spec sheets, with a source and a date for every figure.
- Comparison of 2 to 4 motorcycles inside the chat, with a radar chart, bars and a table.
- Manuals for fictional motorcycles, labeled as such, to test the RAG and be able to publish them.
- A single local user.

## Out of scope for now

- Authentication. It is the second stage: Google sign-in, user approval, an API key in a tool and OAuth in the MCP server.
- A full catalog of every brand. It grows once the process works with five motorcycles.
- Live prices, purchases or financing. Only a reference price is used, with its date.
- Mechanical diagnosis from photos or sounds.

## Non-negotiable rules

- A torque, a measurement or an interval is shown only if it appears in a retrieved source. If it does not, the chat says it could not find it.
- A fictional figure is never attributed to a real motorcycle.
- Copyrighted manuals stay in a private database and out of GitHub.
- The model never receives credentials.
- The chat only answers about motorcycles. Any other topic gets a fixed reply.

## How we know it works

Initial goals. They are adjusted after the first measurement.

| What we measure | Goal |
|---|---|
| Picks the right agents | 90% or more |
| Finds the right passage among those retrieved | 85% or more |
| Technical values not backed by a source | 0 in the evaluation set |
| Admits it does not know when a figure is missing | 95% or more |
| Off-topic answers | 0 in the evaluation set |
| Motorcycle questions rejected by mistake | 5% or less |
| First visible sign of progress in the chat | Under 2 seconds |

## Order of work

1. Validate this document and write the plan.
2. Project base and a working chat, with backend and front end.
3. Registry of tools and MCP, with the Comparator and the Advisor.
4. Router, its details on screen and its evaluations.
5. RAG and the Workshop agent, with verified citations.
6. Full evaluations, fallback and a second router based on a decision model.
7. Second stage: authentication. Then, deployment.

Each step is tested and validated before the next one starts. Every PR is described in [Deliveries](10-deliveries.md).
