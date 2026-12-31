# Backend
## Arquitectura del proyecto
Orientada a dominios: el código se agrupa por tema del producto y no por tipo de archivo. Cada dominio tiene sus rutas, su lógica y su acceso a datos.
```
main ──► domains
         ├── chat ──► agents ──► tools ──► motorcycles
         │                         ├─────► manuals
         │                         └─────► servidores MCP
         └── cada dominio usa ──► shared (Claude, base, HTTP)
```
Las reglas: un dominio usa a otro solo a través de su service, nunca de su repository, y shared no importa nada de los dominios.
## Por qué por dominios
| Opción | A favor | En contra |
|---|---|---|
| Por dominios (elegida) | Todo lo de un tema está junto, con archivos chicos y responsabilidades claras | Repite la misma estructura en cada dominio |
| Hexagonal por capas | Separación estricta entre lógica e infraestructura | Un cambio chico obliga a recorrer varias capas |
Aceptamos repetir archivos a cambio de encontrar y cambiar cada tema en un solo lugar. De la hexagonal conservamos una idea: Claude, los embeddings y la API de motos se usan detrás de una interfaz, para probar sin llamadas reales.
## Carpetas
```
moto-copilot-api/
├── src/moto_copilot/
│   ├── main.py              arranque y dependencias
│   ├── config.py            variables de entorno
│   ├── domains/
│   │   ├── chat/            conversaciones, mensajes y eventos
│   │   │   ├── routes.py        endpoints
│   │   │   ├── schemas.py       requests y responses
│   │   │   ├── service.py       lógica
│   │   │   ├── context.py       arma el contexto
│   │   │   ├── repository.py    SQL
│   │   │   ├── models.py
│   │   │   └── errors.py
│   │   ├── agents/          ruteo y ejecución
│   │   │   ├── routers/         llm y decision_model
│   │   │   ├── guardrails.py    tema permitido y fuentes
│   │   │   ├── runner.py        ciclo común de cada agente
│   │   │   └── registry.py      agentes activos
│   │   ├── tools/           registry, carga de MCP y ejecución
│   │   ├── motorcycles/     catálogo y comparación
│   │   ├── manuals/         búsqueda, fuentes y citas
│   │   ├── profile/         perfil y motos guardadas
│   │   └── auth/            login, sesión, roles y aprobaciones
│   └── shared/
│       ├── llm/             Claude y fallback
│       ├── embeddings/
│       ├── db/              conexión y migraciones
│       ├── moto_api/
│       ├── mcp/             cliente MCP
│       └── http/            errores y request_id
├── config/                  agentes, servidores MCP y ruteo
├── prompts/                 router y un archivo por agente
├── mcp_servers/garage/      servidor MCP propio
├── ingestion/               carga de fichas y manuales
├── evals/                   casos, métricas y resultados
└── tests/                   misma división por dominio
```
Los dominios motorcycles, manuals y profile repiten los archivos de chat que necesiten.
## Patrones
| Patrón | Dónde | Para qué |
|---|---|---|
| Interfaz y adaptador | Claude, embeddings, API de motos | Cambiar una pieza sin tocar la lógica |
| Repository | Motos, conversaciones, perfil | Aislar SQL |
| Strategy | División de textos y búsqueda | Comparar variantes en las evaluaciones |
| Registry | Agentes | Sumar un MCP o un agente sin tocar el código |
| Inyección de dependencias | FastAPI | Usar dobles en los tests |
## Datos principales
| Tabla | Guarda |
|---|---|
| motorcycles | Marca, modelo, año, segmento y si es ficticia |
| specs | Dato, valor, unidad, fuente, fecha y si hay conflicto |
| reference_prices | País, moneda, valor, fecha y fuente |
| documents y chunks | Manual, visibilidad, página, texto y embedding |
| conversations y messages | Historial del chat |
| runs | Decisión del router, agentes, tools, modelo, tokens, costo y tiempos |
| app_errors | request_id, ruta, código y fecha |
| profiles y saved_motorcycles | Perfil del usuario y motos guardadas |
| users y sessions | Usuario de Google, rol, estado, vencimiento, saldo y sesiones, desde la segunda etapa |
## Endpoints
| Método y ruta | Uso | Éxito |
|---|---|---|
| POST /v1/conversations | Crear conversación | 201 |
| GET /v1/conversations | Listar conversaciones | 200 |
| GET /v1/conversations/{id}/messages | Leer historial | 200 |
| POST /v1/conversations/{id}/messages | Enviar mensaje | 200, eventos |
| POST /v1/conversations/{id}/messages/stop | Detener la respuesta | 204 |
| GET /v1/agents | Agentes activos para el selector | 200 |
| GET /v1/motorcycles | Buscar motos | 200 |
| GET /v1/motorcycles/compare | Comparar de 2 a 4 | 200 |
| GET y PUT /v1/profile | Leer o guardar perfil | 200 |
| GET /v1/sources/{id} | Ver un fragmento citado | 200 |
| GET /health | Estado del servicio | 200 |
| GET /v1/auth/google | Iniciar el login | 302 |
| GET /v1/auth/google/callback | Volver desde Google | 302 |
| POST /v1/auth/logout | Cerrar sesión | 204 |
| GET /v1/me | Usuario actual | 200 |
| GET /v1/admin/users | Listar cuentas | 200 |
| PATCH /v1/admin/users/{id} | Aprobar, renovar o bloquear | 200 |
## Enviar un mensaje
Request:
```
POST /v1/conversations/c_123/messages
Accept: text/event-stream

{
  "client_message_id": "7f0c...",
  "agent": "auto",
  "content": "Quiero una Himalayan 450. ¿Contra qué compite?"
}
```
El identificador del cliente evita procesar dos veces el mismo mensaje si se reintenta. El texto admite de 1 a 4000 caracteres. El campo agent acepta auto o el id de un agente. El historial, el usuario y el perfil los busca el backend: no se confía en lo que mande el navegador.
Response:
```
event: run.started
data: {"run_id":"r_9"}

event: route.decided
data: {"mode":"auto","router":"llm","agents":["comparator"],
       "confidence":0.93,"reason":"Pide rivales de una moto"}

event: agent.started
data: {"agent":"comparator"}

event: tool.called
data: {"agent":"comparator","tool":"find_rivals"}

event: message.delta
data: {"text":"Compite principalmente con..."}

event: component.ready
data: {"type":"motorcycle_comparison","ids":[1,2,3]}

event: message.completed
data: {"message_id":"m_2","agents":["comparator"],
       "sources":[{"id":"s_4","title":"Ficha técnica"}]}
```
Otros eventos son agent.finished, message.reset, cuando hay que descartar texto parcial, y run.failed.
## Comparar motos
```
GET /v1/motorcycles/compare?ids=1,2

{
  "motorcycles": [
    {"id": 1, "name": "Himalayan 450"},
    {"id": 2, "name": "390 Adventure"}
  ],
  "scores": [
    {"category": "range", "values": [77, null]}
  ],
  "rows": [{
    "field": "kerb_weight", "unit": "kg",
    "values": [
      {"motorcycle_id": 1, "value": 196, "source_id": "s_4",
       "conflict": false},
      {"motorcycle_id": 2, "value": null, "source_id": null,
       "conflict": false}
    ]
  }]
}
```
El modelo solo elige qué motos comparar; los puntajes los calcula el código. Un dato que falta se devuelve vacío; nunca se completa con una estimación. Los valores del ejemplo son ilustrativos.
## Guardar el perfil
```
PUT /v1/profile

{
  "height_cm": 170,
  "experience": "intermediate",
  "uses": ["touring", "gravel"],
  "budget": {"amount": 9000, "currency": "USD"}
}
```
Devuelve el perfil guardado. El MCP Garage solo lee en la primera versión: los cambios los hace el usuario desde la pantalla, no el modelo.
## Errores
Todos usan el mismo formato, basado en el estándar Problem Details (RFC 9457):
```
{
  "type": "/errors/conversation-not-found",
  "title": "Conversación no encontrada",
  "status": 404,
  "code": "CONVERSATION_NOT_FOUND",
  "request_id": "req_81"
}
```
| Error interno | HTTP | Código | Qué ve el usuario |
|---|---|---|---|
| Datos inválidos | 422 | VALIDATION_ERROR | El campo a corregir |
| Sin sesión | 401 | UNAUTHENTICATED | Pantalla de login |
| Cuenta pendiente | 403 | ACCESS_PENDING | Pantalla de espera |
| Acceso vencido o sin saldo | 403 | ACCESS_EXPIRED | Que puede pedir una renovación |
| Límite diario alcanzado | 429 | DAILY_LIMIT | Cuándo vuelve a tener consultas |
| Cuenta bloqueada o sin permiso | 403 | FORBIDDEN | Que no tiene permiso |
| Agente inexistente o inactivo | 422 | AGENT_NOT_AVAILABLE | Ofrece los agentes activos |
| Conversación inexistente | 404 | CONVERSATION_NOT_FOUND | Ofrece crear una nueva |
| Moto inexistente | 404 | MOTORCYCLE_NOT_FOUND | Sugiere buscar otra |
| Ya hay una respuesta en curso | 409 | RUN_IN_PROGRESS | Pide esperar |
| Reintento de un mensaje cuando la conversación ya siguió | 409 | MESSAGE_SUPERSEDED | Ofrece enviarlo de nuevo |
| Demasiados mensajes | 429 | RATE_LIMITED | Cuándo reintentar |
| Todos los modelos fallaron | 503 | LLM_UNAVAILABLE | Botón para reintentar |
| Base no disponible | 503 | STORAGE_UNAVAILABLE | Error temporal |
| Error inesperado | 500 | INTERNAL_ERROR | Mensaje general y request_id |
Si el error ocurre cuando los eventos ya empezaron, el estado HTTP no puede cambiar. En ese caso llega como run.failed, con el mismo código.
