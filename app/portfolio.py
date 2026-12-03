from decimal import Decimal


def calcular_portafolio(cop, usdt, precio):
    cop = Decimal(str(cop))
    usdt = Decimal(str(usdt))
    precio = Decimal(str(precio))

    if precio <= 0:
        raise ValueError("El precio debe ser mayor que cero")

    valor_usdt_cop = usdt * precio
    valor_total = cop + valor_usdt_cop

    if valor_total == 0:
        porcentaje_cop = Decimal("0")
        porcentaje_usdt = Decimal("0")
    else:
        porcentaje_cop = cop / valor_total * 100
        porcentaje_usdt = valor_usdt_cop / valor_total * 100

    return {
        "cop": float(cop),
        "usdt": float(usdt),
        "valor_usdt_en_cop": float(valor_usdt_cop),
        "valor_total_cop": float(valor_total),
        "porcentaje_cop": float(porcentaje_cop),
        "porcentaje_usdt": float(porcentaje_usdt),
    }