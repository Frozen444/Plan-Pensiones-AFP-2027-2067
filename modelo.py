"""Modelo de simulación de pensión AFP (AFP Integra, Fondo 2).

Acumulación anual, nominal y real:
    S_t = S_{t-1} (1 + r_n) + A_t                    (nominal)
    R_t = R_{t-1} (1 + r_real) + A_t / (1 + pi)^t     (soles del año inicial)
    r_n = (1 + r)(1 - c) - 1
    r_real = (1 + r_n) / (1 + pi) - 1   (Fisher)   o   r_n - pi   (diferencia simple)
    A_t = 12 * a * W_t * delta_t
    W_t = W_0 (1 + g)^t (1 + k)^floor(t / m)          (m: años entre ascensos, k: aumento)
Desacumulación (retiro programado, en soles del año inicial):
    P = F * i / (1 - (1 + i)^-n) / 12
"""
from dataclasses import asdict, dataclass, replace

ANIO_INI = 2027
TASA_APORTE = 0.10
PENSION_MINIMA = 600


@dataclass(frozen=True)
class Supuestos:
    sueldo: float = 1230.0      # RMV vigente (DS 015-2026-TR)
    saldo: float = 380.0        # saldo actual aproximado
    edad_ini: int = 24
    edad_jub: int = 65
    edad_vida: int = 85
    crec: float = 0.03          # crecimiento nominal anual del sueldo
    asc_cada: int = 0           # años entre ascensos (0 = sin ascensos)
    asc_pct: float = 0.0        # aumento por ascenso
    laguna: int = 0             # años sin aportar
    momento: str = "inicio"     # inicio, mitad o final
    rent: float = 0.07          # rentabilidad nominal anual Fondo 2
    comision: float = 0.0078    # comisión anual sobre saldo (Integra)
    inflacion: float = 0.02     # meta BCRP
    metodo: str = "fisher"      # fisher o simple
    rent_jub: float = 0.03      # rentabilidad real en la jubilación

    @property
    def n_aporte(self):
        return max(self.edad_jub - self.edad_ini, 1)

    @property
    def anio_fin(self):
        return ANIO_INI + self.n_aporte - 1


ESCENARIOS = {
    "Básico": Supuestos(rent=0.05, inflacion=0.03, crec=0.025, laguna=10, momento="mitad"),
    "Intermedio": Supuestos(),
    "Optimista": Supuestos(rent=0.09, asc_cada=5, asc_pct=0.10),
}

DESCRIPCION = {
    "Básico": "Rentabilidad baja (5 %), inflación alta (3 %), 10 años sin aportar a mitad de carrera y sin ascensos.",
    "Intermedio": "Caso base: rentabilidad 7 %, inflación 2 %, aportes todos los años y sin ascensos.",
    "Optimista": "Rentabilidad alta (9 %), inflación 2 %, aportes todos los años y un ascenso de 10 % cada 5 años.",
}


def neta_nominal(p: Supuestos):
    return (1 + p.rent) * (1 - p.comision) - 1


def tasa_real(p: Supuestos):
    rn = neta_nominal(p)
    if p.metodo == "simple":
        return rn - p.inflacion
    return (1 + rn) / (1 + p.inflacion) - 1


def rango_laguna(p: Supuestos, anios=None, momento=None):
    """Años (desde, hasta) sin aportes dentro del periodo de aporte."""
    anios = p.laguna if anios is None else anios
    momento = p.momento if momento is None else momento
    anios = min(anios, p.n_aporte - 1)
    if anios <= 0:
        return None
    if momento == "inicio":
        a = ANIO_INI
    elif momento == "final":
        a = p.anio_fin - anios + 1
    else:
        a = ANIO_INI + (p.n_aporte - anios) // 2
    return (a, a + anios - 1)


def sueldo_anio(p: Supuestos, i):
    w = p.sueldo * (1 + p.crec) ** i
    if p.asc_cada > 0 and p.asc_pct > 0:
        w *= (1 + p.asc_pct) ** (i // p.asc_cada)
    return w


def simular(p: Supuestos, laguna="auto", voluntario=0.0):
    lag = rango_laguna(p) if laguna == "auto" else laguna
    rn, rr = neta_nominal(p), tasa_real(p)
    nom = real = p.saldo
    filas = []
    for i in range(p.n_aporte):
        anio = ANIO_INI + i
        w = sueldo_anio(p, i)
        sin_aporte = lag is not None and lag[0] <= anio <= lag[1]
        aporte = 0.0 if sin_aporte else 12 * w * TASA_APORTE + 12 * voluntario * (1 + p.crec) ** i
        deflactor = (1 + p.inflacion) ** (i + 1)
        ganancia = nom * rn
        nom = nom + ganancia + aporte
        real = real * (1 + rr) + aporte / deflactor
        filas.append({"Año": anio, "Edad": p.edad_ini + i, "Sueldo": w, "Aporte anual": aporte,
                      "Rentabilidad neta": ganancia, "Saldo": nom, "Saldo (S/ 2027)": real,
                      "Aporta": not sin_aporte})
    return filas


def resumen(p: Supuestos, laguna="auto", voluntario=0.0):
    filas = simular(p, laguna, voluntario)
    real = filas[-1]["Saldo (S/ 2027)"]
    n, i = p.edad_vida - p.edad_jub, p.rent_jub
    if n <= 0:
        anual = 0.0
    elif i > 0:
        anual = real * i / (1 - (1 + i) ** -n)
    else:
        anual = real / n
    consumo, b = [], real
    for k in range(1, max(n, 0) + 1):
        b = max(0.0, b * (1 + i) - anual)
        consumo.append({"Año": p.anio_fin + k, "Saldo (S/ 2027)": b})
    N = p.n_aporte
    sueldo_final_real = filas[-1]["Sueldo"] / (1 + p.inflacion) ** N
    aportes = p.saldo + sum(f["Aporte anual"] for f in filas)
    return {
        "filas": filas, "consumo": consumo, "fondo_nominal": filas[-1]["Saldo"], "fondo_real": real,
        "pension": anual / 12, "pension_anual": anual, "n": n,
        "anios_aporte": sum(f["Aporta"] for f in filas), "aportes": aportes,
        "reemplazo": (anual / 12) / sueldo_final_real if sueldo_final_real else 0.0,
        "pension_nominal_jub": anual / 12 * (1 + p.inflacion) ** N,
        "total_cobrado": anual * max(n, 0), "tasa_real": tasa_real(p), "laguna": rango_laguna(p),
    }


def voluntario_necesario(p: Supuestos):
    """Aporte voluntario mensual (S/ de 2027, indexado al sueldo) que iguala el fondo sin laguna."""
    lag = rango_laguna(p)
    if lag is None:
        return 0.0
    meta = resumen(p, laguna=None)["fondo_real"]
    s0 = resumen(p)["fondo_real"]
    s1 = resumen(p, voluntario=1.0)["fondo_real"]
    return (meta - s0) / (s1 - s0)


def con(p: Supuestos, **cambios):
    return replace(p, **cambios)


def a_dict(p: Supuestos):
    return asdict(p)
