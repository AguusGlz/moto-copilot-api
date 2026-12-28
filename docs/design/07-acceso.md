# Acceso y límites
Se construye en la segunda etapa, en la entrega 6. Hasta entonces hay un solo usuario local.
## Login con Google
```
1. El usuario toca "Entrar con Google"
2. El backend lo envía a Google
3. Google lo devuelve al backend con un código de un solo uso
4. El backend valida la identidad y crea la sesión
5. El navegador recibe solo una cookie de sesión
```
- Quién sos (autenticación): lo confirma Google. Solo pedimos identidad, nombre y email.
- Qué podés ver (autorización): lo decide el backend en cada pedido. Cada conversación, perfil y moto guardada tiene un dueño.
- La cookie no se puede leer desde JavaScript. Los tokens de Google no llegan al front ni al modelo.
- Una cuenta nueva queda pendiente hasta que el administrador la aprueba, porque cada consulta tiene un costo.
- No hace falta un BFF: FastAPI maneja el login y la sesión.
Este login identifica a la persona en la app. El OAuth del MCP es otro permiso: autoriza a la app a leer su garage.
## Administrador y usuarios
| Estado o rol | Qué puede hacer |
|---|---|
| Pendiente | Ver la pantalla de espera |
| Aprobado | Usar la app y ver solo sus datos |
| Vencido | Leer su historial y pedir una renovación |
| Bloqueado | Nada: no entra y se cierran sus sesiones |
| Administrador | Usar la app; aprobar, renovar y bloquear cuentas |
- El administrador se define con su email en una variable de entorno. Nunca es el primero que entra.
- El backend revisa rol y estado en cada pedido. Ocultar un botón no alcanza.
- El administrador ve nombre, email, estado y consumo, no las conversaciones ajenas.
## Límites de uso
Al aprobar una cuenta se le da un pase. Se corta solo con lo que ocurra primero.
| Límite | Valor inicial | Al llegar |
|---|---|---|
| Vencimiento | 7 días | La cuenta pasa a Vencido |
| Saldo por usuario | USD 2 en total | La cuenta pasa a Vencido |
| Consultas por día | 20 | Vuelve a tener al día siguiente |
| Tope mensual de toda la app | USD 20 | Nadie consulta, salvo el administrador |
- Se mide el costo real en tokens, no la cantidad de mensajes: una consulta larga gasta más.
- Antes de llamar al modelo se reserva el costo máximo posible; al terminar se descuenta el real. Así, dos pedidos juntos no superan el saldo.
- Vencer no borra nada. El administrador puede renovar con un clic, y eliminar los datos es una acción aparte.
- Como última barrera, la cuenta de Claude tiene su propio límite de gasto mensual.
## Credenciales de las tools
| | Tool sobre API | MCP remoto |
|---|---|---|
| Representa a | La aplicación | El usuario |
| Credencial | API key guardada en el backend | Token OAuth 2.1 |
| Quién la valida | La API externa | El servidor MCP |
| Ejemplo | Buscar especificaciones | Leer mi garage |
Desde la primera versión, el usuario viaja en el contexto del backend y nunca como argumento escrito por el modelo. Así, sumar autenticación no obliga a cambiar los agentes.
