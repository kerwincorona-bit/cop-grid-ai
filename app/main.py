from datetime import datetime, timezone
import hmac
import logging
import os
import re
import time
from collections import defaultdict, deque
from decimal import Decimal
from uuid import uuid4
import psycopg

from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from app.config import INITIAL_COP, INITIAL_USDT_VALUE_COP
from app.market_analysis import analizar_mercado
from app.market_data import obtener_velas, obtener_precio_actual, obtener_libro_ordenes, obtener_velas_un_segundo, obtener_filtros_simbolo
from app.decision_engine import generar_decision
from app.paper_trading import crear_portafolio
from app.adaptive_trading import ejecutar_decision_demo
from app.grid_strategy import ejecutar_grid_demo, SLIPPAGE_DEMO
from app.grid_range import obtener_rango_grid_binance
from app.demo_storage import ejecutar_sesion_demo, comprobar_persistencia, cargar_portafolio, tipo_persistencia
from app.demo_ui import DEMO_HTML


logger = logging.getLogger(__name__)
_rate_buckets = defaultdict(deque)
BACKGROUND_LAST_TICK_UTC = None


app = FastAPI(
    title="COP GRID AI",
    description="Bot adaptativo USDTCOP en simulación DEMO",
    version="0.7.0",
)


@app.middleware("http")
async def limitar_solicitudes(request: Request, call_next):
    # Limitador por IP y ruta, en memoria; evita ráfagas accidentales y
    # abuso básico sin confiar en cabeceras X-Forwarded-For no verificadas.
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    mutating = request.method in ("POST", "PUT", "PATCH", "DELETE")
    clave = (ip, "mutacion" if mutating else "lectura")
    ventana = _rate_buckets[clave]
    while ventana and now - ventana[0] >= 60:
        ventana.popleft()
    limite = 60 if mutating else 120
    if len(ventana) >= limite:
        return JSONResponse(status_code=429, content={"detail": "Demasiadas solicitudes. Espera un minuto e inténtalo de nuevo."}, headers={"Retry-After": "60"})
    ventana.append(now)
    if len(_rate_buckets) > 2000:
        for llave in list(_rate_buckets):
            if not _rate_buckets[llave] or now - _rate_buckets[llave][-1] >= 120:
                _rate_buckets.pop(llave, None)
    return await call_next(request)


class SimulacionRequest(BaseModel):
    cop: Decimal = Decimal(str(INITIAL_COP))
    usdt_valor_cop: Decimal = Decimal(str(INITIAL_USDT_VALUE_COP))
    sesion_id: str = Field(default_factory=lambda: f"demo-{uuid4()}", min_length=1, max_length=80)


def _validar_identificador_sesion(sesion_id):
    # El ID de sesión funciona como credencial portadora: exigir UUID v4
    # evita nombres predecibles como "demo-1" que permitirían secuestro.
    patron = r"^demo-[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-4[0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$"
    if not isinstance(sesion_id, str) or not re.fullmatch(patron, sesion_id):
        raise ValueError("El identificador de sesión debe ser un UUID DEMO aleatorio")


def _validar_saldos(solicitud):
    if (
        not solicitud.cop.is_finite()
        or not solicitud.usdt_valor_cop.is_finite()
        or solicitud.cop < 0
        or solicitud.usdt_valor_cop < 0
    ):
        raise ValueError("Los saldos iniciales deben ser válidos y no negativos")
    if solicitud.cop > Decimal("1000000000000000") or solicitud.usdt_valor_cop > Decimal("1000000000000000"):
        raise ValueError("El capital inicial supera el límite máximo permitido para DEMO")
    if solicitud.cop == 0 and solicitud.usdt_valor_cop == 0:
        raise ValueError("El portafolio necesita capital inicial")
    _validar_identificador_sesion(solicitud.sesion_id)


def _anotar_historial_nuevo(portafolio, inicio, regimen, estrategia):
    ahora = datetime.now(timezone.utc).isoformat()
    for operacion in portafolio["historial"][inicio:]:
        operacion.setdefault("fecha_utc", ahora)
        operacion.setdefault("regimen", regimen)
        operacion.setdefault("estrategia", estrategia)
        operacion.setdefault("deslizamiento_estimado", str(SLIPPAGE_DEMO))


def _crear_portafolio_inicial(solicitud, precio):
    usdt_inicial = solicitud.usdt_valor_cop / precio
    portafolio = crear_portafolio(cop=solicitud.cop, usdt=usdt_inicial)
    # El capital inicial declarado aporta el costo base conocido del USDT.
    portafolio["usdt_costo_cop"] = solicitud.usdt_valor_cop
    portafolio["usdt_costo_conocido"] = usdt_inicial
    return portafolio


def _respuesta_error(error):
    # Registrar el detalle solo en los logs privados del servidor; la API
    # sigue mostrando un mensaje genérico al usuario.
    logger.exception("Error durante una operación DEMO")
    if isinstance(error, ValueError):
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error
    # No exponer detalles internos, rutas, consultas SQL ni respuestas privadas.
    raise HTTPException(
        status_code=503,
        detail="No fue posible completar la simulación DEMO. Inténtalo de nuevo.",
    ) from error


@app.exception_handler(Exception)
async def error_interno_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor."},
    )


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


def _ejecutar_grid_con_rango(portafolio, precio, rango, reglas_simbolo=None):
    return ejecutar_grid_demo(
        portafolio=portafolio,
        precio=precio,
        limite_inferior=rango["limite_inferior"],
        limite_superior=rango["limite_superior"],
        nivel_compra=rango["nivel_compra"],
        nivel_venta=rango["nivel_venta"],
        niveles_compra=rango.get("niveles_compra"),
        niveles_venta=rango.get("niveles_venta"),
        reglas_simbolo=reglas_simbolo,
        slippage=SLIPPAGE_DEMO,
    )


@app.get("/")
def inicio():
    return {
        "proyecto": "COP GRID AI",
        "estado": "Activo",
        "modo": "DEMO",
        "operaciones_reales": False,
        "version": app.version,
        "mensaje": "Sistema de simulación adaptativa",
    }


@app.get("/salud")
def salud():
    try:
        almacenamiento = comprobar_persistencia()
    except Exception as error:
        logger.exception("La persistencia DEMO no está disponible")
        raise HTTPException(
            status_code=503,
            detail="La base de datos DEMO no está disponible.",
        ) from error
    return {
        "estado": "correcto",
        "modo": "DEMO",
        "operaciones_reales": False,
        **almacenamiento,
    }


@app.get("/demo", response_class=HTMLResponse)
def panel_demo():
    """Panel web sencillo para probar el simulador desde el móvil."""
    return HTMLResponse(content=DEMO_HTML)


@app.get("/mercado/grafica")
def mercado_grafica(intervalo: str = Query(default="1h", max_length=3)):
    """Datos públicos para la gráfica del panel; no crea órdenes."""
    try:
        velas_obtenidas = obtener_velas(simbolo="USDTCOP", intervalo=intervalo, limite=72)
        ahora_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        velas = [
            vela for vela in velas_obtenidas
            if vela["close_time"] < ahora_ms
        ]
        if not velas:
            raise RuntimeError("No hay velas cerradas disponibles para la gráfica")
        precio = obtener_precio_actual(simbolo="USDTCOP")
        return {
            "simbolo": "USDTCOP",
            "intervalo": intervalo,
            "precio_actual": precio,
            "velas": [
                {
                    "open_time": vela["open_time"],
                    "close_time": vela["close_time"],
                    "open": vela["open"],
                    "high": vela["high"],
                    "low": vela["low"],
                    "close": vela["close"],
                    "volume": vela["volume"],
                }
                for vela in velas
            ],
            "modo": "DEMO",
            "operaciones_reales": False,
        }
    except (ValueError, RuntimeError) as error:
        _respuesta_error(error)


@app.get("/mercado/velas/1s")
def mercado_velas_un_segundo(segundos: int = Query(default=60, ge=1, le=120)):
    """Velas reales de 1 segundo construidas con operaciones públicas."""
    try:
        return {
            "simbolo": "USDTCOP",
            "intervalo": "1s",
            "velas": obtener_velas_un_segundo(simbolo="USDTCOP", segundos=segundos),
            "precio_actual": obtener_precio_actual(simbolo="USDTCOP"),
            "modo": "DATOS_PUBLICOS",
            "operaciones_reales": False,
        }
    except (ValueError, RuntimeError) as error:
        _respuesta_error(error)


@app.get("/mercado/velas/5s")
def mercado_velas_cinco_segundos(segundos: int = Query(default=60, ge=1, le=120)):
    """Velas reales de 5 segundos construidas con operaciones públicas."""
    try:
        return {
            "simbolo": "USDTCOP",
            "intervalo": "5s",
            "velas": obtener_velas_un_segundo(
                simbolo="USDTCOP", segundos=segundos, tamano_vela=5
            ),
            "precio_actual": obtener_precio_actual(simbolo="USDTCOP"),
            "modo": "DATOS_PUBLICOS",
            "operaciones_reales": False,
        }
    except (ValueError, RuntimeError) as error:
        _respuesta_error(error)


@app.get("/mercado/libro")
def mercado_libro():
    """Profundidad pública real de Binance en modo de solo lectura."""
    try:
        return obtener_libro_ordenes(simbolo="USDTCOP", limite=10)
    except (ValueError, RuntimeError) as error:
        _respuesta_error(error)


@app.get("/sesion/{sesion_id}/resumen")
def resumen_sesion_demo(sesion_id: str):
    """Devuelve cartera e historial guardados; solo lectura."""
    try:
        _validar_identificador_sesion(sesion_id)
        portafolio = cargar_portafolio(sesion_id)
        historial_total = len(portafolio["historial"])
        portafolio_resumen = {**portafolio, "historial": portafolio["historial"][-100:]}
        return {
            "sesion_id": sesion_id,
            "portafolio": portafolio_resumen,
            "historial_total": historial_total,
            "persistencia": tipo_persistencia(),
            "modo": "DEMO",
            "operaciones_reales": False,
        }
    except ValueError as error:
        if str(error) == "Portafolio no encontrado":
            raise HTTPException(status_code=404, detail="Sesión DEMO no encontrada") from error
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (OSError, psycopg.Error) as error:
        _respuesta_error(error)


@app.get("/sesion/{sesion_id}/historial")
def historial_sesion_demo(
    sesion_id: str,
    limite: int = Query(default=100, ge=1, le=500),
    desplazamiento: int = Query(default=0, ge=0, le=1000000),
):
    """Historial paginado, del más reciente al más antiguo."""
    try:
        _validar_identificador_sesion(sesion_id)
        portafolio = cargar_portafolio(sesion_id)
        historial = portafolio["historial"]
        registros = list(reversed(historial))[desplazamiento:desplazamiento + limite]
        return {
            "sesion_id": sesion_id,
            "total": len(historial),
            "limite": limite,
            "desplazamiento": desplazamiento,
            "registros": registros,
            "modo": "DEMO",
            "operaciones_reales": False,
        }
    except ValueError as error:
        if str(error) == "Portafolio no encontrado":
            raise HTTPException(status_code=404, detail="Sesión DEMO no encontrada") from error
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (OSError, psycopg.Error) as error:
        _respuesta_error(error)


@app.get("/grid/pendientes")
def grid_ordenes_pendientes(sesion_id: str = Query(..., min_length=1, max_length=80)):
    """Devuelve solo niveles GRID aún pendientes; es una consulta de solo lectura."""
    try:
        _validar_identificador_sesion(sesion_id)
        precio = obtener_precio_actual(simbolo="USDTCOP")
        rango = obtener_rango_grid_binance(
            simbolo="USDTCOP", intervalo="1h", limite=100
        )
        try:
            portafolio = cargar_portafolio(sesion_id)
        except ValueError as error:
            if str(error) != "Portafolio no encontrado":
                raise
            portafolio = {}
        estado = portafolio.get("grid_estado") or {}
        pendientes = []
        niveles_estado = portafolio.get("grid_niveles_estado", {})
        if rango.get("niveles_compra") is not None:
            for nivel in rango["niveles_compra"]:
                if not niveles_estado.get(f"C:{nivel}", False):
                    pendientes.append({"tipo": "COMPRA", "precio": nivel, "estado": "PENDIENTE"})
            for nivel in rango["niveles_venta"]:
                if not niveles_estado.get(f"V:{nivel}", False):
                    pendientes.append({"tipo": "VENTA", "precio": nivel, "estado": "PENDIENTE"})
        else:
            if not estado.get("compra_bloqueada", False):
                pendientes.append({"tipo": "COMPRA", "precio": rango["nivel_compra"], "estado": "PENDIENTE"})
            if not estado.get("venta_bloqueada", False):
                pendientes.append({"tipo": "VENTA", "precio": rango["nivel_venta"], "estado": "PENDIENTE"})
        return {
            "sesion_id": sesion_id,
            "precio_referencia": precio,
            "rango_grid": rango,
            "ordenes_pendientes": pendientes,
            "modo": "DEMO",
            "operaciones_reales": False,
        }
    except (ValueError, RuntimeError, OSError, psycopg.Error) as error:
        _respuesta_error(error)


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


@app.get("/sesion/{sesion_id}/estado")
def estado_sesion_demo(sesion_id: str):
    """Indica si una sesión DEMO ya existe en el almacenamiento persistente."""
    try:
        _validar_identificador_sesion(sesion_id)
        cargar_portafolio(sesion_id)
        return {
            "sesion_id": sesion_id,
            "existe": True,
            "estado": "RECUPERADA",
            "persistencia": tipo_persistencia(),
            "modo": "DEMO",
            "operaciones_reales": False,
        }
    except ValueError as error:
        if str(error) == "Portafolio no encontrado":
            return {
                "sesion_id": sesion_id,
                "existe": False,
                "estado": "NUEVA",
                "persistencia": tipo_persistencia(),
                "modo": "DEMO",
                "operaciones_reales": False,
            }
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (OSError, psycopg.Error) as error:
        _respuesta_error(error)


@app.post("/simular")
def simular(solicitud: SimulacionRequest):
    """Simula una decisión adaptativa con lectura-modificación-guardado atómico."""
    try:
        _validar_saldos(solicitud)
        resultado = analizar_mercado(simbolo="USDTCOP", intervalo="1h", limite=100)
        precio = obtener_precio_actual(simbolo="USDTCOP")
        decision = generar_decision(resultado["analisis"])

        # Consultas externas antes de abrir la transacción de persistencia.
        rango = None
        reglas_simbolo = None
        accion = decision.get("accion")
        if accion in ("GRID_DEMO", "EVALUAR_GRID_DEMO"):
            try:
                rango = obtener_rango_grid_binance(
                    simbolo="USDTCOP", intervalo="1h", limite=100
                )
                reglas_simbolo = obtener_filtros_simbolo("USDTCOP")
            except (RuntimeError, OSError, ValueError):
                if accion != "EVALUAR_GRID_DEMO":
                    raise
                # En transición, la falta de un rango fiable no bloquea
                # la simulación: se conserva el portafolio y no se opera.
                logger.warning(
                    "GRID condicional omitido: no hay un rango o filtros válidos"
                )
                rango = None
                reglas_simbolo = None
                decision["accion"] = "ESPERAR"
                decision["explicacion"] = (
                    "Transición: no hay un rango GRID fiable; "
                    "se conserva el portafolio sin operar"
                )
            else:
                if accion == "EVALUAR_GRID_DEMO":
                    decision["accion"] = "GRID_CONDICIONAL_DEMO"
                    decision["explicacion"] = (
                        "Rango válido: evaluar niveles GRID en modo DEMO"
                    )

        elif accion in ("ACUMULAR_COP", "ACUMULAR_USDT"):
            reglas_simbolo = obtener_filtros_simbolo("USDTCOP")

        inicial = _crear_portafolio_inicial(solicitud, precio)

        def ejecutar(portafolio):
            inicio_historial = len(portafolio["historial"])
            if rango is not None and accion == "GRID_DEMO":
                # En lateral primero corrige desviaciones grandes al 50/50.
                # Si no requiere rebalanceo, conserva la operativa GRID.
                equilibrio = ejecutar_decision_demo(
                    portafolio=portafolio,
                    decision=decision,
                    precio=precio,
                    slippage=SLIPPAGE_DEMO,
                    reglas_simbolo=reglas_simbolo,
                )
                if equilibrio.get("operacion") != "NINGUNA":
                    simulacion = equilibrio
                else:
                    simulacion = _ejecutar_grid_con_rango(portafolio, precio, rango, reglas_simbolo)
            elif rango is not None:
                simulacion = _ejecutar_grid_con_rango(portafolio, precio, rango, reglas_simbolo)
            else:
                simulacion = ejecutar_decision_demo(
                    portafolio=portafolio,
                    decision=decision,
                    precio=precio,
                    slippage=SLIPPAGE_DEMO,
                    reglas_simbolo=reglas_simbolo,
                )
            _anotar_historial_nuevo(
                portafolio, inicio_historial,
                resultado["analisis"].get("regimen", "NO_DEFINIDO"),
                decision.get("accion", "ADAPTATIVA"),
            )
            return simulacion

        simulacion = ejecutar_sesion_demo(
            solicitud.sesion_id, inicial, ejecutar
        )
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
    except (ValueError, RuntimeError, OSError, psycopg.Error) as error:
        _respuesta_error(error)


@app.post("/simular/grid")
def simular_grid(solicitud: SimulacionRequest):
    """Ejecuta GRID DEMO con sesión transaccional persistente."""
    try:
        _validar_saldos(solicitud)
        precio = obtener_precio_actual(simbolo="USDTCOP")
        rango = obtener_rango_grid_binance(
            simbolo="USDTCOP", intervalo="1h", limite=100
        )
        reglas_simbolo = obtener_filtros_simbolo("USDTCOP")
        inicial = _crear_portafolio_inicial(solicitud, precio)

        def ejecutar(portafolio):
            inicio_historial = len(portafolio["historial"])
            simulacion = _ejecutar_grid_con_rango(portafolio, precio, rango, reglas_simbolo)
            _anotar_historial_nuevo(portafolio, inicio_historial, "MANUAL", "GRID")
            return simulacion

        simulacion = ejecutar_sesion_demo(
            solicitud.sesion_id, inicial, ejecutar
        )
        return {
            "proyecto": "COP GRID AI",
            "modo": "DEMO",
            "operaciones_reales": False,
            "sesion_id": solicitud.sesion_id,
            "precio_referencia": precio,
            "rango_grid": rango,
            "simulacion": simulacion,
        }
    except (ValueError, RuntimeError, OSError, psycopg.Error) as error:
        _respuesta_error(error)


def _configuracion_worker_demo():
    sesion_id = os.getenv("DEMO_SESSION_ID", "").strip()
    token = os.getenv("DEMO_WORKER_TOKEN", "").strip()
    if not sesion_id or len(token) < 32:
        raise HTTPException(
            status_code=503,
            detail="El trabajador DEMO no está configurado en el servidor.",
        )
    try:
        _validar_identificador_sesion(sesion_id)
    except ValueError as error:
        raise HTTPException(status_code=503, detail="La sesión del trabajador DEMO no es válida.") from error
    return sesion_id, token


@app.post("/background/tick")
def background_tick(request: Request):
    """Ciclo automático DEMO protegido para el proceso de segundo plano."""
    sesion_id, token = _configuracion_worker_demo()
    _validar_token_worker(request, token)
    try:
        cop = Decimal(os.getenv("DEMO_INITIAL_COP", str(INITIAL_COP)))
        usdt_valor_cop = Decimal(
            os.getenv("DEMO_INITIAL_USDT_VALUE_COP", str(INITIAL_USDT_VALUE_COP))
        )
        solicitud = SimulacionRequest(
            cop=cop,
            usdt_valor_cop=usdt_valor_cop,
            sesion_id=sesion_id,
        )
        resultado = simular(solicitud)
        global BACKGROUND_LAST_TICK_UTC
        BACKGROUND_LAST_TICK_UTC = datetime.now(timezone.utc).isoformat()
        return resultado
    except (ValueError, ArithmeticError) as error:
        raise HTTPException(status_code=503, detail="Configuración de capital DEMO inválida.") from error


def _validar_token_worker(request: Request, token: str):
    autorizacion = request.headers.get("authorization", "")
    if not hmac.compare_digest(autorizacion, "Bearer " + token):
        raise HTTPException(status_code=401, detail="No autorizado")


@app.get("/background/status")
def background_status(request: Request):
    """Estado DEMO; los saldos e historial requieren el token del trabajador."""
    try:
        sesion_id, token = _configuracion_worker_demo()
    except HTTPException:
        return {
            "configurado": False,
            "autorizado": False,
            "existe": False,
            "modo": "DEMO",
            "operaciones_reales": False,
        }
    if not hmac.compare_digest(
        request.headers.get("authorization", ""), "Bearer " + token
    ):
        return {
            "configurado": True,
            "autorizado": False,
            "existe": False,
            "modo": "DEMO",
            "operaciones_reales": False,
        }
    try:
        portafolio = cargar_portafolio(sesion_id)
    except ValueError as error:
        if str(error) == "Portafolio no encontrado":
            return {
                "configurado": True,
                "autorizado": True,
                "sesion_id": sesion_id,
                "existe": False,
                "modo": "DEMO",
                "operaciones_reales": False,
            }
        raise HTTPException(status_code=503, detail="No se pudo leer la sesión DEMO.") from error
    except (OSError, psycopg.Error) as error:
        _respuesta_error(error)
    historial_total = len(portafolio["historial"])
    return {
        "configurado": True,
        "autorizado": True,
        "sesion_id": sesion_id,
        "existe": True,
        "portafolio": {**portafolio, "historial": portafolio["historial"][-100:]},
        "historial_total": historial_total,
        "persistencia": tipo_persistencia(),
        "ultimo_ciclo_utc": BACKGROUND_LAST_TICK_UTC,
        "modo": "DEMO",
        "operaciones_reales": False,
    }


@app.get("/background/pending")
def background_pending(request: Request):
    """Órdenes GRID pendientes; requiere el token de lectura del trabajador."""
    sesion_id, token = _configuracion_worker_demo()
    _validar_token_worker(request, token)
    resultado = grid_ordenes_pendientes(sesion_id)
    return resultado
