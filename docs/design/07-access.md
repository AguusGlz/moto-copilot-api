# Access and limits

This is built in the second stage, in delivery 6. Until then there is a single local user.

## Google sign-in

```
1. The user taps "Sign in with Google"
2. The backend sends them to Google
3. Google returns them to the backend with a single-use code
4. The backend validates the identity and creates the session
5. The browser receives only a session cookie
```

- Who you are (authentication): Google confirms it. We only ask for identity, name and email.
- What you can see (authorization): the backend decides it on every request. Every conversation, profile and saved motorcycle has an owner.
- JavaScript cannot read the cookie. Google's tokens never reach the front end or the model.
- A new account stays pending until the administrator approves it, because every query costs money.
- No BFF is needed: FastAPI handles sign-in and the session.

This sign-in identifies the person in the app. The MCP server's OAuth is a different permission: it authorizes the app to read their garage.

## Administrator and users

| Status or role | What they can do |
|---|---|
| Pending | See the waiting screen |
| Approved | Use the app and see only their own data |
| Expired | Read their history and request a renewal |
| Blocked | Nothing: they cannot sign in and their sessions are closed |
| Administrator | Use the app; approve, renew and block accounts |

- The administrator is defined by their email in an environment variable. It is never simply the first person to sign in.
- The backend checks role and status on every request. Hiding a button is not enough.
- The administrator sees name, email, status and usage, not other people's conversations.

## Usage limits

Approving an account grants it a pass. It ends on its own with whichever comes first.

| Limit | Initial value | When reached |
|---|---|---|
| Expiry | 7 days | The account becomes Expired |
| Balance per user | USD 2 in total | The account becomes Expired |
| Queries per day | 20 | They can ask again the next day |
| Monthly cap for the whole app | USD 20 | Nobody can ask, except the administrator |

- We measure the real cost in tokens, not the number of messages: a long query spends more.
- Before calling the model, the maximum possible cost is reserved; at the end, the real one is deducted. That way, two requests at once do not exceed the balance.
- Expiry deletes nothing. The administrator can renew with one click, and deleting the data is a separate action.
- As a last barrier, the Claude account has its own monthly spending limit.

## Tool credentials

| | Tool over an API | Remote MCP |
|---|---|---|
| Represents | The application | The user |
| Credential | API key stored in the backend | OAuth 2.1 token |
| Who validates it | The external API | The MCP server |
| Example | Look up specifications | Read my garage |

From the first version on, the user travels in the backend's context and never as an argument written by the model. That way, adding authentication does not mean changing the agents.
