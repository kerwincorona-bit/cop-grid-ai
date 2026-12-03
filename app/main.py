from fastapi import FastAPI, HTTPException

from app.market_analysis import analizar_mercado
from app.decision_engine import generar_decision


app = FastAPI(
    title="COP GRID AI",
    description="Bot adaptativo para el mercado USDTCOP",
    version="0.3.0"
)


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
            "mensaje": "Análisis y decisión completados",
            "resultado": resultado,
            "decision": decision,
        }

    except (ValueError, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error