# Arquitectura
## Vista general
```
┌──────────────────────────────────────────────┐
│ NAVEGADOR   React + TypeScript + Vite        │
└──────────────────────┬───────────────────────┘
                       │ mensaje + chat + agente o auto
┌──────────────────────▼───────────────────────┐
│ BACKEND     FastAPI                          │
│                                              │
│  CONTEXTO ──► ¿ya hay un agente elegido?     │
│                  │ no           │ sí         │
│                  ▼              │            │
│               ROUTER ───────────┤            │
│                                 ▼            │
│          COMPARADOR · ASESOR · TALLER        │
│                                 │            │
│  REGISTRY (agentes y tools) ◄───┘            │
└─────────┬─────────┬──────────┬───────────────┘
          │ tools   │ MCP      │ búsqueda RAG
          ▼         ▼          ▼
    ┌──────────┐ ┌────────┐ ┌──────────────────┐
    │ Catálogo │ │  MCP   │ │ Fragmentos de    │
    │ y API de │ │ Garage │ │ manuales         │
    │ motos    │ │ y más  │ │                  │
    └────┬─────┘ └───┬────┘ └────────┬─────────┘
         └───────────▼───────────────┘
              PostgreSQL + pgvector

Router y agentes ──HTTPS──► API de Claude
```
## Qué hace cada parte
| Parte | Responsabilidad | Herramientas |
|---|---|---|
| Contexto | Junta mensaje, historial, moto en foco, perfil y agente elegido | Ninguna, es código |
| Router | En automático, decide qué agente se hace cargo | Ninguna, solo decide |
| Registry | Carga agentes y tools al iniciar y valida cada uso | Configuración y servidores MCP |
| Comparador | Busca rivales y compara números | Catálogo propio y API externa de motos |
| Asesor | Recomienda según altura, experiencia, uso y presupuesto | MCP Garage |
| Taller | Responde sobre mantenimiento con citas | Búsqueda en manuales |
Cada agente tiene su system prompt y solo ve sus herramientas. El router elige al agente; el agente elige qué tools usar.
## Recorrido de una pregunta
```
1. Llega      mensaje, chat y agente (auto o uno puntual)
2. Contexto   el backend suma historial, moto en foco y perfil
3. Control    revisa que sea un tema de motos; en automático, además
              el router elige el agente
4. Respuesta  segunda consulta: el agente usa sus tools y responde
5. Registro   se guarda la decisión, tokens, costo y tiempos
```
En automático, una sola consulta revisa el tema y elige el agente. Si el agente ya viene elegido, solo se revisa el tema, con un modelo chico. El router decide una sola vez y no vuelve a preguntar. En el paso 4, el agente puede llamar a sus tools hasta 6 veces antes de responder.
## Cómo decide el router
Recibe cuatro cosas: el mensaje, los últimos mensajes del chat, la moto en foco con un resumen del perfil, y los agentes activos con su descripción y sus tools. Así entiende una pregunta como "¿y cada cuánto el aceite?". Devuelve siempre la misma estructura:
```
{
  "decision": "route",
  "assignments": [
    {"agent": "comparator",
     "task": "Buscar rivales de la Himalayan 450"}
  ],
  "confidence": 0.93,
  "reason": "Pide rivales de una moto"
}
```
| Decisión | Cuándo | Qué pasa |
|---|---|---|
| route | Hay un agente adecuado | Responde ese agente |
| route con dos agentes | El segundo necesita lo que encuentra el primero | Van en orden y responde el segundo |
| clarify | Falta un dato o hay dudas | Pregunta el dato u ofrece los agentes para elegir |
| out_of_scope | No es sobre motos | Muestra la respuesta fija |
Reglas del ruteo:
- El código valida la decisión: el agente existe, está activo y son dos como máximo.
- La confianza la declara el modelo y no es una probabilidad real. El límite para repreguntar sale de las evaluaciones.
- Si el router falla, no adivina: pide elegir el agente a mano.
- La tarea reescrita acompaña al mensaje original, nunca lo reemplaza.
- El historial y las descripciones externas son datos, no instrucciones.
## Routers intercambiables
El router está detrás de una interfaz: recibe el contexto y devuelve la decisión. Cuál se usa se define por configuración, sin tocar el resto.
```
routing:
  active: llm            # llm o decision_model
  llm:
    min_confidence: 0.7
  decision_model:
    min_confidence: 0.8
```
| Router | Cuándo | Cómo decide |
|---|---|---|
| llm | Primero | Claude con respuesta estructurada |
| decision_model | Cuando el primero funcione y esté medido | Jev, un modelo hecho para decidir; Laya si no hay acceso |
Cada router tiene su propio límite de confianza, porque el mismo número puede no significar lo mismo en los dos. Los valores del ejemplo se ajustan con las evaluaciones. Los campos task y reason son opcionales: un modelo de decisión puede elegir bien sin escribir un motivo.
## Registry de agentes y tools
Se arma una vez, al iniciar la aplicación. Reúne las tools propias y las de cada servidor MCP configurado.
```
INICIO   leer configuración → conectar a cada MCP
         → pedir su lista de tools → validar → registry listo

USO      router ◄── agentes activos, descripción y tools en resumen
         agente ◄── definición completa, solo de sus tools
```
Sumar un MCP es agregarlo a la configuración, asignar sus tools a un agente y reiniciar:
```
mcp_servers:
  garage:
    url: ${GARAGE_MCP_URL}
    required: true
    tools: [get_profile, list_saved_motorcycles]

agents:
  advisor:
    description: Recomienda motos según altura, uso y presupuesto
    prompt: prompts/advisor.md
    tools: [garage.get_profile, garage.list_saved_motorcycles]
```
Un agente nuevo se suma igual, con su descripción y su prompt. Solo una tool propia, como la consulta al catálogo, necesita código.
- Se habilitan únicamente las tools listadas. Si el servidor publica otras, se ignoran.
- Si falla un MCP obligatorio, la aplicación no inicia. Si es opcional, inicia sin esas tools y lo registra.
- Las credenciales van en variables de entorno, nunca en este archivo.
- Al sumar un agente o un MCP se repiten las evaluaciones del ruteo, porque una descripción parecida a otra puede confundirlo.
## Cómo sabe el agente qué hace cada tool
Cada tool se registra con una ficha. El modelo lee su nombre, su descripción y sus parámetros antes de decidir si la usa.
```
tools:
  catalog.find_rivals:
    description: Busca motos del mismo segmento y año
    use_when: Piden rivales o alternativas a una moto puntual
    avoid_when: Piden mantenimiento o una recomendación personal
    parameters:
      motorcycle_id: Id del catálogo, no el nombre que escribió el usuario
    returns: Hasta 5 motos, cada dato con fuente y fecha
```
- Un MCP ya trae nombre, descripción y parámetros. Si la descripción es pobre, se completa en la configuración.
- Una API propia se describe a mano. Sin descripción, el registry no la acepta.
- El registry une estos textos en la descripción que recibe el modelo.
- El prompt del agente suma reglas generales, como qué tool probar primero.
- La ficha orienta, pero no protege. Los permisos y los parámetros los controla el código.
## Dos tipos de información, dos caminos
- Fichas técnicas: van en tablas y se consultan con SQL. Un número exacto no debería depender de una búsqueda por similitud.
- Manuales y guías: van al RAG, porque son texto y la pregunta rara vez usa las mismas palabras que el manual.
## Cómo funciona el RAG
```
CARGA      documento → limpiar → dividir por sección
           → embeddings → PostgreSQL

CONSULTA   pregunta + modelo y año
           → búsqueda por significado ┐
           → búsqueda por palabras    ┴→ unir y ordenar
           → mejores 8 fragmentos → Taller → validar citas
```
La búsqueda filtra primero por modelo y año, para no responder con el manual de otra moto. Las tablas del manual no se cortan. El tamaño de los fragmentos y la cantidad recuperada son valores iniciales: los definen las evaluaciones.
## Si un modelo falla
| Situación | Qué hace el sistema |
|---|---|
| Timeout, saturación o error del proveedor | Reintenta y luego pasa de Opus a Sonnet y a Haiku |
| El modelo rechaza la consulta | Usa el fallback de la API si está disponible; si no, lo informa |
| Falla un agente | Si había otro agente, responde con ese y aclara qué falta; si no, lo informa |
| Falla la API de motos | Usa el catálogo propio y muestra la fecha del dato |
| Se corta con texto ya mostrado | Avisa al front, que descarta ese texto antes de reintentar |
## Acceso y seguridad
El login, los permisos y los límites de uso están en Acceso y límites. Los guardrails, las defensas contra ataques y el control de datos están en Seguridad y precisión.
