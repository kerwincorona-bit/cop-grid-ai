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
from app.demo_storage import guardar_portafolio, cargar_portafolio


app = FastAPI(
    title="COP GRID AI",
    description="Bot adaptativo USDTCOP en simulación",
    version="0.6.0",
)


class SimulacionRequest(BaseModel):
    cop: Decimal = Decimal(str(INITIAL_COP))
    usdt_valor_cop: Decimal = Decimal(str(INITIAL_USDT_VALUE_COP))
    sesion_id: str = "demo-principal"


def _validar_saldos(solicitud):
    if (
        not solicitud.cop.is_finite()
        or not solicitud.usdt_valor_cop.is_finite()
        or solicitud.cop < 0
        or solicitud.usdt_valor_cop < 0
    ):
        raise ValueError("Los saldos iniciales deben ser válidos y no negativos")
    if solicitud.cop == 0 and solicitud.usdt_valor_cop == 0:
        raise ValueError("El portafolio necesita capital inicial")
    if (
        not isinstance(solicitud.sesion_id, str)
        or not solicitud.sesion_id.strip()
        or len(solicitud.sesion_id) > 80
    ):
        raise ValueError("El identificador de sesión debe tener entre 1 y 80 caracteres")


def _obtener_portafolio_sesion(solicitud, precio):
    """Recupera el portafolio de la sesión o crea uno por primera vez."""

    try:
        return cargar_portafolio(solicitud.sesion_id)
    except ValueError as error:
        if str(error) != "Portafolio no encontrado":
            raise

    usdt_inicial = solicitud.usdt_valor_cop / precio
    return crear_portafolio(cop=solicitud.cop, usdt=usdt_inicial)


def _guardar_portafolio_sesion(solicitud, portafolio):
    guardar_portafolio(portafolio, solicitud.sesion_id)


def _respuesta_error(error):
    codigo = 422 if isinstance(error, ValueError) else 503
    raise HTTPException(status_code=codigo, detail=str(error)) from error


def obtener_precio_cerrado():
    """Obtiene el último precio de una vela ya cerrada."""

    velas = obtener_velas(simbolo="USDTCOP", intervalo="1h", limite=100)
    if not isinstance(velas, list) or not velas:
        raise RuntimeError("No hay velas disponibles")

    ahora_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    velas_cerradas = [vela for vela in velas if vela["close_time"] < ahora_ms]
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
        "mensaje": "Sistema adaptativo en construcción",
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
        resultado = analizar_mercado(simbolo="USDTCOP", intervalo="1h", limite=100)
        decision = generar_decision(resultado["analisis"])
        return {
            "proyecto": "COP GRID AI",
            "modo": "DEMO",
            "operaciones_reales": False,
            "resultado": resultado,
            "decision": decision,
        }
    except (ValueError, RuntimeError) as error:
        _respuesta_error(error)


@app.post("/simular")
def simular(solicitud: SimulacionRequest):
    """Ejecuta y persiste la sesión adaptativa exclusivamente en DEMO."""

    try:
        _validar_saldos(solicitud)
        resultado = analizar_mercado(simbolo="USDTCOP", intervalo="1h", limite=100)
        precio = obtener_precio_cerrado()
        decision = generar_decision(resultado["analisis"])
        portafolio = _obtener_portafolio_sesion(solicitud, precio)

        if decision["accion"] == "GRID_DEMO":
            simulacion = ejecutar_grid_automatico_demo(
                portafolio=portafolio,
                precio=precio,
                simbolo="USDTCOP",
                intervalo="1h",
                limite=100,
            )
        else:
            simulacion = ejecutar_decision_demo(
                portafolio=portafolio,
                decision=decision,
                precio=precio,
            )

        _guardar_portafolio_sesion(solicitud, portafolio)
        return {
            "proyecto": "COP GRID AI",
            "modo": "DEMO",
            "operaciones_reales": False,
            "sesion_id": solicitud.sesion_id,
            "precio_referencia": precio,
            "analisis": resultado["analisis"],
            "decision": decision,
            "simulacion": simulacion,
        }
    except (ValueError, RuntimeError) as error:
        _respuesta_error(error)


@app.post("/simular/grid")
def simular_grid(solicitud: SimulacionRequest):
    """Ejecuta y persiste una sesión GRID exclusivamente DEMO."""

    try:
        _validar_saldos(solicitud)
        precio = obtener_precio_cerrado()
        portafolio = _obtener_portafolio_sesion(solicitud, precio)
        simulacion = ejecutar_grid_automatico_demo(
            portafolio=portafolio,
            precio=precio,
            simbolo="USDTCOP",
            intervalo="1h",
            limite=100,
        )
        _guardar_portafolio_sesion(solicitud, portafolio)
        return {
            "proyecto": "COP GRID AI",
            "modo": "DEMO",
            "operaciones_reales": False,
            "sesion_id": solicitud.sesion_id,
            "precio_referencia": precio,
            "simulacion": simulacion,
        }
    except (ValueError, RuntimeError) as error:
        _respuesta_error(error)
