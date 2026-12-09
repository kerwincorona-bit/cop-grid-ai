# COP GRID AI — versión DEMO

Bot adaptativo experimental para el par **USDT/COP (USDTCOP)**. Esta versión consulta datos públicos de Binance y simula operaciones en una cartera virtual.

## Seguridad

- Modo exclusivamente DEMO.
- No usa claves API privadas.
- No contiene llamadas para enviar órdenes a Binance.
- `operaciones_reales` permanece en `false`.
- Capital virtual inicial predeterminado: 500.000 COP y un valor equivalente a 500.000 COP en USDT.
- La comisión simulada se aplica en el motor de cartera.

**No usar con dinero real.** Las pruebas automatizadas no demuestran rentabilidad ni seguridad financiera.

## Ejecutar localmente

Requiere Python 3.12.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

En Windows, activa el entorno con `.venv\\Scripts\\activate`.

Abre:
- `http://localhost:8000/` — estado y versión.
- `http://localhost:8000/salud` — comprobación de salud.
- `http://localhost:8000/demo` — panel sencillo para probar desde el móvil.
- `http://localhost:8000/docs` — consola interactiva para probar la API.
- `GET /analisis` — análisis del mercado.
- `POST /simular` — simulación adaptativa; en mercado lateral puede ejecutar GRID DEMO.
- `POST /simular/grid` — simulación GRID directa.

### Ejemplo de solicitud DEMO

```json
{
  "cop": "500000",
  "usdt_valor_cop": "500000",
  "sesion_id": "demo-principal"
}
```

La primera solicitud crea la cartera de esa sesión. Las siguientes reutilizan el saldo, el historial y los bloqueos GRID guardados. El panel genera un identificador aleatorio por navegador; puedes crear otra sesión desde el botón del panel.

## Persistencia

SQLite guarda cada sesión en `data/cop_grid_demo.db`. La lectura, simulación y escritura de una sesión se ejecutan dentro de una transacción `BEGIN IMMEDIATE`, para evitar actualizaciones perdidas entre solicitudes concurrentes. Si falla la simulación, se revierte la transacción.

En un servidor gratuito con disco efímero, la base de datos puede perderse cuando el proveedor reinicia o reemplaza la instancia. Para conservar sesiones en la nube se necesita un disco/volumen persistente o una base de datos administrada. No introduzcas datos privados en la API DEMO.

## Pruebas

```bash
python -m pytest -v
```

GitHub Actions ejecuta la misma suite en cada cambio.

## Despliegue de prueba

El archivo `render.yaml` define un servicio Docker gratuito con despliegue automático desactivado. En Render, selecciona este repositorio y la rama `audit/fixes-demo-safety`, revisa el plan gratuito y despliega manualmente. Después prueba `/salud` y `/docs`.

El plan gratuito no ofrece persistencia durable para SQLite. No cambies a un plan pago ni agregues un volumen sin revisar antes el costo.

## Estado del proyecto

Esta rama es una versión de pruebas. No se debe fusionar a `main` ni usar con dinero real hasta completar la revisión independiente, las pruebas del entorno desplegado y la validación operativa.
