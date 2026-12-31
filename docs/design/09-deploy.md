# Deployment

Initial proposal: Vercel. It is confirmed when its PR comes up.

## Where each part goes

| Part | Where |
|---|---|
| Front end | Vercel, as static files |
| Backend and Garage MCP | Vercel, FastAPI as a function |
| Database | Managed PostgreSQL with pgvector, such as Neon or Supabase |
| Model | Claude API, over the internet |
| Keys | Backend environment variables; they never reach the front end |

## Branches and environments

There are two projects on Vercel, one per repo.

| Branch | What Vercel publishes | Data and keys |
|---|---|---|
| master | The real version | Production |
| develop | A test version with a fixed address | Separate, for testing |
| PR branches | A temporary version for review | The same test ones |

Google sign-in is tested on develop, because it needs a fixed address.

## Monitoring

Vercel shows errors and metrics, but the free plan keeps little:

| What | What it is for | Free plan |
|---|---|---|
| Logs | See backend errors | 1 hour |
| Metrics | See requests and error rate | 12 hours |
| Alerts | Warn about unusual errors | Not included, from the Pro plan on |

That is why the app keeps its own records, without adding another tool:

- Every error stays in the database with its request_id, route, code and time, without the text of the conversation.
- The runs table already stores agent, model, tokens, cost and timings.
- The administrator sees the latest errors, the spending and the delay on one screen.
- If the database is what fails, Vercel's log remains.

## What to keep in mind

- The free plan allows up to 300 seconds per request, enough for an answer with several tools.
- A Python function can weigh up to 500 MB. The local embeddings model does not fit, so an API one would be used there.
- The registry is built with every new instance. A slow MCP server delays the first answer.
- The front end forwards requests to the backend so they share a domain, which is how the session cookie works. That forwarding waits 120 seconds at most. In a 45-second test with one event per second, they arrived one by one, without bunching up.
- Vercel does not tell the function when the user stops the answer, unless `supportsCancellation` is enabled in `vercel.json`. Without it, the answer is generated and saved in full. The documentation only mentions it for TypeScript, but it was tested and works in Python when the API is called directly. Through the front end's forwarding, the notice does not arrive: that is why the front end also asks for it with `POST /v1/conversations/{id}/messages/stop`, which is recorded in the database and seen by the function that is answering.
- Spending is limited in two places: per user in the app and per month in the Claude account.

Limits checked in Vercel's documentation in December 2026.

Before publishing, costs still have to be compared and the free plan's terms reviewed.
