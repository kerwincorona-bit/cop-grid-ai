# Trabajador automático DEMO en segundo plano

Este proceso ejecuta la estrategia DEMO en el servidor cada cinco segundos, sin depender de que el navegador o el panel estén abiertos.

## Seguridad

- Solo llama al endpoint autenticado `/background/tick`.
- El servidor valida un token compartido y un identificador UUID v4 de sesión.
- Los endpoints `/background/status` (saldo e historial) y `/background/pending` exigen el mismo token; sin él solo se informa si el trabajador está configurado, sin revelar datos de cartera.
- Cada respuesta debe confirmar `modo=DEMO` y `operaciones_reales=false`; de lo contrario el proceso se detiene.
- No utiliza claves privadas de Binance ni endpoints de órdenes.
- El trabajador no se debe desplegar hasta haber realizado y verificado un respaldo de PostgreSQL.

## Configuración requerida en el servicio web

Configurar en Render, en el servicio `cop-grid-ai-demo`:

- `DEMO_SESSION_ID`: UUID v4 con prefijo `demo-`, por ejemplo generar uno aleatorio en un gestor seguro. No reutilizar el ID de una sesión personal existente.
- `DEMO_WORKER_TOKEN`: secreto aleatorio de al menos 32 caracteres. Debe coincidir exactamente con el valor del trabajador.
- `DEMO_INITIAL_COP`: `500000`
- `DEMO_INITIAL_USDT_VALUE_COP`: `500000`

No pegar el token en el código ni en GitHub. No compartir el ID de sesión fuera del servicio.

## Crear el servicio Background Worker en Render

El plan gratuito de Render no incluye Background Workers. La opción más pequeña publicada es de pago. No crear el servicio ni aceptar cargos sin autorización explícita.

Cuando se autorice el costo y se haya respaldado la base de datos:

1. Crear un servicio nuevo de tipo **Background Worker**, conectado al mismo repositorio y a la rama estable `feature/postgres-demo-persistence` (o a la rama aprobada que incluya este cambio).
2. Usar runtime Docker y el mismo Dockerfile.
3. Establecer el comando Docker: `python -m app.background_worker`.
4. Configurar `DEMO_API_URL=https://cop-grid-ai-demo.onrender.com`.
5. Configurar `DEMO_WORKER_TOKEN` con el mismo secreto del servicio web.
6. Configurar `DEMO_WORKER_INTERVAL_SECONDS=5`.
7. No activar despliegue automático hasta revisar el primer despliegue.

El servicio web debe conservar `DATABASE_URL` y las variables DEMO indicadas arriba. No activar `REAL_ORDERS_ENABLED` ni añadir claves API.

## Supervisión

- El panel consulta `/background/status` y muestra el último ciclo confirmado. Si el trabajador está configurado, pega el valor de `DEMO_WORKER_TOKEN` en el campo de contraseña del panel para autorizar la lectura.
- `/background/pending` devuelve los niveles pendientes de la sesión automática únicamente con el token válido.
- El panel no guarda el token en `localStorage`; se conserva solo en el campo mientras la página está abierta.
- Los logs del Background Worker deben mostrar ciclos DEMO completados cada cinco segundos.
- Si el trabajador deja de enviar ciclos durante 15 segundos, el panel deja de mostrarlo como activo.

## Limitaciones

Un trabajador separado permite operar con la pestaña cerrada, pero no garantiza disponibilidad 24/7: Render puede reiniciar servicios y el plan gratuito del servicio web tiene límites de horas y suspensión. Antes de cualquier uso prolongado se requiere respaldo, despliegue supervisado y prueba de recuperación.
