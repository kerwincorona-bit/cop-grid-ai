import hmac
import os
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.config import INITIAL_COP, INITIAL_USDT_VALUE_COP
from app.market_analysis import analizar_mercado
from app.market_data import obtener_velas
from app.decision_engine import generar_decision
from app.demo_storage import (
    PortafolioNoEncontrado,
    cargar_portafolio,
    guardar_portafolio,
)
from app.grid_range import obtener_rango_grid_binance
from app.paper_trading import crear_portafolio, valorar_portafolio
from app.adaptive_trading import ejecutar_decision_demo
from app.grid_strategy import ejecutar_grid_automatico_demo


app = FastAPI(
    title="COP GRID AI",
    description="Bot adaptativo USDTCOP en simulación",
    version="0.5.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class SimulacionRequest(BaseModel):
    cop: Decimal = Decimal(str(INITIAL_COP))
    usdt_valor_cop: Decimal = Decimal(str(INITIAL_USDT_VALUE_COP))
    sesion_id: str | None = None


def obtener_precio_cerrado():
    """Obtiene el último precio de una vela ya cerrada."""

    velas = obtener_velas(
        simbolo="USDTCOP",
        intervalo="1h",
        limite=100,
    )

    if not isinstance(velas, list) or not velas:
        raise RuntimeError("No hay velas disponibles")

    ahora_ms = int(
        datetime.now(timezone.utc).timestamp() * 1000
    )

    velas_cerradas = [
        vela for vela in velas
        if vela["close_time"] < ahora_ms
    ]

    if not velas_cerradas:
        raise RuntimeError("No hay velas cerradas disponibles")

    precio = Decimal(str(velas_cerradas[-1]["close"]))

    if not precio.is_finite() or precio <= 0:
        raise RuntimeError("Precio de mercado inválido")

    return precio


def _obtener_o_crear_sesion_demo(
    sesion_id,
    precio,
    cop_inicial=INITIAL_COP,
    usdt_valor_cop_inicial=INITIAL_USDT_VALUE_COP,
):
    """Carga una sesión DEMO o crea una nueva sin sobrescribir datos inválidos."""
    try:
        return cargar_portafolio(sesion_id)
    except PortafolioNoEncontrado:
        usdt_valor_cop = Decimal(str(usdt_valor_cop_inicial))
        usdt_inicial = usdt_valor_cop / precio
        portafolio = crear_portafolio(
            cop=Decimal(str(cop_inicial)),
            usdt=usdt_inicial,
            costo_base_usdt_cop=usdt_valor_cop,
        )
        guardar_portafolio(portafolio, sesion_id)
        return portafolio


@app.get("/")
def inicio():
    return {
        "proyecto": "COP GRID AI",
        "estado": "Activo",
        "modo": "DEMO",
        "operaciones_reales": False,
        "mensaje": "Sistema adaptativo en simulación DEMO",
    }


@app.get("/salud")
def salud():
    return {
        "estado": "correcto",
        "modo": "DEMO",
        "operaciones_reales": False,
    }


@app.get("/analisis")
def analisis():
    try:
        resultado = analizar_mercado(
            simbolo="USDTCOP",
            intervalo="1h",
            limite=100,
        )

        decision = generar_decision(
            resultado["analisis"]
        )

        return {
            "proyecto": "COP GRID AI",
            "modo": "DEMO",
            "operaciones_reales": False,
            "resultado": resultado,
            "decision": decision,
        }

    except (ValueError, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error


@app.post("/simular")
def simular(solicitud: SimulacionRequest):
    """Ejecuta una simulación adaptativa DEMO, sin órdenes reales."""

    try:
        if (
            not solicitud.cop.is_finite()
            or not solicitud.usdt_valor_cop.is_finite()
            or solicitud.cop < 0
            or solicitud.usdt_valor_cop < 0
        ):
            raise ValueError("Los saldos iniciales deben ser válidos y no negativos")

        if solicitud.cop == 0 and solicitud.usdt_valor_cop == 0:
            raise ValueError("El portafolio necesita capital inicial")

        resultado = analizar_mercado(
            simbolo="USDTCOP",
            intervalo="1h",
            limite=100,
        )

        precio = obtener_precio_cerrado()

        decision = generar_decision(
            resultado["analisis"]
        )

        if solicitud.sesion_id:
            portafolio = _obtener_o_crear_sesion_demo(
                solicitud.sesion_id,
                precio,
                cop_inicial=solicitud.cop,
                usdt_valor_cop_inicial=solicitud.usdt_valor_cop,
            )
        else:
            usdt_inicial = solicitud.usdt_valor_cop / precio
            portafolio = crear_portafolio(
                cop=solicitud.cop,
                usdt=usdt_inicial,
                costo_base_usdt_cop=solicitud.usdt_valor_cop,
            )

        rango_grid = None
        if decision.get("accion") == "GRID_DEMO":
            try:
                rango_grid = obtener_rango_grid_binance(
                    simbolo="USDTCOP",
                    intervalo="1h",
                    limite=100,
                )
            except (ValueError, RuntimeError):
                rango_grid = None

        simulacion = ejecutar_decision_demo(
            portafolio=portafolio,
            decision=decision,
            precio=precio,
            rango_grid=rango_grid,
        )

        if solicitud.sesion_id:
            guardar_portafolio(portafolio, solicitud.sesion_id)

        return {
            "proyecto": "COP GRID AI",
            "modo": "DEMO",
            "operaciones_reales": False,
            "precio_referencia": precio,
            "analisis": resultado["analisis"],
            "decision": decision,
            "simulacion": simulacion,
        }

    except (ValueError, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error


@app.post("/simular/grid")
def simular_grid(solicitud: SimulacionRequest):
    """Ejecuta una simulación GRID independiente, sin órdenes reales."""

    try:
        if (
            not solicitud.cop.is_finite()
            or not solicitud.usdt_valor_cop.is_finite()
            or solicitud.cop < 0
            or solicitud.usdt_valor_cop < 0
        ):
            raise ValueError(
                "Los saldos iniciales deben ser válidos y no negativos"
            )

        if solicitud.cop == 0 and solicitud.usdt_valor_cop == 0:
            raise ValueError("El portafolio necesita capital inicial")

        precio = obtener_precio_cerrado()

        if solicitud.sesion_id:
            portafolio = _obtener_o_crear_sesion_demo(
                solicitud.sesion_id,
                precio,
                cop_inicial=solicitud.cop,
                usdt_valor_cop_inicial=solicitud.usdt_valor_cop,
            )
        else:
            usdt_inicial = solicitud.usdt_valor_cop / precio
            portafolio = crear_portafolio(
                cop=solicitud.cop,
                usdt=usdt_inicial,
                costo_base_usdt_cop=solicitud.usdt_valor_cop,
            )

        simulacion = ejecutar_grid_automatico_demo(
            portafolio=portafolio,
            precio=precio,
            simbolo="USDTCOP",
            intervalo="1h",
            limite=100,
        )

        if solicitud.sesion_id:
            guardar_portafolio(portafolio, solicitud.sesion_id)

        return {
            "proyecto": "COP GRID AI",
            "modo": "DEMO",
            "operaciones_reales": False,
            "precio_referencia": precio,
            "simulacion": simulacion,
        }

    except (ValueError, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error


@app.post("/background/tick")
def background_tick(
    authorization: str | None = Header(default=None),
    sesion_id: str = "default",
):
    """Ejecuta un ciclo DEMO programado desde GitHub Actions."""
    token_esperado = os.getenv("DEMO_WORKER_TOKEN", "").strip()
    if not token_esperado:
        raise HTTPException(
            status_code=503,
            detail="DEMO_WORKER_TOKEN no configurado en el servidor",
        )

    token_recibido = ""
    if isinstance(authorization, str) and authorization.startswith("Bearer "):
        token_recibido = authorization[7:].strip()

    if not hmac.compare_digest(token_recibido, token_esperado):
        raise HTTPException(status_code=401, detail="Token inválido")

    try:
        resultado = analizar_mercado(
            simbolo="USDTCOP",
            intervalo="1h",
            limite=100,
        )
        precio = obtener_precio_cerrado()
        decision = generar_decision(resultado["analisis"])
        portafolio = _obtener_o_crear_sesion_demo(sesion_id, precio)

        rango_grid = None
        if decision.get("accion") == "GRID_DEMO":
            rango_grid = obtener_rango_grid_binance(
                simbolo="USDTCOP",
                intervalo="1h",
                limite=100,
            )

        simulacion = ejecutar_decision_demo(
            portafolio=portafolio,
            decision=decision,
            precio=precio,
            rango_grid=rango_grid,
        )
        guardar_portafolio(portafolio, sesion_id)

        return {
            "proyecto": "COP GRID AI",
            "modo": "DEMO",
            "operaciones_reales": False,
            "sesion_id": sesion_id,
            "precio_referencia": precio,
            "decision": decision,
            "simulacion": simulacion,
        }
    except (ValueError, RuntimeError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.get("/sesion/{sesion_id}")
def obtener_sesion(sesion_id: str):
    """Consulta una sesión DEMO almacenada en SQLite."""
    try:
        portafolio = cargar_portafolio(sesion_id)
        precio = obtener_precio_cerrado()
        valoracion = valorar_portafolio(portafolio, precio)
        return {
            "sesion_id": sesion_id,
            "modo": "DEMO",
            "operaciones_reales": False,
            "precio_referencia": precio,
            "valoracion": valoracion,
            "historial": portafolio["historial"],
        }
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.get("/demo", response_class=HTMLResponse)
def panel_demo():
    """Panel móvil DEMO con compras en verde, ventas en rojo e historial de PnL."""
    return """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>COP GRID AI - Panel DEMO</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 16px; }
    .card { background: #1e293b; border-radius: 12px; padding: 16px; margin-bottom: 14px; }
    .badge-demo { background: #0284c7; color: #fff; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
    .btn { background: #2563eb; color: #fff; border: none; padding: 10px 14px; border-radius: 8px; font-weight: 600; cursor: pointer; margin-right: 8px; margin-top: 8px; }
    .btn-grid { background: #7c3aed; }
    .op-compra { color: #22c55e; font-weight: 700; }
    .op-venta { color: #ef4444; font-weight: 700; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { text-align: left; padding: 8px 6px; border-bottom: 1px solid #334155; }
  </style>
</head>
<body>
  <div class="card">
    <h2>COP GRID AI <span class="badge-demo">MODO DEMO</span></h2>
    <p>Simulación USDTCOP sin órdenes reales.</p>
    <button class="btn" onclick="simular('/simular')">Simular Adaptativo</button>
    <button class="btn btn-grid" onclick="simular('/simular/grid')">Simular GRID</button>
  </div>
  <div class="card" id="resumen">Cargando sesión DEMO...</div>
  <div class="card">
    <h3>Historial de operaciones</h3>
    <table>
      <thead><tr><th>Fecha</th><th>Tipo</th><th>Precio</th><th>Comisión COP</th><th>Ganancia COP</th></tr></thead>
      <tbody id="historial"></tbody>
    </table>
  </div>
  <script>
    const SESION_ID = "default";
    async function cargar() {
      const res = await fetch(`/sesion/${SESION_ID}`);
      if (!res.ok) {
        document.getElementById("resumen").innerText = "Aún no hay sesión guardada. Pulsa Simular para iniciar.";
        return;
      }
      const data = await res.json();
      const v = data.valoracion;
      document.getElementById("resumen").innerHTML =
        `<b>COP:</b> ${Number(v.cop).toFixed(2)} | <b>USDT:</b> ${Number(v.usdt).toFixed(4)}<br>` +
        `<b>Total COP:</b> ${Number(v.valor_total_cop).toFixed(2)} | <b>Ganancia realizada:</b> ${Number(v.ganancia_realizada_cop || 0).toFixed(2)} COP`;
      const tbody = document.getElementById("historial");
      tbody.innerHTML = (data.historial || []).slice().reverse().map(op => {
        const esCompra = op.tipo === "COMPRA_USDT";
        const cls = esCompra ? "op-compra" : "op-venta";
        const gan = op.ganancia_cop !== undefined && op.ganancia_cop !== null ? Number(op.ganancia_cop).toFixed(2) : "-";
        const fecha = op.timestamp ? new Date(op.timestamp).toLocaleString() : "-";
        return `<tr><td>${fecha}</td><td class="${cls}">${op.tipo}</td><td>${Number(op.precio).toFixed(2)}</td><td>${Number(op.comision_cop || 0).toFixed(2)}</td><td>${gan}</td></tr>`;
      }).join("");
    }
    async function simular(ruta) {
      await fetch(ruta, { method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({ sesion_id: SESION_ID }) });
      await cargar();
    }
    cargar();
  </script>
</body>
</html>"""