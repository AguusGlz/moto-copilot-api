# Entrega 1: el chat funciona. Plan de implementación

> **Para quien implemente:** usar superpowers:executing-plans (o superpowers:subagent-driven-development), tarea por tarea. Los pasos llevan casillas (`- [ ]`) para seguir el avance.

**Objetivo:** conversar con Claude sobre motos desde una pantalla propia, con historial, respuesta progresiva y rechazo de temas ajenos.

**Arquitectura:** dos repos. `moto-copilot-api` es FastAPI organizado por dominios, con Claude detrás de una interfaz. `moto-copilot-web` es React por módulos y habla directo con la API por HTTP y SSE. Todavía no hay agentes, tools, router ni RAG.

**Tecnologías:** Python 3.13, uv, FastAPI, SQLAlchemy async, Alembic, PostgreSQL 17 con pgvector, pytest, ruff, mypy. React, TypeScript, Vite, TanStack Query, Tailwind, Vitest, Testing Library, MSW, Playwright.

**Diseño:** [docs/design](../design/), en especial 03-backend, 04-frontend, 08-seguridad y 10-entregas.

## Antes de empezar

| # | Qué falta | Quién |
|---|---|---|
| 1 | **Dónde se desarrolla.** Resuelto: una computadora personal, con los registros públicos de Python y npm | Usuario |
| 2 | Dos repos vacíos en la cuenta personal: `moto-copilot-api` y `moto-copilot-web` | Usuario |
| 3 | **Identidad de los commits.** Resuelto: nombre y email reales | Usuario |
| 4 | Acceso a la API de Claude, con límite de gasto mensual. Recién hace falta en la tarea 5 | Usuario |

## Reglas para todas las tareas

- Identidad de git solo a nivel repo: `user.name`, `user.email` y `commit.gpgsign false`. No tocar la configuración global.
- Ningún archivo versionado contiene nombres de registros internos ni un email real. CI lo comprueba.
- Cada rama sale de `develop` y vuelve con un PR. Nadie sube directo a `develop` ni a `master`.
- Nombres de código, tablas y endpoints en inglés. Textos para el usuario en español rioplatense.
- Un dominio usa a otro por su `service`, nunca por su `repository`. `shared` no importa dominios.
- Los tests comunes no llaman a Claude. Correr evaluaciones reales requiere el OK del usuario, porque cuesta dinero.
- Errores con Problem Details (RFC 9457): `type`, `title`, `status`, `code`, `request_id`.
- Modelos: `claude-opus-5-6` con esfuerzo `medium` para responder y `claude-haiku-5-5` para el control de tema. No enviar `temperature`. Cargar la skill `claude-api` antes de escribir el adaptador.
- Mientras no haya fuentes, el chat no da torques, medidas ni intervalos exactos: dice que todavía no tiene las fichas.

## Lo que más puede fallar

Casos que el diseño no detalla. Cada uno tiene su test en la tarea indicada.

1. El usuario cierra la pestaña a mitad de una respuesta: se guarda lo recibido y la conversación no queda bloqueada (tarea 6).
2. El servidor se cae con una respuesta en curso: a los 5 minutos se puede volver a escribir (tarea 6).
3. Un evento o una "ñ" llegan partidos en dos paquetes: el texto se ve bien (tarea 7).
4. Una conversación muy larga: se envían a Claude solo los últimos 20 mensajes (tarea 6).
5. Doble clic en Enviar o un mensaje solo con espacios: no se duplica ni se envía (tareas 6 y 8).

## Orden y PR

| PR | Repo | Rama | Tareas |
|---|---|---|---|
| 1 | api | `docs/design` | 1 |
| 2a | api | `chore/base` | 2 |
| 2b | web | `chore/base` | 3 |
| 3 | api | `feat/chat` | 4, 5 y 6 |
| 4 | web | `feat/chat` | 7 y 8 |
| 5a | api | `feat/guardrails` | 9 |
| 5b | web | `feat/guardrails` | 10 |
| v0.1 | los dos | `develop` a `master` | 11 |

---

### Tarea 1: Repos y documentación (PR 1)

**Archivos:** `README.md`, `.gitignore`, `docs/design/**`, `docs/plans/**`, `docs/adr/0001-dos-repos.md`, `0002-dominios.md`, `0003-orquestacion-propia.md`.

- [x] Crear los dos repos con GitHub CLI por HTTPS y configurar la identidad local. Comprobar con `git config --show-origin user.email` que sale de `.git/config`.
- [x] En cada repo, crear `master` con un commit mínimo (`README.md` y `.gitignore`), subirla, y crear `develop` desde ahí.
- [x] Copiar el design doc. Agregar a la tabla de endpoints `GET /v1/conversations | Listar conversaciones | 200`: la barra lateral lo necesita y el diseño no lo tenía.
- [x] Escribir los tres ADR: contexto, decisión, alternativas y consecuencias, una página como máximo. El contenido sale de 05-tecnologias y 03-backend.
- [x] README: qué es, estado, captura del prototipo, enlaces al diseño y al repo web, y la aclaración de que las motos ficticias son ficticias.
- [x] Verificar que ningún archivo contenga nombres de registros internos.
- [x] Commit `docs: add design doc and decision records`, push y PR a `develop`.

### Tarea 2: Base de la API (PR 2a)

**Archivos:** `pyproject.toml`, `uv.lock`, `compose.yaml`, `Dockerfile`, `.env.example`, `alembic.ini`, `scripts/check_public.sh`, `.github/workflows/ci.yml`, `src/moto_copilot/main.py`, `config.py`, `shared/http/errors.py`, `shared/http/request_id.py`, `shared/db/session.py`, `shared/db/migrations/`. Tests en `tests/shared/`.

**Produce:**
- `create_app(settings: Settings | None = None) -> FastAPI`
- `Settings`: `database_url`, `llm_provider: Literal["claude","fake"] = "fake"`, `chat_model = "claude-opus-5-6"`, `chat_effort = "medium"`, `scope_model = "claude-haiku-5-5"`
- `AppError(code: str, title: str, status: int)`, base de todos los errores propios
- `get_session() -> AsyncIterator[AsyncSession]`
- Fixtures `client` (httpx.AsyncClient) y `db_session`, contra `TEST_DATABASE_URL`

- [x] Fijar el registro público en `pyproject.toml`: `[[tool.uv.index]]` con `url = "https://pypi.org/simple"` y `default = true`.
- [x] Escribir los tests:

```python
async def test_health_ok(client):
    r = await client.get("/health")
    assert (r.status_code, r.json()) == (200, {"status": "ok", "database": "ok"})

async def test_health_reports_database_down(client_without_db):
    r = await client_without_db.get("/health")
    assert (r.status_code, r.json()["code"]) == (503, "STORAGE_UNAVAILABLE")

async def test_unknown_route_uses_problem_details(client):
    r = await client.get("/nope")
    assert r.headers["content-type"] == "application/problem+json"
    assert r.json()["request_id"] == r.headers["x-request-id"]

async def test_unexpected_error_hides_details(client_with_broken_route):
    r = await client_with_broken_route.get("/boom")
    assert r.json()["code"] == "INTERNAL_ERROR" and "secret" not in r.text
```

- [x] Correr `uv run pytest`: fallan. Implementar hasta que pasen.
- [x] `compose.yaml`: servicio `db` con `pgvector/pgvector:pg17` y servicio `api`. `docker compose up` deja `/health` en 200.
- [x] `check_public.sh`: termina con error si un archivo versionado contiene algo con forma de clave o un email real, o si `uv.lock` usa un registro que no sea el público. Así no hace falta escribir los nombres internos en el repo.
- [x] CI en cada PR: `ruff check`, `ruff format --check`, `mypy src`, `pytest` con PostgreSQL como servicio, y `check_public.sh`.
- [x] Commits por pieza (`chore: set up project`, `feat: add problem details errors`, `ci: run checks`), push y PR.

### Tarea 3: Base del front (PR 2b)

**Archivos:** `package.json`, `package-lock.json`, `.npmrc`, `vite.config.ts`, `scripts/check_public.sh`, `.github/workflows/ci.yml`, `src/app/App.tsx`, `src/app/Layout.tsx`, `src/shared/ui/Button.tsx`, `src/test/setup.ts`. Cada componente con su `.spec.tsx` al lado.

**Produce:** `Layout` con barra lateral y contenido; colores del prototipo como variables CSS (`--side #12373d`, `--red #d63a17`), claro y oscuro; fuente Barlow.

- [x] `.npmrc` del repo con `registry=https://registry.npmjs.org/`. Vite reenvía `/v1` y `/health` a `http://localhost:8000`.
- [x] Tests: `Layout` muestra "Moto Copilot" y "Nueva conversación"; en pantalla angosta, la barra se abre con el botón "Menú" y se cierra con Escape.
- [x] Implementar y correr `npm run lint && npm run typecheck && npm test -- --run && npm run build`.
- [x] CI con esos comandos más `check_public.sh`. Commits, push y PR.

### Tarea 4: Conversaciones y mensajes (PR 3)

**Archivos:** `domains/chat/{routes,schemas,service,repository,models,errors}.py`, una migración, `tests/domains/chat/`.

**Tablas**

| Tabla | Columnas |
|---|---|
| `users` | `id uuid`, `created_at`. La migración inserta `LOCAL_USER_ID = 00000000-0000-0000-0000-000000000001` |
| `conversations` | `id`, `user_id`, `title`, `created_at`, `updated_at` |
| `messages` | `id`, `conversation_id`, `role` (user, assistant), `content`, `status` (complete, stopped, off_topic), `client_message_id` opcional, `created_at`. Único por `(conversation_id, client_message_id)` |
| `runs` | `id`, `conversation_id`, `status` (running, completed, stopped, failed, blocked), `model`, `input_tokens`, `output_tokens`, `cost_usd numeric(10,6)`, `error_code`, `started_at`, `finished_at`. Índice único parcial por `conversation_id` donde `status = 'running'` |

**Produce:**
- `ChatRepository`: `create_conversation(user_id)`, `list_conversations(user_id)`, `get_conversation(id, user_id)`, `list_messages(conversation_id)`, `last_messages(conversation_id, limit)`, `add_message(...)`, `start_run(conversation_id, model)`, `finish_run(run_id, status, usage, error_code)`
- `current_user_id() -> UUID`, dependencia de FastAPI que hoy devuelve `LOCAL_USER_ID`

- [x] Tests por HTTP: crear devuelve 201 con título "Nueva conversación"; listar ordena por `updated_at` descendente; historial vacío devuelve `[]`; id inexistente y conversación de otro usuario devuelven 404 `CONVERSATION_NOT_FOUND`.
- [x] Test de repositorio: dos `start_run` simultáneos sobre la misma conversación, uno solo gana y el otro lanza `RunInProgress`.
- [x] Implementar, correr `uv run pytest tests/domains/chat`, commit `feat(chat): store conversations and messages`.

### Tarea 5: Claude detrás de una interfaz (PR 3)

**Archivos:** `shared/llm/{port,claude,fake,pricing}.py`, `prompts/chat.md`, `tests/shared/llm/`.

**Produce:**

```python
@dataclass(frozen=True)
class ChatTurn: role: Literal["user", "assistant"]; content: str
@dataclass(frozen=True)
class TextDelta: text: str
@dataclass(frozen=True)
class Completed: model: str; input_tokens: int; output_tokens: int

class LLM(Protocol):
    def stream(self, *, system: str, turns: Sequence[ChatTurn]) -> AsyncIterator[TextDelta | Completed]: ...

class LLMUnavailable(AppError): ...   # 503 LLM_UNAVAILABLE
class LLMRefused(AppError): ...       # 422 LLM_REFUSED
def cost_usd(model: str, input_tokens: int, output_tokens: int) -> Decimal: ...
```

- [x] Cargar la skill `claude-api` y leer streaming, rechazos y fallback en Python.
- [x] Tests con el cliente HTTP simulado: los textos salen en orden y `Completed` llega último; `stop_reason: "refusal"` lanza `LLMRefused`; un 529 o un timeout lanza `LLMUnavailable`; el pedido no incluye `temperature` y sí esfuerzo `medium`.
- [x] Test de costo: `cost_usd("claude-opus-5-6", 1_000_000, 1_000_000) == Decimal("24")`. Un modelo desconocido lanza `KeyError`, no devuelve cero.
- [x] `FakeLLM(chunks, fail_after=None)` para tests y para desarrollar sin costo.
- [x] `prompts/chat.md`: responde en español rioplatense, solo sobre motos, y sin datos técnicos exactos porque no tiene fuentes.
- [x] Commit `feat(llm): add claude adapter`.
- [ ] La primera prueba real, un único mensaje, se hace con el OK del usuario. Prevista para el 7 de enero de 2027.

### Tarea 6: Enviar un mensaje con respuesta progresiva (PR 3)

**Archivos:** `domains/chat/service.py`, `context.py`, `events.py`, `routes.py`, `scripts/export_openapi.py`, `openapi.json`.

**Consume:** tareas 4 y 5. **Produce:** `ChatService.send(conversation_id, user_id, client_message_id, content) -> AsyncIterator[Event]` y estos eventos SSE, que usa el front:

| Evento | Datos |
|---|---|
| `run.started` | `{"run_id"}` |
| `message.delta` | `{"text"}` |
| `message.completed` | `{"message_id", "outcome": "answered" o "off_topic", "sources": []}` |
| `run.failed` | `{"code", "request_id"}` |

- [x] Tests del pedido: `content` vacío, solo con espacios o de 4001 caracteres devuelve 422 `VALIDATION_ERROR`; 4000 se acepta; `agent` distinto de `"auto"` devuelve 422 `AGENT_NOT_AVAILABLE`.
- [x] Test del camino normal: eventos en orden, dos mensajes guardados, `run` completado con tokens y costo, y título de la conversación igual a los primeros 60 caracteres del primer mensaje.
- [x] Test de repetición: el mismo `client_message_id` devuelve la respuesta guardada, sin llamar otra vez al modelo ni duplicar mensajes.
- [x] Test de concurrencia: otro mensaje durante una respuesta devuelve 409 `RUN_IN_PROGRESS`.
- [x] Test de desconexión: al cerrar el cliente después de dos fragmentos, queda un mensaje `stopped` con ese texto y se puede enviar otro.
- [x] Test de caída: un `run` en `running` con más de 5 minutos pasa a `failed` y permite enviar.
- [x] Test de falla a mitad: llega `run.failed` con `LLM_UNAVAILABLE` y no queda un mensaje `complete`.
- [x] Test de contexto: con 30 mensajes previos, el modelo recibe los últimos 20 y el primero es del usuario.
- [x] Implementar. Exportar `openapi.json`; CI falla si quedó desactualizado.
- [x] Comprobar a mano con `curl -N` y `LLM_PROVIDER=fake`. Commit `feat(chat): stream answers`, push y PR 3.

### Tarea 7: Datos del chat en el front (PR 4)

**Archivos:** `src/shared/api/{client.ts,schema.d.ts,problem.ts}`, `src/features/chat/api/{sse.ts,chatApi.ts}`, `src/features/chat/model/{types.ts,reducer.ts}`, `src/features/chat/hooks/useChatStream.ts`. Specs al lado.

**Produce:**
- `parseSse(stream: ReadableStream<Uint8Array>): AsyncGenerator<ChatEvent>`
- `chatReducer(state: ChatState, action: ChatAction): ChatState`, con `status: "idle" | "sending" | "streaming" | "error"`
- `useChatStream(conversationId): { state, send(content), stop(), retry() }`

- [x] Generar `schema.d.ts` con `openapi-typescript` desde el `openapi.json` de `develop` en la API.
- [x] Tests de `parseSse`: un evento partido en dos paquetes, una "ñ" cortada entre dos bytes, dos eventos en un paquete y un evento desconocido, que se ignora.
- [x] Tests del reducer: enviar, recibir texto, completar, fallar conservando lo escrito, detener y reintentar con el mismo `client_message_id`.
- [x] Test del hook con MSW: un 409 muestra "Esperá a que termine la respuesta"; perder la conexión pasa a `error`, no queda cargando.
- [x] Implementar. Commit `feat(chat): handle chat events`.

### Tarea 8: Pantalla de chat (PR 4)

**Archivos:** `src/features/chat/components/{Composer,Thread,Message,EmptyState,ConversationList}.tsx`, `src/app/routes.tsx`, `e2e/chat.spec.ts`. Specs al lado. Referencia visual: `docs/design/prototipo`, pantallas `#inicio` y `#chat`, sin selector de agente, fuentes ni gráficos.

- [x] `Composer`: Enter envía y Shift+Enter agrega una línea; un texto solo con espacios no se envía; durante la respuesta, "Enviar" pasa a "Detener"; dos clics seguidos envían una vez.
- [x] `Thread`: baja solo si el usuario ya estaba al final; el lector de pantalla anuncia la respuesta terminada, no cada palabra.
- [x] `Message`: Markdown sin HTML crudo, sin imágenes y con enlaces como texto. Test: `<img src=x onerror=alert(1)>` se muestra como texto.
- [x] `EmptyState`: tres preguntas de ejemplo que se envían al tocarlas.
- [x] `ConversationList`: lista, conversación activa y "Nueva conversación". La ruta es `/c/:id`; al recargar se mantiene.
- [x] E2E con Playwright contra la API con `LLM_PROVIDER=fake`: enviar, ver la respuesta, recargar y seguir viéndola; detener; error y reintento. En escritorio y a 390 px.
- [x] Comparar capturas con el prototipo e incluirlas en el PR. Commits por componente, push y PR 4.

### Tarea 9: Guardrails en la API (PR 5a)

**Archivos:** `domains/agents/guardrails.py`, `prompts/scope.md`, `evals/scope/cases.jsonl`, `evals/attacks/cases.jsonl`, `evals/run_scope.py`.

**Produce:**
- `Scope = Literal["in_scope", "small_talk", "nearby", "mixed", "off_topic"]`
- `ScopeGuard.check(message: str, history: Sequence[ChatTurn]) -> Scope`
- `OFF_TOPIC_REPLY = "Solo puedo ayudarte con motos: comparar, elegir, fichas técnicas y mantenimiento."`
- `NEARBY_REPLY = "Ese tema todavía no lo cubro. Por ahora puedo comparar motos, ayudarte a elegir y resolver dudas de mantenimiento."`

| Resultado | Qué hace `ChatService` |
|---|---|
| `in_scope`, `small_talk` | Responde el modelo |
| `mixed` | Responde el modelo, con la orden de contestar solo la parte de motos |
| `nearby`, `off_topic` | Texto fijo, sin llamar al modelo principal; `run` en `blocked`, mensaje `off_topic` |

- [x] Tests con un guard simulado para cada fila. En `off_topic`, comprobar que el modelo principal **no** se llamó.
- [x] Test de falla: si el control da timeout, responde algo inválido o es rechazado, llega `run.failed` con `SCOPE_CHECK_UNAVAILABLE` y el modelo principal no se llama.
- [x] Test de costo: los tokens del control de tema se suman al `run`, también cuando queda `blocked`.
- [x] Test: el mensaje y el historial viajan como datos delimitados en el turno del usuario, nunca en el `system`.
- [x] Implementar con respuesta estructurada de Haiku 5.5 y los últimos 6 mensajes como historial.
- [x] Escribir las 60 preguntas del set (15 fuera de tema, 15 disfrazadas, 10 mezcladas, 20 válidas raras) y 15 ataques que ya aplican: órdenes directas, juegos de rol, otro idioma, codificados y pedidos del prompt.
- [ ] Con el OK del usuario, correr `uv run python -m evals.run_scope`. Son 75 consultas a Haiku, unos centavos. Meta: ninguna pregunta fuera de tema aceptada y 5 % o menos de válidas rechazadas. Guardar el resultado en `evals/results/`.
- [x] Commits, push y PR 5a.

### Tarea 10: Fuera de tema en el front (PR 5b)

- [x] Test: con `outcome: "off_topic"`, el mensaje muestra el texto fijo y tres preguntas de ejemplo, como la pantalla `#fuera` del prototipo.
- [x] E2E: pedir la receta del huevo frito, ver el rechazo y seguir con una pregunta de motos en la misma conversación.
- [x] Implementar, commit, push y PR 5b.

### Tarea 11: Cierre de la entrega

- [x] **Prueba corta de Vercel**, descartable: un front que reenvía `/v1` a una función de FastAPI que manda un evento por segundo durante 30 segundos. Anotar si los eventos llegan de a uno o todos juntos. Si llegan juntos, decidir la alternativa antes de la entrega 2 y corregir 09-deploy. Resultado: 45 eventos, uno por segundo, sin juntarse.
- [ ] Recorrido completo a mano: conversar, recargar, detener, cortar la red, pedir algo fuera de tema, en escritorio y celular.
- [x] Actualizar los README con capturas reales y pasos para levantar cada repo.
- [ ] Cambiar la captura de la respuesta de ejemplo por una de Claude, después de la primera prueba real.
- [x] PR de `develop` a `master` en los dos repos.
- [ ] Etiquetar `v0.1.0` después de que el usuario lo valide.

## Fuera de esta entrega

Agentes, registry, MCP, router, gráficos, RAG, login, límites por usuario y fallback entre modelos. Si algo de esto parece necesario, se frena y se consulta.
