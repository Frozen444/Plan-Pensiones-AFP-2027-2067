from dataclasses import asdict
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modelo import (ANIO_INI, DESCRIPCION, ESCENARIOS, PENSION_MINIMA, Supuestos, con, rango_laguna,
                    resumen, tasa_real, voluntario_necesario)
from reporte import reporte_excel, reporte_pdf, tabla_escenarios

LOGO = Path(__file__).parent / "logo_unmsm.png"
st.set_page_config(page_title="Plan de pensiones AFP 2027–2067",
                   page_icon=str(LOGO) if LOGO.exists() else None, layout="wide")

AZUL, MAGENTA, AREA, LAGUNA = "#2b59c3", "#e0115f", "rgba(43,89,195,0.18)", "rgba(224,17,95,0.10)"
COLOR_ESC = {"Básico": "#9aa5bd", "Intermedio": AZUL, "Optimista": "#1f9d8b"}
MOMENTOS = {"Al inicio": "inicio", "A mitad": "mitad", "Al final": "final"}
METODOS = {"Fisher (exacta)": "fisher", "Diferencia simple": "simple"}


def soles(x):
    return f"S/ {x:,.0f}"


def miles(x):
    return f"S/ {x / 1000:,.0f} mil"


def pct(x, d=2):
    return f"{x * 100:.{d}f} %".replace(".00 %", " %")


def a_estado(p: Supuestos):
    """Convierte supuestos del modelo en valores de los controles (porcentajes en %)."""
    return {"sueldo": int(p.sueldo), "saldo": int(p.saldo), "edad_ini": p.edad_ini, "edad_jub": p.edad_jub,
            "edad_vida": p.edad_vida, "crec": p.crec * 100, "asc_cada": p.asc_cada, "asc_pct": p.asc_pct * 100,
            "laguna": p.laguna, "momento": next(k for k, v in MOMENTOS.items() if v == p.momento),
            "rent": p.rent * 100, "com": p.comision * 100, "inf": p.inflacion * 100,
            "metodo": next(k for k, v in METODOS.items() if v == p.metodo), "rj": p.rent_jub * 100}


def desde_estado(s):
    return Supuestos(sueldo=float(s.sueldo), saldo=float(s.saldo), edad_ini=s.edad_ini, edad_jub=s.edad_jub,
                     edad_vida=s.edad_vida, crec=s.crec / 100, asc_cada=s.asc_cada, asc_pct=s.asc_pct / 100,
                     laguna=s.laguna, momento=MOMENTOS[s.momento], rent=s.rent / 100, comision=s.com / 100,
                     inflacion=s.inf / 100, metodo=METODOS[s.metodo], rent_jub=s.rj / 100)


def huella(p: Supuestos):
    return {k: round(v, 6) if isinstance(v, float) else v for k, v in asdict(p).items()}


def escenario_actual(s):
    try:
        h = huella(desde_estado(s))
    except (AttributeError, KeyError):
        return "Personalizado"
    return next((k for k, e in ESCENARIOS.items() if huella(e) == h), "Personalizado")


def cargar(nombre):
    for k, v in a_estado(ESCENARIOS[nombre]).items():
        st.session_state[k] = v
    st.session_state.escenario = nombre


# Estado inicial: escenario indicado en la URL (?escenario=basico) o intermedio
if "escenario" not in st.session_state:
    q = st.query_params.get("escenario", "intermedio").lower()
    inicial = {"basico": "Básico", "básico": "Básico", "optimista": "Optimista"}.get(q, "Intermedio")
    cargar(inicial)

# ---------------- Encabezado ----------------
c_logo, c_tit = st.columns([1, 9], vertical_alignment="center")
if LOGO.exists():
    c_logo.image(str(LOGO), width=90)
c_tit.title("Simulación de un plan de pensiones en AFP Integra, 2027–2067")
c_tit.markdown("##### Efecto de aportar y de dejar de aportar sobre mi pensión")
st.caption("Carla Viviana García Galarza · Formulación, Evaluación y Gestión de Proyectos · "
           "Facultad de Ciencias Matemáticas, UNMSM · Docente: Mg. Luis Javier Vásquez Serpa · Semestre 2026-I")
st.write("Proyección de mi cuenta individual en AFP Integra (Fondo 2): en el caso base empiezo en 2027 con 24 años "
         "y aporto hasta 2067. Las variables del panel izquierdo permiten proyectar otros casos, elegir un "
         "escenario de referencia y exportar el reporte.")

# ---------------- Entradas ----------------
with st.sidebar:
    st.header("Escenario de referencia")
    actual = escenario_actual(st.session_state)
    for nombre in ESCENARIOS:
        st.button(nombre, on_click=cargar, args=(nombre,), width="stretch",
                  type="primary" if actual == nombre else "secondary")

    st.header("Datos personales")
    st.slider("Edad de inicio del cálculo", 18, 50, key="edad_ini")
    st.slider("Edad de jubilación", 55, 70, key="edad_jub")
    st.slider("Edad de vida esperada", 70, 100, key="edad_vida")
    st.number_input("Saldo actual en la AFP (S/)", min_value=0, step=10, key="saldo")

    st.header("Ingresos")
    st.slider("Remuneración mensual inicial (S/)", 1230, 10000, step=10, key="sueldo")
    st.slider("Crecimiento anual del sueldo (%)", 0.0, 6.0, step=0.5, key="crec")
    st.slider("Ascenso cada (años, 0 = sin ascensos)", 0, 10, key="asc_cada")
    st.slider("Aumento por ascenso (%)", 0.0, 30.0, step=1.0, key="asc_pct",
              disabled=st.session_state.asc_cada == 0)

    st.header("Aportes y lagunas")
    n_max = max(st.session_state.edad_jub - st.session_state.edad_ini - 1, 0)
    if st.session_state.laguna > n_max:
        st.session_state.laguna = n_max
    st.slider("Años sin aportar (laguna)", 0, max(n_max, 1), key="laguna", disabled=n_max == 0)
    st.radio("Momento de la laguna", list(MOMENTOS), horizontal=True, key="momento",
             disabled=st.session_state.laguna == 0)

    st.header("Tasas")
    st.slider("Rentabilidad nominal Fondo 2 (%)", 2.0, 12.0, step=0.5, key="rent")
    st.slider("Inflación anual (%)", 0.0, 6.0, step=0.5, key="inf")
    st.radio("Cálculo de la tasa real", list(METODOS), key="metodo", horizontal=True)
    with st.expander("Más supuestos"):
        st.slider("Comisión anual sobre saldo (%)", 0.0, 1.5, step=0.01, key="com")
        st.slider("Rentabilidad real en la jubilación (%)", 0.0, 6.0, step=0.5, key="rj")

ss = st.session_state
if ss.edad_jub <= ss.edad_ini:
    st.error("La edad de jubilación debe ser mayor que la edad de inicio.")
    st.stop()

p = desde_estado(ss)
nombre_esc = escenario_actual(ss)
A = resumen(p, laguna=None)
B = resumen(p)
laguna = B["laguna"]
vol = voluntario_necesario(p)
pos_txt = {"inicio": "al inicio", "mitad": "a mitad de carrera", "final": "al final"}[p.momento]

with st.sidebar:
    rn = (1 + p.rent) * (1 - p.comision) - 1
    st.info(f"**Escenario:** {nombre_esc}\n\n"
            f"Tasa nominal neta de comisión: {pct(rn)}\n\n"
            f"Tasa real ({'Fisher' if p.metodo == 'fisher' else 'diferencia simple'}): **{pct(tasa_real(p))}**\n\n"
            f"Periodo de aportes: 2027–{p.anio_fin} ({p.n_aporte} años)")

# ---------------- Resultados ----------------
if nombre_esc != "Personalizado":
    st.caption(f"Escenario {nombre_esc}: {DESCRIPCION[nombre_esc]}")
if laguna:
    st.subheader(f"Dejar de aportar {p.laguna} {'año' if p.laguna == 1 else 'años'} {pos_txt} "
                 f"reduciría mi pensión en {1 - B['pension'] / A['pension']:.0%}".replace("%", " %"))
else:
    st.subheader(f"Aportando los {p.n_aporte} años, mi pensión sería de {soles(B['pension'])} al mes")

k = st.columns(4)
k[0].metric("Fondo acumulado al jubilarme", miles(B["fondo_real"]), help="En soles de 2027")
k[1].metric("Pensión mensual estimada", soles(B["pension"]),
            delta=f"-{soles(A['pension'] - B['pension'])} por la laguna" if laguna else None,
            delta_color="normal")
k[2].metric("Pensión anual estimada", soles(B["pension_anual"]))
k[3].metric("Tasa de reemplazo", f"{B['reemplazo']:.0%}".replace("%", " %"))
k = st.columns(4)
k[0].metric("Fondo nominal", soles(B["fondo_nominal"]), help=f"En soles de {p.anio_fin}")
k[1].metric("Pensión nominal al jubilarme", soles(B["pension_nominal_jub"]), help=f"En soles de {p.anio_fin + 1}")
k[2].metric("Años con aporte", f"{B['anios_aporte']} de {p.n_aporte}")
k[3].metric(f"Total cobrado hasta los {p.edad_vida}", miles(B["total_cobrado"]))
if B["pension"] < PENSION_MINIMA and B["anios_aporte"] >= 20:
    st.info(f"La pensión calculada ({soles(B['pension'])}) es menor que la pensión mínima. Como tengo "
            f"{B['anios_aporte']} años de aporte (20 o más), la Ley 32123 la completaría hasta S/ 600.")
st.caption("Montos en soles de 2027 (descontada la inflación), salvo los indicados como nominales.")

inicio = [{"Año": ANIO_INI - 1, "Saldo (S/ 2027)": p.saldo}]
fig = go.Figure()
if laguna:
    fig.add_vrect(x0=laguna[0] - 1, x1=laguna[1], fillcolor=LAGUNA, line_width=0,
                  annotation_text="Años sin aportar", annotation_position="top left")
    sa = pd.DataFrame(inicio + A["filas"] + A["consumo"])
    fig.add_trace(go.Scatter(x=sa["Año"], y=sa["Saldo (S/ 2027)"], name="Sin laguna",
                             line=dict(color="#9aa5bd", width=2, dash="dot"),
                             hovertemplate="%{x}: S/ %{y:,.0f}<extra></extra>"))
sb = pd.DataFrame(inicio + B["filas"] + B["consumo"])
fig.add_trace(go.Scatter(x=sb["Año"], y=sb["Saldo (S/ 2027)"], name="Escenario proyectado",
                         line=dict(color=MAGENTA if laguna else AZUL, width=3), fill="tozeroy", fillcolor=AREA,
                         hovertemplate="%{x}: S/ %{y:,.0f}<extra></extra>"))
fig.add_vline(x=p.anio_fin, line_dash="dash", line_color="gray",
              annotation_text=f"Jubilación · {p.edad_jub} años", annotation_position="top right")
fig.update_layout(title="Evolución del fondo: acumulación y consumo en la jubilación",
                  yaxis_title="Fondo (S/ de 2027)", xaxis_title="Año", height=420,
                  legend=dict(orientation="h", y=-0.2), margin=dict(t=60, b=10, l=10, r=10),
                  yaxis=dict(tickformat=",.0f"))
st.plotly_chart(fig, width="stretch")

# ---------------- Comparativa de escenarios ----------------
st.subheader("Comparativa entre escenarios preconfigurados")
esc = tabla_escenarios()
c1, c2 = st.columns([3, 2])
with c1:
    vista = esc.drop(columns="Fondo nominal").rename(columns={"Fondo (S/ 2027)": "Fondo", "Años con aporte": "Años"})
    vista["Reemplazo"] = (vista["Reemplazo"] * 100).round(0)
    st.dataframe(vista, hide_index=True, width="stretch", column_config={
        **{c: st.column_config.NumberColumn(format="S/ %,.0f") for c in ["Fondo", "Pensión mensual", "Pensión anual"]},
        "Reemplazo": st.column_config.NumberColumn(format="%d %%")})
    for nombre, texto in DESCRIPCION.items():
        st.caption(f"**{nombre}:** {texto}")
with c2:
    fe = go.Figure(go.Bar(x=esc["Escenario"], y=esc["Pensión mensual"],
                          marker_color=[COLOR_ESC[e] for e in esc["Escenario"]],
                          text=[soles(v) for v in esc["Pensión mensual"]], textposition="outside"))
    fe.add_hline(y=PENSION_MINIMA, line_dash="dash", line_color="gray",
                 annotation_text="Pensión mínima S/ 600", annotation_position="top left")
    fe.update_layout(title="Pensión mensual (S/ de 2027)", height=330, margin=dict(t=50, b=10, l=10, r=10),
                     yaxis=dict(range=[0, esc["Pensión mensual"].max() * 1.2]))
    st.plotly_chart(fe, width="stretch")

# ---------------- Lagunas y acciones ----------------
col1, col2 = st.columns(2)
L = p.laguna or min(10, p.n_aporte - 1)
with col1:
    st.subheader(f"¿En qué momento afecta más una laguna de {L} años?")
    nombres = ["Sin laguna", "Al inicio", "A mitad", "Al final"]
    vals = [A["pension"]] + [resumen(con(p, laguna=L, momento=m))["pension"] for m in ("inicio", "mitad", "final")]
    colores = [AZUL] + [MAGENTA if laguna and m == p.momento else "#9aa5bd" for m in ("inicio", "mitad", "final")]
    fb = go.Figure(go.Bar(x=vals, y=nombres, orientation="h", marker_color=colores,
                          text=[soles(v) for v in vals], textposition="outside"))
    fb.add_vline(x=PENSION_MINIMA, line_dash="dash", line_color="gray",
                 annotation_text="Pensión mínima S/ 600", annotation_position="top")
    fb.update_layout(height=320, yaxis=dict(autorange="reversed"), xaxis_title="Pensión mensual (S/ de 2027)",
                     xaxis=dict(range=[0, max(vals + [PENSION_MINIMA]) * 1.25]), margin=dict(t=30, b=10, l=10, r=10))
    st.plotly_chart(fb, width="stretch")
    st.caption("La pensión mínima de S/ 600 (Ley 32123) exige al menos 20 años de aportes.")

with col2:
    st.subheader("Consecuencias y acciones")
    acts = [f"**Aportando los {p.n_aporte} años** mi fondo llega a {soles(A['fondo_nominal'])} en {p.anio_fin} "
            f"({miles(A['fondo_real'])} en soles de 2027). Mis aportes y el saldo inicial suman "
            f"{soles(A['aportes'])}; el {1 - A['aportes'] / A['fondo_nominal']:.0%} restante es rentabilidad compuesta."]
    if laguna:
        acts.append(f"**Consecuencia:** con {p.laguna} años sin aportar {pos_txt} recibiría {soles(B['pension'])} "
                    f"en vez de {soles(A['pension'])}, es decir {soles((A['pension'] - B['pension']) * 12 * B['n'])} "
                    "menos en toda mi jubilación.")
        acts.append("**El momento importa:** una laguna al inicio cuesta más porque esos aportes habrían rentado "
                    "durante más años. Cuidar mis primeros años de aporte es la decisión de mayor impacto.")
        acts.append(f"**Acción:** un aporte voluntario de {soles(vol)} al mes en los años con trabajo recupera el "
                    "fondo perdido.")
    else:
        acts.append("**Acción:** mantener los aportes todos los años. El control de años sin aportar muestra "
                    "cuánto costaría una laguna y cómo recuperarla.")
    if B["anios_aporte"] < 20:
        n = B["anios_aporte"]
        prop = ("solo a la pensión proporcional de S/ 400" if n >= 15 else
                "solo a la pensión proporcional de S/ 300" if n >= 10 else "a ninguna pensión garantizada")
        acts.append(f"**Alerta:** con {n} años de aporte no alcanzaría los 20 que exige la pensión mínima "
                    f"de S/ 600; tendría derecho {prop}.")
    if p.asc_cada and p.asc_pct:
        sin_asc = resumen(con(p, asc_cada=0, asc_pct=0.0))["pension"]
        acts.append(f"**Ascensos:** un aumento de {pct(p.asc_pct, 0)} cada {p.asc_cada} años eleva mi pensión de "
                    f"{soles(sin_asc)} a {soles(B['pension'])}.")
    acts.append(f"**Rentabilidad:** es el supuesto más sensible; con 5 % la pensión sería "
                f"{soles(resumen(con(p, rent=0.05))['pension'])} y con 9 %, "
                f"{soles(resumen(con(p, rent=0.09))['pension'])}. Conviene revisar periódicamente el desempeño y "
                "la comisión de la AFP.")
    st.markdown("\n".join(f"- {a}".replace("%", " %").replace("  %", " %") for a in acts))

# ---------------- Exportar ----------------
st.subheader("Exportar reporte")
st.write(f"Reporte resumen del escenario **{nombre_esc}**: supuestos, fondo acumulado, pensión mensual y anual, "
         "comparativa de escenarios y proyección año por año.")
archivo = f"reporte_afp_{nombre_esc.lower().replace('á', 'a')}"
e1, e2, e3 = st.columns(3)
e1.download_button("Descargar reporte PDF", reporte_pdf(p, nombre_esc), file_name=f"{archivo}.pdf",
                   mime="application/pdf", type="primary", width="stretch")
e2.download_button("Descargar reporte Excel", reporte_excel(p, nombre_esc), file_name=f"{archivo}.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
tabla = pd.DataFrame(B["filas"]).drop(columns="Aporta")
e3.download_button("Descargar proyección CSV", tabla.to_csv(index=False).encode("utf-8-sig"),
                   file_name=f"{archivo}.csv", mime="text/csv", width="stretch")

with st.expander("Tabla año por año del escenario proyectado"):
    st.dataframe(tabla, hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="S/ %,.0f")
                                for c in ["Sueldo", "Aporte anual", "Rentabilidad neta", "Saldo", "Saldo (S/ 2027)"]}
                 | {"Año": st.column_config.NumberColumn(format="%d")})

# ---------------- Metodología ----------------
st.subheader("Metodología")
st.markdown("**Remuneración.** El sueldo crece cada año a la tasa $g$ y, si hay ascensos, aumenta $k$ cada $m$ años:")
st.latex(r"W_t = W_0\,(1+g)^{t}\,(1+k)^{\lfloor t/m \rfloor}")
st.markdown("**Acumulación.** Cada año el saldo crece con la rentabilidad neta de comisión y recibe los aportes:")
st.latex(r"S_t = S_{t-1}\,(1+r_n) + 12\cdot a\cdot W_t\cdot \delta_t,\qquad r_n=(1+r)(1-c)-1")
st.markdown(r"donde $a=0.10$ es la tasa de aporte, $c$ la comisión sobre saldo, $r$ la rentabilidad nominal del "
            r"Fondo 2 y $\delta_t=0$ en los años de laguna (1 en los demás).")
st.markdown(r"**Tasa real.** La tasa real descuenta la inflación $\pi$. Por defecto se usa la fórmula exacta de "
            r"Fisher; también puede elegirse la diferencia simple:")
st.latex(r"r_{\text{real}}=\frac{1+r_n}{1+\pi}-1 \quad\text{(Fisher)}\qquad\qquad r_{\text{real}}\approx r_n-\pi"
         r"\quad\text{(diferencia simple)}")
st.markdown(r"El fondo en soles de 2027 se acumula con la tasa real: "
            r"$R_t = R_{t-1}(1+r_{\text{real}}) + A_t/(1+\pi)^{t}$.")
st.markdown("**Desacumulación.** El fondo real $F$ se reparte como retiro programado hasta la edad de vida esperada:")
st.latex(r"P_{\text{mensual}} = \frac{1}{12}\cdot F\cdot\frac{i}{1-(1+i)^{-n}}")
st.markdown(r"con $i$ la rentabilidad real en la jubilación y $n = \text{edad de vida} - \text{edad de jubilación}$.")
st.markdown("**Aporte voluntario de recuperación.** Monto mensual adicional, indexado al sueldo, que en los años "
            "con aporte iguala el fondo del escenario sin laguna.")
st.markdown("**Límites.** Modelo determinístico con rentabilidad constante; no incluye el aporte por consumo de "
            "la Ley 32123, la prima de seguro (1.37 %, cubre invalidez y sobrevivencia, no va al fondo) ni el "
            "cálculo actuarial exacto de la SBS.")
st.caption("Fuentes: Ley 32123 y DS 189-2025-EF (pensión mínima, 240 aportes); DS 015-2026-TR (RMV S/ 1,230); "
           "SBS, comisiones del SPP y rentabilidad histórica del Fondo 2 (10.36 % nominal en 32 años, a agosto "
           "2025); BCRP, meta de inflación 2 %.")
