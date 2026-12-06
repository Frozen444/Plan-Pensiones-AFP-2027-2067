"""Modelo de simulación de pensión AFP 2027-2067 (AFP Integra, Fondo 2).

Fase de acumulación anual:
    S_t = S_{t-1} (1 + r_n) + 12 * a * W_t * delta_t
    r_n = (1 + r)(1 - c) - 1,   W_t = W_0 (1 + g)^t
Fase de desacumulación (retiro programado en soles de 2027):
    P = F * i / (1 - (1 + i)^-n) / 12
"""
from dataclasses import dataclass, replace

ANIO_INI = 2027
ANIO_FIN = 2067
N_ANIOS = ANIO_FIN - ANIO_INI + 1
EDAD_INI = 24
EDAD_JUB = 65
TASA_APORTE = 0.10
PENSION_MINIMA = 600


@dataclass(frozen=True)
class Supuestos:
    sueldo: float = 1230.0      # RMV vigente (DS 015-2026-TR)
    saldo: float = 380.0        # saldo actual aproximado
    rent: float = 0.07          # rentabilidad nominal anual Fondo 2
    comision: float = 0.0078    # comisión anual sobre saldo (Integra)
    crec: float = 0.03          # crecimiento nominal del sueldo
    inflacion: float = 0.02     # meta BCRP
    rent_jub: float = 0.03      # rentabilidad real en la jubilación
    edad_vida: int = 85


def rango_laguna(anios, momento):
    """Años (desde, hasta) sin aportes. momento: 'inicio', 'mitad' o 'final'."""
    if not anios:
        return None
    if momento == "inicio":
        a = ANIO_INI
    elif momento == "final":
        a = ANIO_FIN - anios + 1
    else:
        a = ANIO_INI + (N_ANIOS - anios) // 2
    return (a, a + anios - 1)


def simular(p: Supuestos, laguna=None, voluntario=0.0):
    rn = (1 + p.rent) * (1 - p.comision) - 1
    saldo = p.saldo
    filas = []
    for i in range(N_ANIOS):
        anio = ANIO_INI + i
        sueldo = p.sueldo * (1 + p.crec) ** i
        sin_aporte = laguna is not None and laguna[0] <= anio <= laguna[1]
        aporte = 0.0 if sin_aporte else 12 * sueldo * TASA_APORTE + 12 * voluntario * (1 + p.crec) ** i
        ganancia = saldo * rn
        saldo = saldo + ganancia + aporte
        filas.append({
            "Año": anio, "Edad": EDAD_INI + i, "Sueldo": sueldo, "Aporte anual": aporte,
            "Rentabilidad neta": ganancia, "Saldo": saldo,
            "Saldo (S/ 2027)": saldo / (1 + p.inflacion) ** (i + 1), "Aporta": not sin_aporte,
        })
    return filas


def resumen(p: Supuestos, laguna=None, voluntario=0.0):
    filas = simular(p, laguna, voluntario)
    real = filas[-1]["Saldo (S/ 2027)"]
    n = p.edad_vida - EDAD_JUB
    i = p.rent_jub
    if n <= 0:
        anual = 0.0
    elif i > 0:
        anual = real * i / (1 - (1 + i) ** -n)
    else:
        anual = real / n
    consumo, b = [], real
    for k in range(1, max(n, 0) + 1):
        b = max(0.0, b * (1 + i) - anual)
        consumo.append({"Año": ANIO_FIN + k, "Saldo (S/ 2027)": b})
    sueldo_final_real = filas[-1]["Sueldo"] / (1 + p.inflacion) ** N_ANIOS
    aportes = p.saldo + sum(f["Aporte anual"] for f in filas)
    return {
        "filas": filas, "consumo": consumo, "fondo_nominal": filas[-1]["Saldo"], "fondo_real": real,
        "pension": anual / 12, "n": n, "anios_aporte": sum(f["Aporta"] for f in filas),
        "aportes": aportes, "reemplazo": (anual / 12) / sueldo_final_real,
        "pension_2068": anual / 12 * (1 + p.inflacion) ** N_ANIOS,
    }


def voluntario_necesario(p: Supuestos, laguna):
    """Aporte voluntario mensual (S/ de 2027, indexado al sueldo) que iguala el fondo sin laguna."""
    meta = resumen(p)["fondo_nominal"]
    s0 = resumen(p, laguna)["fondo_nominal"]
    s1 = resumen(p, laguna, 1.0)["fondo_nominal"]
    return (meta - s0) / (s1 - s0)


def pension_con(p: Supuestos, **cambios):
    return resumen(replace(p, **cambios))["pension"]
