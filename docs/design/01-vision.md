# Moto Copilot: design doc
Estado: borrador para validar. Fecha: 22/12/2026. El nombre es provisorio.
## La idea
Un chat especializado en motos que ayuda a elegir cuál comprar y a mantenerla. El usuario elige un agente especialista o lo deja en automático, y un router decide cuál responde según la pregunta y el contexto. La respuesta muestra quién participó, qué herramientas usó y de qué fuente salió cada dato.
El proyecto también es una muestra de AI Engineering: RAG, agentes, tools, MCP, fallback de modelos y evaluaciones con números.
## Casos de uso
| Caso | Ejemplo | Participan |
|---|---|---|
| Buscar rivales | Quiero una Himalayan 450, ¿contra qué compite? | Comparador |
| Elegir una moto | Mido 1,70 y hago ruta y ripio, ¿cuál me conviene? | Comparador y Asesor |
| Hacer mantenimiento | ¿Cada cuánto cambio el aceite? | Taller |
| Consulta combinada | ¿Cuál es más fácil de mantener de estas dos? | Comparador y Taller |
| Falta un dato | ¿Qué torque lleva el eje? (sin decir qué moto) | El chat pregunta modelo y año |
## Alcance de la primera versión
- Chat en español con respuesta progresiva, historial y fuentes.
- Tres agentes: Comparador, Asesor y Taller, elegidos a mano o en automático.
- MCP y agentes que se suman por configuración, sin tocar el código.
- Cinco motos: Himalayan 450, KTM 390 Adventure, CFMOTO 450MT, BMW G 310 GS y Triumph Scrambler 400 X.
- Fichas técnicas reales, cada dato con fuente y fecha.
- Comparación de 2 a 4 motos dentro del chat, con radar, barras y tabla.
- Manuales de motos ficticias, identificados como tales, para probar el RAG y poder publicarlos.
- Un solo usuario local.
## Fuera de alcance por ahora
- Autenticación. Es la segunda etapa: login con Google, aprobación de usuarios, API key en una tool y OAuth en el servidor MCP.
- Catálogo completo de todas las marcas. Se amplía cuando el proceso funcione con cinco motos.
- Precios en tiempo real, compra o financiación. Solo se usa un precio de referencia con su fecha.
- Diagnóstico mecánico a partir de fotos o sonidos.
## Reglas que no se negocian
- Un torque, una medida o un intervalo solo se muestra si figura en una fuente recuperada. Si no está, el chat dice que no lo encontró.
- Un dato ficticio nunca se atribuye a una moto real.
- Los manuales con copyright quedan en una base privada y fuera de GitHub.
- El modelo nunca recibe credenciales.
- El chat solo responde sobre motos. Ante cualquier otro tema muestra una respuesta fija.
## Cómo sabemos que funciona
Metas iniciales. Se ajustan después de la primera medición.
| Qué medimos | Meta |
|---|---|
| Elige bien a los agentes | 90 % o más |
| Encuentra el fragmento correcto entre los recuperados | 85 % o más |
| Valores técnicos sin respaldo en una fuente | 0 en el set de evaluación |
| Admite que no sabe cuando falta el dato | 95 % o más |
| Respuestas fuera de tema | 0 en el set de evaluación |
| Preguntas de motos rechazadas por error | 5 % o menos |
| Primera señal visible en el chat | Menos de 2 segundos |
## Orden de trabajo
1. Validar este documento y armar el plan.
2. Base del proyecto y chat funcionando, con backend y front.
3. Registry de tools y MCP, con el Comparador y el Asesor.
4. Router, su detalle en pantalla y sus evaluaciones.
5. RAG y agente Taller, con citas verificadas.
6. Evaluaciones completas, fallback y un segundo router con un modelo de decisión.
7. Segunda etapa: autenticación. Después, deploy.
Cada paso se prueba y se valida antes de empezar el siguiente. El detalle de cada PR está en Entregas.
