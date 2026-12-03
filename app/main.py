from fastapi import FastAPI

app = FastAPI(
    title="COP GRID AI",
    description="Bot adaptativo para el mercado USDTCOP",
    version="0.1.0"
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