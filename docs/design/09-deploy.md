# Deploy
Propuesta inicial: Vercel. Se confirma al llegar a su PR.
## Dónde va cada parte
| Parte | Dónde |
|---|---|
| Front | Vercel, como archivos estáticos |
| Backend y MCP Garage | Vercel, FastAPI como función |
| Base de datos | PostgreSQL administrado con pgvector, como Neon o Supabase |
| Modelo | API de Claude, por internet |
| Claves | Variables de entorno del backend; nunca llegan al front |
## Ramas y entornos
Hay dos proyectos en Vercel, uno por repo.
| Rama | Qué publica Vercel | Datos y claves |
|---|---|---|
| master | La versión real | De producción |
| develop | Una versión de prueba con dirección fija | Separados, de prueba |
| Ramas de PR | Una versión temporal para revisar | Los mismos de prueba |
El login con Google se prueba en develop, porque necesita una dirección fija.
## Monitoreo
Vercel muestra errores y métricas, pero el plan gratuito guarda poco:
| Qué | Para qué sirve | Plan gratuito |
|---|---|---|
| Registros | Ver los errores del backend | 1 hora |
| Métricas | Ver pedidos y tasa de errores | 12 horas |
| Alertas | Avisar ante errores fuera de lo normal | No incluidas, desde el plan Pro |
Por eso la app guarda lo suyo, sin sumar otra herramienta:
- Cada error queda en la base con su request_id, ruta, código y hora, sin el texto de la conversación.
- La tabla runs ya guarda agente, modelo, tokens, costo y tiempos.
- El administrador ve los últimos errores, el gasto y la demora en una pantalla.
- Si lo que falla es la base, queda el registro de Vercel.
## Qué hay que tener en cuenta
- El plan gratuito permite hasta 300 segundos por pedido, suficiente para una respuesta con varias tools.
- Una función de Python admite hasta 500 MB. El modelo de embeddings local no entra, así que ahí se usaría uno por API.
- El registry se arma con cada instancia nueva. Un MCP lento demora la primera respuesta.
- El front reenvía los pedidos al back para compartir dominio, así funciona la cookie de sesión. Ese reenvío espera 120 segundos como máximo. En una prueba de 45 segundos con un evento por segundo, llegaron uno por uno, sin juntarse.
- Vercel no avisa a la función cuando el usuario detiene la respuesta, salvo que se active `supportsCancellation` en `vercel.json`. Sin eso, la respuesta se genera y se guarda completa. La documentación solo lo menciona para TypeScript, pero se probó y funciona en Python si se llama directo a la API. A través del reenvío del front, el aviso no llega: por eso el front también lo pide con `POST /v1/conversations/{id}/messages/stop`, que queda anotado en la base y lo ve la función que está respondiendo.
- El gasto se limita en dos lugares: por usuario en la app y por mes en la cuenta de Claude.
Límites consultados en la documentación de Vercel en diciembre de 2026.
Antes de publicar falta comparar costos y revisar los términos del plan gratuito.
