from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modelo import (ANIO_FIN, ANIO_INI, EDAD_JUB, N_ANIOS, PENSION_MINIMA, Supuestos,
                    pension_con, rango_laguna, resumen, voluntario_necesario)

LOGO = Path(__file__).parent / "logo_unmsm.png"
st.set_page_config(page_title="Plan de pensiones AFP 2027–2067",
                   page_icon=str(LOGO) if LOGO.exists() else None, layout="wide")

AZUL, MAGENTA, AREA, LAGUNA = "#2b59c3", "#e0115f", "rgba(43,89,195,0.18)", "rgba(224,17,95,0.10)"
BASE = {"sueldo": 1230, "saldo": 380, "rent": 7.0, "lag": 10, "momento": "Al inicio", "vida": 85,
        "crec": 3.0, "com": 0.78, "inf": 2.0, "rj": 3.0}
MOMENTOS = {"Al inicio": "inicio", "A mitad": "mitad", "Al final": "final"}


def soles(x):
    return f"S/ {x:,.0f}"


def miles(x):
    return f"S/ {x / 1000:,.0f} mil"


def restablecer():
    for k, v in BASE.items():
        st.session_state[k] = v


for k, v in BASE.items():
    st.session_state.setdefault(k, v)

# ---------------- Encabezado ----------------
c_logo, c_tit = st.columns([1, 9], vertical_alignment="center")
if LOGO.exists():
    c_logo.image(str(LOGO), width=90)
c_tit.title("Simulación de un plan de pensiones en AFP Integra, 2027–2067")
c_tit.markdown("##### Efecto de aportar y de dejar de aportar sobre mi pensión")
st.caption("Carla Viviana García Galarza · Formulación, Evaluación y Gestión de Proyectos · "
           "Facultad de Ciencias Matemáticas, UNMSM · Docente: Mg. Luis Javier Vásquez Serpa · Semestre 2026-I")
st.write("Proyección de mi cuenta individual en AFP Integra (Fondo 2): empiezo en 2027 con 24 años y aporto "
         "hasta 2067. Comparo aportar todos los años con dejar de aportar un periodo (laguna previsional) "
         "y estimo cuánto cobraría hasta la edad que espero vivir.")

# ---------------- Supuestos ----------------
with st.sidebar:
    st.header("Supuestos")
    st.slider("Sueldo mensual 2027 (S/)", 1230, 8000, step=10, key="sueldo")
    st.number_input("Saldo actual en la AFP (S/)", min_value=0, step=10, key="saldo")
    st.slider("Rentabilidad nominal Fondo 2 (%)", 3.0, 11.0, step=0.5, key="rent")
    st.slider("Años sin aportar (laguna)", 0, 25, key="lag")
    st.radio("Momento de la laguna", list(MOMENTOS), horizontal=True, key="momento",
             disabled=st.session_state.lag == 0)
    st.slider("Edad de vida esperada", 70, 100, key="vida")
    with st.expander("Más supuestos"):
        st.slider("Crecimiento anual del sueldo (%)", 0.0, 6.0, step=0.5, key="crec")
        st.slider("Comisión anual sobre saldo (%)", 0.0, 1.5, step=0.01, key="com")
        st.slider("Inflación anual (%)", 0.0, 5.0, step=0.5, key="inf")
        st.slider("Rentabilidad real en la jubilación (%)", 0.0, 6.0, step=0.5, key="rj")
    st.button("Restablecer valores base", on_click=restablecer, width="stretch")
    st.caption("Valores base: RMV vigente S/ 1,230, saldo S/ 380, Integra 0.78 %, Fondo 2 al 7 %, inflación 2 %.")

ss = st.session_state
p = Supuestos(sueldo=ss.sueldo, saldo=ss.saldo, rent=ss.rent / 100, comision=ss.com / 100,
              crec=ss.crec / 100, inflacion=ss.inf / 100, rent_jub=ss.rj / 100, edad_vida=ss.vida)
momento = MOMENTOS[ss.momento]
laguna = rango_laguna(ss.lag, momento)
A = resumen(p)
B = resumen(p, laguna)
vol = voluntario_necesario(p, laguna) if laguna else 0.0
pos_txt = {"inicio": "al inicio", "mitad": "a mitad de carrera", "final": "al final"}[momento]

# ---------------- Resultados ----------------
if laguna:
    perdida = 1 - B["pension"] / A["pension"]
    st.subheader(f"Dejar de aportar {ss.lag} {'año' if ss.lag == 1 else 'años'} {pos_txt} "
                 f"reduciría mi pensión en {perdida:.0%}".replace("%", " %"))
else:
    st.subheader(f"Aportando los {N_ANIOS} años, mi pensión sería de {soles(A['pension'])} al mes")

k = st.columns(3)
k[0].metric("Pensión mensual aportando siempre", soles(A["pension"]))
if laguna:
    k[1].metric(f"Pensión con {ss.lag} años de laguna", soles(B["pension"]),
                delta=f"-{soles(A['pension'] - B['pension'])} al mes", delta_color="normal")
else:
    k[1].metric("Años de aporte", f"{N_ANIOS} de {N_ANIOS}")
k[2].metric("Fondo a los 65 años (aportando siempre)", miles(A["fondo_real"]))
k = st.columns(3)
k[0].metric(f"Total que cobraría hasta los {ss.vida}", miles(A["pension"] * 12 * A["n"]))
if laguna:
    k[1].metric("Aporte voluntario para recuperar", f"{soles(vol)}/mes")
    k[2].metric("Años de aporte con laguna", f"{B['anios_aporte']} de {N_ANIOS}")
else:
    k[1].metric("Tasa de reemplazo", f"{A['reemplazo']:.0%}".replace("%", " %"))
    k[2].metric("Pensión en soles de 2068", soles(A["pension_2068"]))
st.caption("Montos en soles de 2027 (descontada la inflación), salvo que se indique otra cosa.")

# Gráfico: evolución del fondo
inicio = [{"Año": ANIO_INI - 1, "Saldo (S/ 2027)": p.saldo}]
serie_a = pd.DataFrame(inicio + A["filas"] + A["consumo"])
serie_b = pd.DataFrame(inicio + B["filas"] + B["consumo"])
fig = go.Figure()
if laguna:
    fig.add_vrect(x0=laguna[0] - 1, x1=laguna[1], fillcolor=LAGUNA, line_width=0,
                  annotation_text="Años sin aportar", annotation_position="top left")
fig.add_trace(go.Scatter(x=serie_a["Año"], y=serie_a["Saldo (S/ 2027)"], name="Aporta todos los años",
                         line=dict(color=AZUL, width=3), fill="tozeroy", fillcolor=AREA,
                         hovertemplate="%{x}: S/ %{y:,.0f}<extra></extra>"))
if laguna:
    fig.add_trace(go.Scatter(x=serie_b["Año"], y=serie_b["Saldo (S/ 2027)"], name="Con laguna",
                             line=dict(color=MAGENTA, width=3),
                             hovertemplate="%{x}: S/ %{y:,.0f}<extra></extra>"))
fig.add_vline(x=ANIO_FIN, line_dash="dash", line_color="gray",
              annotation_text=f"Jubilación · {EDAD_JUB} años", annotation_position="top right")
fig.update_layout(title="Evolución del fondo: acumulación hasta 2067 y consumo en la jubilación",
                  yaxis_title="Fondo (S/ de 2027)", xaxis_title="Año", height=430,
                  legend=dict(orientation="h", y=-0.2), margin=dict(t=60, b=10, l=10, r=10),
                  yaxis=dict(tickformat=",.0f"))
st.plotly_chart(fig, width="stretch")

# ---------------- Comparación y acciones ----------------
col1, col2 = st.columns(2)
L = ss.lag or 10
with col1:
    st.subheader(f"¿En qué momento afecta más una laguna de {L} años?")
    nombres = ["Sin laguna", "Al inicio", "A mitad", "Al final"]
    vals = [A["pension"]] + [resumen(p, rango_laguna(L, m))["pension"] for m in ("inicio", "mitad", "final")]
    colores = [AZUL] + [MAGENTA if laguna and m == momento else "#9aa5bd" for m in ("inicio", "mitad", "final")]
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
    acts = [f"**Aportando los {N_ANIOS} años** mi fondo llega a {soles(A['fondo_nominal'])} en 2067 "
            f"({miles(A['fondo_real'])} en soles de 2027). Mis aportes y el saldo inicial suman "
            f"{soles(A['aportes'])}; el {1 - A['aportes'] / A['fondo_nominal']:.0%} restante es rentabilidad compuesta."]
    if laguna:
        acts.append(f"**Consecuencia:** con {ss.lag} años sin aportar {pos_txt} recibiría {soles(B['pension'])} "
                    f"en vez de {soles(A['pension'])}, es decir "
                    f"{soles((A['pension'] - B['pension']) * 12 * A['n'])} menos en toda mi jubilación.")
        acts.append("**El momento importa:** una laguna al inicio cuesta más porque esos aportes habrían rentado "
                    "más de 30 años. Cuidar mis primeros años de aporte es la decisión de mayor impacto.")
        acts.append(f"**Acción:** un aporte voluntario de {soles(vol)} al mes en los años con trabajo "
                    "recupera el fondo perdido.")
        if B["anios_aporte"] < 20:
            n = B["anios_aporte"]
            prop = ("solo a la pensión proporcional de S/ 400" if n >= 15 else
                    "solo a la pensión proporcional de S/ 300" if n >= 10 else "a ninguna pensión garantizada")
            acts.append(f"**Alerta:** con {n} años de aporte no alcanzaría los 20 que exige la pensión mínima "
                        f"de S/ 600; tendría derecho {prop}.")
    else:
        acts.append("**Acción:** mantener los aportes todos los años. El control de años sin aportar muestra "
                    "cuánto costaría una laguna y cómo recuperarla.")
    acts.append(f"**Rentabilidad:** es el supuesto más sensible; con 5 % la pensión sería "
                f"{soles(pension_con(p, rent=0.05))} y con 9 %, {soles(pension_con(p, rent=0.09))}. "
                "Conviene revisar periódicamente el desempeño y la comisión de la AFP.")
    st.markdown("\n".join(f"- {a}".replace("%", " %").replace("  %", " %") for a in acts))

# ---------------- Tabla ----------------
with st.expander("Tabla año por año del escenario elegido"):
    tabla = pd.DataFrame(B["filas"])
    tabla["Aporte anual"] = tabla.apply(lambda r: r["Aporte anual"] if r["Aporta"] else 0.0, axis=1)
    tabla = tabla.drop(columns="Aporta")
    st.dataframe(tabla, hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="S/ %,.0f")
                                for c in ["Sueldo", "Aporte anual", "Rentabilidad neta", "Saldo", "Saldo (S/ 2027)"]}
                 | {"Año": st.column_config.NumberColumn(format="%d")})
    st.download_button("Descargar tabla (CSV)", tabla.to_csv(index=False).encode("utf-8-sig"),
                       file_name="simulacion_afp.csv", mime="text/csv")

# ---------------- Metodología ----------------
st.subheader("Metodología")
st.markdown("**Acumulación (2027–2067).** Cada año el saldo crece con la rentabilidad neta de comisión "
            "y recibe los aportes:")
st.latex(r"S_t = S_{t-1}\,(1+r_n) + 12\cdot a\cdot W_t\cdot \delta_t")
st.latex(r"r_n=(1+r)(1-c)-1,\qquad W_t=W_0(1+g)^{t}")
st.markdown(r"donde $a=0.10$ es la tasa de aporte, $c$ la comisión sobre saldo, $r$ la rentabilidad nominal "
            r"del Fondo 2, $g$ el crecimiento del sueldo y $\delta_t=0$ en los años de laguna (1 en los demás). "
            r"En la laguna el aporte es cero, pero el saldo sigue rentando. El saldo final se expresa en soles "
            r"de 2027 dividiéndolo entre $(1+\pi)^{41}$.")
st.markdown("**Desacumulación (desde 2068).** El fondo real $F$ se reparte como retiro programado hasta la "
            "edad de vida esperada:")
st.latex(r"P_{\text{mensual}} = \frac{1}{12}\cdot F\cdot\frac{i}{1-(1+i)^{-n}}")
st.markdown(r"con $i$ la rentabilidad real en la jubilación y $n = \text{edad de vida} - 65$ "
            "(20 años en el escenario base).")
st.markdown("**Aporte voluntario de recuperación.** Monto mensual adicional, indexado al sueldo, que en los años "
            "con aporte iguala el fondo del escenario sin laguna. Como el fondo es lineal en el aporte, se "
            "resuelve de forma directa.")
st.markdown("**Límites.** Modelo determinístico con rentabilidad constante; no incluye el aporte por consumo de "
            "la Ley 32123, la prima de seguro (1.37 %, cubre invalidez y sobrevivencia, no va al fondo) ni el "
            "cálculo actuarial exacto de la SBS.")
st.caption("Fuentes: Ley 32123 y DS 189-2025-EF (pensión mínima, 240 aportes); DS 015-2026-TR (RMV S/ 1,230); "
           "SBS, comisiones del SPP y rentabilidad histórica del Fondo 2 (10.36 % nominal en 32 años, a agosto "
           "2025); BCRP, meta de inflación 2 %.")
