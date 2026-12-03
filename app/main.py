
from fastapi import FastAPI, HTTPException

from app.market_analysis import analizar_mercado


app = FastAPI(
    title="COP GRID AI",
    description="Bot adaptativo para el mercado USDTCOP",
    version="0.2.0"
)


@app.get("/")
def inicio():
    return {
        "proyecto": "COP GRID AI",
        "estado": "Activo",
        "modo": "DEMO",
        "mensaje": "Sistema en construcción"
    }


@app.get("/salud")
def salud():
    return {
        "estado": "correcto",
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

        return {
            "proyecto": "COP GRID AI",
            "modo": "DEMO",
            "operaciones_reales": False,
            "mensaje": "Análisis de mercado completado",
            "resultado": resultado,
        }

    except (ValueError, RuntimeError) as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error
