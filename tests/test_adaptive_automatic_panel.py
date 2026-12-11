from app.demo_ui import DEMO_HTML

def test_ciclo_automatico_usa_motor_adaptativo():
    inicio = DEMO_HTML.index("async function automaticTick()")
    fin = DEMO_HTML.index("function startAutomatic()", inicio)
    ciclo = DEMO_HTML[inicio:fin]

    assert 'run("/simular",p)' in ciclo
    assert 'run("/simular/grid",p)' not in ciclo
    assert "detectando el régimen" in ciclo

def test_panel_distingue_grid_manual_de_estrategia_automatica():
    assert "Estrategia adaptativa automática DEMO" in DEMO_HTML
    assert '$("grid").onclick=()=>{const p=payload();if(p)run("/simular/grid",p);};' in DEMO_HTML
