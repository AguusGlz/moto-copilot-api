# Front end

## Organization

Code is grouped by feature, not by file type. Everything about the chat lives together, and whatever several features use goes in shared.

```
moto-copilot-web/
├── src/
│   ├── app/                 routes, providers, layout
│   ├── features/
│   │   ├── chat/
│   │   │   ├── components/  messages, input, activity
│   │   │   │   ├── Composer.tsx
│   │   │   │   └── Composer.spec.tsx   its test, next to it
│   │   │   ├── hooks/       useChatStream
│   │   │   ├── model/       reducer and types
│   │   │   └── api/
│   │   ├── compare/         radar, bars and table
│   │   ├── profile/         profile and garage
│   │   ├── sources/         sources panel
│   │   ├── auth/            sign-in and session
│   │   └── admin/           users and approvals
│   ├── shared/
│   │   ├── api/             client and generated types
│   │   ├── ui/              buttons, panels, notices
│   │   └── lib/
│   └── test/                utilities and mocks
└── e2e/                     Playwright
```

Each feature is a module: it does not import another one's internal files, only what that folder exports. Each test sits next to its file; only the end-to-end ones live apart, in e2e.

The front end talks to FastAPI directly, with no server in between.

## Patterns

| Need | Decision |
|---|---|
| Server data | TanStack Query: cache, loading and retries |
| Answer in progress | A reducer that processes the events in order |
| Logic and presentation | Hooks hold the logic; components only display |
| Contract with the backend | Types generated from OpenAPI |
| Shareable state | In the URL, such as the motorcycles being compared |
| Global state | No library is added until it is needed |

Events are read with fetch, because EventSource cannot send a POST. The types of each event are defined separately, since OpenAPI does not describe them well.

## Prototypes

You can click through them in [prototype/index.html](prototype/index.html). The technical values are examples.

Home, with the agent picker open.

![Home and agent picker](prototype/img/agents.png)

The Comparator's answer, with charts and sources.

![Answer with charts and sources](prototype/img/chat.png)

Routing details, after tapping how the agent was chosen.

![Routing details](prototype/img/routing.png)

The router is unsure and offers options.

![Options when the router is unsure](prototype/img/unsure.png)

The Workshop's answer, with the manual passage and the fictional motorcycle notice.

![The Workshop's answer](prototype/img/workshop.png)

On a phone only the chat is visible. History and sources open as panels.

![Phone screens](prototype/img/mobile.png)

## Comparison with charts

When comparing 2 to 4 motorcycles, the chat builds a panel with the same data in three views.

| View | What it is for |
|---|---|
| Radar | See at a glance where each one stands out |
| Bars | See the real value of the chosen category, with its unit |
| Table | Check every figure and its sources; it also serves screen readers |

Comparison panel, with example values.

![Comparison panel](prototype/img/compare.png)

Each category comes from specific figures:

| Category | What it is calculated from |
|---|---|
| Performance | Power, torque and top speed |
| Range | Tank and fuel consumption |
| Equipment | A fixed list: ABS, traction control, display and others |
| Price | Reference price, with country, currency and date |
| Lightness | Kerb weight |
| Resale | Added once there is a reliable source |

- Scores go from 0 to 100, on a fixed scale per segment. That way they do not change depending on which motorcycle it is compared with.
- Further out is always better: less weight and a lower price score more points.
- If a figure is missing, the category leaves the radar and the user is told. It is never drawn as zero.
- There is no overall winner. The panel says where each one wins, and a gap of less than 5 points is a tie.
- You can hide a motorcycle or tap a category to see its bars. With four motorcycles, one is highlighted at a time.

## UX decisions

- Show the work in plain words: "Comparing spec sheets". Technical detail opens on request.
- Put each citation next to its figure. Tapping it opens the exact passage.
- Flag figures that conflict, are old or are missing. Do not hide them.
- Show a permanent notice if the motorcycle or the manual is fictional.
- Ask for model and year before answering about maintenance.
- Offer example questions when the chat is empty.
- Pick the agent next to the text field. Automatic is the default.
- Show which agent answered and why, and allow asking another one the same question.
- If the router is unsure, offer the agents as buttons.
- If the question is not about motorcycles, say so in one line and offer example questions.
- Open the routing details in a pop-up: router used, confidence, reason and delay. Its design is defined with the front end.
- Show confidence as high, medium or low until the number proves reliable.
- Allow stopping an answer, and keep what the user wrote if something fails.

## Message states

```
sending → consulting agents → writing → complete
                 │                │
                 └────► error ◄───┘
                          │
                        retry
```

## UI decisions

| Topic | Decision |
|---|---|
| Style | Understated, focused on reading and data |
| Color | Petrol blue for navigation and red for the main action; green and amber only for states |
| Theme | Light and dark, following the system |
| Components | Tailwind CSS and shadcn/ui, adapted to the project |
| Tables on phones | Fixed first column and horizontal scrolling |
| Accessibility | Target WCAG 2.2 AA, full keyboard support and visible focus |

States are never told apart by color alone. Screen readers announce state changes and the final answer, not every word as it arrives.
