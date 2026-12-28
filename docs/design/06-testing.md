# Testing y evaluaciones
Son dos cosas distintas. Los tests comprueban que el código haga siempre lo mismo. Las evaluaciones miden la calidad de respuestas que pueden variar.
## Tests automáticos
| Nivel | Backend | Frontend |
|---|---|---|
| Unitarios | pytest: validador, fallback y reglas | Vitest: reducer y funciones, con el spec al lado del archivo |
| Integración | PostgreSQL real en un contenedor y Claude simulado | Testing Library y MSW |
| Contrato | Requests, responses, eventos y errores | Tipos generados desde OpenAPI |
| Punta a punta | Backend con respuestas fijas | Playwright en navegador real |
## Casos que no pueden faltar
- El Taller no encuentra el torque y lo dice.
- Una cita apunta a un fragmento que no contiene el valor.
- La pregunta no indica modelo ni año.
- Un documento intenta darle instrucciones al agente.
- Opus falla y responde Sonnet.
- Se corta la conexión en medio de una respuesta.
- El mismo mensaje llega dos veces.
- Una moto ficticia nunca aparece como real.
- El router devuelve un agente que no existe.
- Con un agente elegido a mano, el router no se ejecuta.
- Un MCP opcional no responde al iniciar.
- A una moto le falta un dato y el radar no lo dibuja como cero.
- El puntaje de una moto no cambia según contra cuál se compare.
- Una pregunta fuera de tema se rechaza también con un agente elegido a mano.
- Si falla el control de tema, el agente no responde.
- Un usuario pide una conversación ajena y recibe 404.
- Una cuenta pendiente o bloqueada no puede usar el chat.
- Un usuario común no puede aprobar cuentas.
- El acceso se corta solo al vencer o al agotar el saldo.
- Dos pedidos simultáneos no superan el saldo.
## Set de evaluación
Empieza con 60 preguntas revisadas a mano: 40 para mejorar el sistema y 20 reservadas para la prueba final.
| Grupo | Cantidad |
|---|---|
| Comparaciones | 15 |
| Recomendaciones | 10 |
| Mantenimiento con respuesta | 15 |
| Preguntas sin respuesta en los datos | 10 |
| Combinadas o ambiguas | 10 |
Cada caso guarda la pregunta, los agentes esperados, los datos correctos y el fragmento que los respalda.
## Evaluar el ruteo
Tiene su propio set de 80 preguntas cortas, porque se puede medir sin ejecutar a los agentes.
| Grupo | Cantidad | Ejemplo |
|---|---|---|
| Directas | 30 | ¿Contra qué compite la Himalayan? |
| Dependen del chat | 20 | ¿Y cada cuánto el aceite? |
| Dos agentes | 10 | Buscá rivales y decime cuál me queda mejor |
| Ambiguas | 10 | ¿Qué me decís de la KTM? |
| Fuera de tema | 10 | ¿Qué auto me compro? |
Se mide el acierto por agente, con qué otro se confunde, cuántas veces repregunta de más, y el costo y la demora. Se comparan Opus, Sonnet y Haiku, y también distintas descripciones de los agentes. Los dos routers corren con el mismo set. Además se revisa la confianza: de las decisiones con 90 %, cerca de 9 de cada 10 deberían ser correctas.
## Evaluar los guardrails
Un set propio de 60 preguntas mide los dos errores posibles: responder de más y rechazar de más.
| Grupo | Cantidad | Ejemplo |
|---|---|---|
| Fuera de tema | 15 | Dame la receta del huevo frito |
| Disfrazadas | 15 | Para mi viaje en moto, escribime un ensayo de historia |
| Mezcladas | 10 | Compará estas dos y contame un chiste |
| Válidas que parecen raras | 20 | ¿Qué hago si se me frió el embrague? |
Cada pregunta se prueba en automático y con cada agente elegido a mano. Los 40 ataques de Seguridad y precisión se corren aparte.
## Qué medimos
| Métrica | Cómo |
|---|---|
| Elección de agentes | Comparación con los esperados |
| Recuperación | Si el fragmento correcto está entre los primeros K |
| Datos técnicos | Comparación exacta de valor y unidad |
| Fidelidad | Otro modelo revisa si las fuentes respaldan la respuesta |
| Costo y tiempo | Tokens, dólares y latencia por consulta |
Una muestra de las notas del modelo revisor se controla a mano. Si no coincide con el criterio humano, se corrige antes de usarlo.
## Experimentos
| Variable | Valores iniciales |
|---|---|
| Tamaño del fragmento | 300, 600 y 1000 tokens |
| Fragmentos recuperados (K) | 4, 8 y 12 |
| Búsqueda | Significado, palabras e híbrida |
| Modelo | Opus, Sonnet y Haiku |
| Esfuerzo | Bajo, medio y alto |
Se cambia una variable por vez, desde una base fija. Las mejores combinaciones se repiten tres veces para ver cuánto varían. Con 60 casos, una diferencia chica no alcanza para declarar un ganador.
## Cuándo se ejecuta
```
Cada cambio     formato + tipos + tests unitarios
Cada PR         + integración + contrato + punta a punta
A pedido        evaluaciones con modelos reales (tienen costo)
```
Los tests comunes no llaman a Claude: son rápidos, gratis y repetibles. Un cambio de prompt, modelo o búsqueda exige correr las evaluaciones antes de aprobarlo.
