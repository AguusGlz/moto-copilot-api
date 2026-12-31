# Decisiones de tecnología
El criterio es elegir lo más simple que cumpla y dejar escrito qué nos haría cambiar. En el repo, cada decisión importante tendrá su ADR.
## Resumen
| Elección | Por qué | Cuándo cambiaría |
|---|---|---|
| Python | Ecosistema fuerte para RAG y evaluaciones; SDK oficiales de Claude y MCP | Si todo el equipo trabajara en TypeScript |
| FastAPI | Asíncrono, tipado, con OpenAPI y respuestas progresivas | Django, si hiciera falta un panel administrativo grande |
| Arquitectura por dominios | Cada tema junto, con archivos chicos; detalle en Backend | Capas estrictas, si la lógica creciera mucho |
| React, TypeScript y Vite | Buen manejo de una interfaz con mucho estado, sin otro servidor | Next.js, si hubiera páginas públicas para Google |
| Recharts | Radar y barras en React con poco código | D3, si hicieran falta gráficos muy particulares |
| PostgreSQL y pgvector | Fichas, historial y vectores en una sola base | Base vectorial dedicada, si las mediciones lo exigen |
| Server-Sent Events | El servidor envía y el usuario solo escucha; es HTTP común | WebSocket, si hubiera voz o colaboración en vivo |
| Docker Compose | Levanta todo igual en cualquier máquina | Se define con el deploy |
| Dos repos, front y back | Cada parte se versiona y se publica por separado | Un solo repo, si coordinar los cambios costara demasiado |
| Login con Google | Nadie crea otra contraseña; estándar conocido (OpenID Connect) | Un proveedor de identidad, si hicieran falta más formas de entrar |
## Decisión a validar: la orquestación
| Opción | A favor | En contra |
|---|---|---|
| Código propio con la API de Claude | Control total y fácil de explicar | Hay que escribir y probar el ciclo |
| LangGraph | Flujo, estado y reintentos ya resueltos | Otra capa para aprender y depurar |
| Managed Agents | Anthropic opera el ciclo y el entorno | Está en beta y ata más al proveedor |
Propuesta: código propio. Son tres agentes con un flujo corto, y el objetivo es demostrar que se entiende cómo funciona. Convendría LangGraph si aparecieran flujos largos con pausas y aprobaciones.
## Decisión: cómo rutear
| Opción | A favor | En contra |
|---|---|---|
| Modelo con respuesta estructurada (primer router) | Entiende contexto y pedidos combinados; explica por qué eligió | Suma una consulta por mensaje |
| Modelo de decisión, como Jev (segundo router) | Hecho para elegir entre opciones con una probabilidad | Requiere acceso; falta medirlo en español |
| Similitud de embeddings | Muy rápido y barato | Falla con preguntas cortas que dependen del chat |
| Reglas y palabras clave | Predecible y gratis | Se rompe con cada forma nueva de preguntar |
El orquestador que repregunta en varias vueltas queda descartado: con tres agentes suma costo y espera, y es más difícil de evaluar. Si el ruteo resultara lento, primero se prueba un modelo más chico.
## Modelos
El router y los agentes empiezan con Claude Opus 5.6 y esfuerzo medio, para tener una referencia de calidad. Después, las evaluaciones comparan Sonnet 5.6 y Haiku 5.5 en cada uno. El router es el primer candidato a un modelo más chico. Se usa el más económico que mantenga la calidad.
| Modelo | Entrada por millón de tokens | Salida por millón de tokens |
|---|---|---|
| Claude Opus 5.6 | USD 4 | USD 20 |
| Claude Sonnet 5.6 | USD 2 | USD 10 |
| Claude Haiku 5.5 | USD 0,10 | USD 0,50 |
Precios de referencia de diciembre de 2026; Haiku cuesta más en pedidos de más de 100.000 tokens. No se experimenta con temperatura, porque la API actual rechaza ese parámetro. En su lugar se compara el nivel de esfuerzo.
## Embeddings
Propuesta inicial: BGE-M3, un modelo multilingüe abierto que corre en la máquina. Evita costo por consulta y no envía los manuales privados a otro proveedor para indexarlos. Los fragmentos recuperados sí se envían a Claude para responder. En Vercel no entra: el modelo pesa más de 2 GB y el límite para Python es 500 MB. Por eso se compara con una alternativa por API, que es la opción probable si se publica ahí.
## API externa de motos
Candidata: API Ninjas. Publica más de 20.000 modelos, y su plan gratuito no permite uso comercial. Antes de integrarla hay que confirmar tres puntos:
- Si incluye las cinco motos elegidas.
- Cuántas consultas permite el plan gratuito.
- Si sus términos permiten guardar los resultados.
## Riesgos
| Riesgo | Cómo se reduce |
|---|---|
| Datos distintos entre fuentes | Guardar ambas, marcar el conflicto y priorizar al fabricante |
| Instrucciones maliciosas dentro de un documento | Tratar el texto como datos y no dar tools de escritura a los agentes |
| Costo mayor al esperado | Límite por conversación y registro de tokens por agente |
| Evaluaciones hechas a medida | Separar casos de desarrollo y de prueba final |
| Demasiado alcance | Terminar y validar un agente antes de sumar otro |
