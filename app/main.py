from datetime import datetime, timezone
from decimal import Decimal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.config import INITIAL_COP, INITIAL_USDT_VALUE_COP
from app.market_analysis import analizar_mercado
from app.market_data import obtener_velas
from app.decision_engine import generar_decision
from app.paper_trading import crear_portafolio
from app.adaptive_trading import ejecutar_decision_demo
from app.grid_strategy import ejecutar_grid_automatico_demo


app = FastAPI(
    title="COP GRID AI",
    description="Bot adaptativo USDTCOP en simulación",
    version="0.4.0"
)


class SimulacionRequest(BaseModel):
    cop: Decimal = Decimal(str(INITIAL_COP))
    usdt_valor_cop: Decimal = Decimal(str(INITIAL_USDT_VALUE_COP))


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


@app.get("/")
def inicio():
    return {
        "proyecto": "COP GRID AI",
        "estado": "Activo",
        "modo": "DEMO",
        "operaciones_reales": False,
        "mensaje": "Sistema adaptativo en construcción"
    }


@app.get("/salud")
def salud():
    return {
        "estado": "correcto",
        "modo": "DEMO",
        "operaciones_reales": False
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
    """Ejecuta una simulación independiente, sin órdenes reales."""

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

        usdt_inicial = solicitud.usdt_valor_cop / precio

        portafolio = crear_portafolio(
            cop=solicitud.cop,
            usdt=usdt_inicial,
        )

        simulacion = ejecutar_decision_demo(
            portafolio=portafolio,
            decision=decision,
            precio=precio,
        )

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

        usdt_inicial = solicitud.usdt_valor_cop / precio

        portafolio = crear_portafolio(
            cop=solicitud.cop,
            usdt=usdt_inicial,
        )

        simulacion = ejecutar_grid_automatico_demo(
            portafolio=portafolio,
            precio=precio,
            simbolo="USDTCOP",
            intervalo="1h",
            limite=100,
        )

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