# Entregas
El proyecto se construye en PR chicos. Primero funciona un chat simple de punta a punta; después se suma una capacidad por vez. Así, el historial de GitHub muestra cómo creció y por qué.
## Cómo trabajamos
Son dos repos, y cada uno tiene dos ramas fijas: master y develop.
| Repo | Qué contiene |
|---|---|
| moto-copilot-api | Backend, MCP Garage, evaluaciones y este design doc |
| moto-copilot-web | Front y tests de punta a punta |
Así avanza un cambio:
```
rama del PR  ──►  develop  ──►  master  ──►  Vercel
 un paso          validado      estable      publicado
```
- Cada rama sale de develop y vuelve con un PR, cuando pasan los tests y está validado.
- Cuando una entrega está completa y estable, develop pasa a master con un PR y una etiqueta de versión, como v0.1.
- Nadie sube cambios directo a develop ni a master.
- Un arreglo urgente sale de master y después también se lleva a develop.
- El back publica su contrato OpenAPI, y el front genera sus tipos con él. Un cambio en el back no puede romper el front que está publicado.
Cuando un paso toca los dos repos son dos PR, primero el back y después el front. En total, 22 pasos y 31 PR:
| Repo | Pasos |
|---|---|
| Solo back | 1, 3, 6, 10, 12 a 16, 20 y 21 |
| Solo front | 4 y 11 |
| Los dos | 2, 5, 7, 8, 9, 17, 18, 19 y 22 |
## Entrega 1: el chat funciona
| PR | Qué incluye | Cómo lo probás |
|---|---|---|
| 1. Documentación | Design doc, prototipos y README | Se lee completo en GitHub |
| 2. Base del proyecto | FastAPI, React, PostgreSQL, Docker Compose y tests automáticos en cada PR | Cada repo levanta con un comando |
| 3. Chat en el backend | Conversaciones, historial, Claude y respuesta progresiva | Conversás desde la API |
| 4. Chat en el front | Pantalla de chat, estados y errores | Conversás en la pantalla y, al recargar, el historial sigue ahí |
| 5. Guardrails | Control de tema, respuesta fija y primeros ataques | Pedís la receta del huevo frito y no la responde |
## Entrega 2: agentes y registry
| PR | Qué incluye | Cómo lo probás |
|---|---|---|
| 6. Registry | Fichas de tools, configuración y ciclo común de los agentes | Sumás una tool ya programada a un agente desde la configuración |
| 7. Comparador | Catálogo de cinco motos, tabla y fuentes | Preguntás contra qué compite la Himalayan |
| 8. Gráficos comparativos | Radar, barras y puntajes | Comparás tres motos y ves en qué gana cada una |
| 9. Asesor y MCP | Perfil, MCP Garage y selector manual de agente | Cambiás tu altura y cambia la recomendación |
## Entrega 3: ruteo
| PR | Qué incluye | Cómo lo probás |
|---|---|---|
| 10. Router con Claude | Modo automático, contexto y primeras evaluaciones | Preguntás sin elegir agente y responde el correcto |
| 11. Detalle del ruteo | Pop-up con confianza y motivo, y botones ante dudas | Ves por qué respondió cada agente |
## Entrega 4: RAG y Taller
| PR | Qué incluye | Cómo lo probás |
|---|---|---|
| 12. Búsqueda en manuales | Carga, fragmentos, embeddings y búsqueda híbrida | Una pregunta encuentra el fragmento correcto |
| 13. Taller | Respuestas con citas verificadas | Responde el cambio de aceite y admite cuando no está el dato |
El Taller se suma por configuración. Es la prueba de que el registry y el router aceptan un agente nuevo sin cambios.
## Entrega 5: calidad y segundo router
| PR | Qué incluye | Cómo lo probás |
|---|---|---|
| 14. Evaluaciones | Los dos sets completos y los experimentos | Un comando genera el informe con números |
| 15. Fallback y límites | Cambio de modelo ante fallas y tope de costo | Simulás una falla de Opus y responde Sonnet |
| 16. Modelo de decisión | Jev o Laya como segundo router | Lo activás por configuración y comparás resultados |
## Entrega 6: acceso y deploy
| PR | Qué incluye | Cómo lo probás |
|---|---|---|
| 17. Login con Google | Sesión, cuentas pendientes y datos con dueño | Entrás con tu cuenta; una cuenta nueva queda en espera |
| 18. Administrador | Pantalla de usuarios para aprobar y bloquear | Aprobás una cuenta y recién ahí puede chatear |
| 19. Límites de uso | Vencimiento, saldo, consultas por día y tope mensual | Agotás el saldo de una cuenta de prueba y se corta sola |
| 20. API key en una tool | Credencial guardada en el backend | La tool funciona y la clave nunca llega al modelo |
| 21. OAuth en el MCP | Cada usuario accede a su garage | Un usuario no puede ver los datos de otro |
| 22. Deploy | Vercel, entornos, claves y pantalla de errores | Entrás desde otra computadora y chateás |
## Reglas de cada PR
- Un solo tema, con sus tests y la documentación que cambie.
- Las ramas develop y master siempre funcionan.
- Commits chicos, con mensajes que explican el cambio. Se conservan al integrar.
- La descripción dice qué cambia, por qué y cómo probarlo. Si toca la pantalla, incluye una captura.
- Si toca prompts, tools o MCP, repite los ataques de Seguridad y precisión.
- Si crece demasiado para revisarlo con calma, se divide.
- El siguiente empieza cuando el anterior está probado y validado.
