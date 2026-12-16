"""Exportación del reporte resumen en PDF y Excel."""
import io
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from fpdf import FPDF

from modelo import ESCENARIOS, PENSION_MINIMA, resumen

LOGO = Path(__file__).parent / "logo_unmsm.png"
AZUL, MAGENTA, GRIS = (11, 31, 75), (224, 17, 95), (85, 98, 127)


def _s(x):
    return f"S/ {x:,.0f}"


def _pct(x):
    return f"{x * 100:.2f} %".replace(".00 %", " %")


def tabla_supuestos(p, nombre):
    lag = resumen(p)["laguna"]
    asc = f"{_pct(p.asc_pct)} cada {p.asc_cada} años" if p.asc_cada and p.asc_pct else "Sin ascensos"
    return [
        ("Escenario", nombre),
        ("Edad de inicio / jubilación / vida", f"{p.edad_ini} / {p.edad_jub} / {p.edad_vida} años"),
        ("Periodo de aportes", f"2027-{p.anio_fin} ({p.n_aporte} años)"),
        ("Sueldo inicial", _s(p.sueldo)),
        ("Saldo inicial", _s(p.saldo)),
        ("Crecimiento anual del sueldo", _pct(p.crec)),
        ("Aumentos por ascenso", asc),
        ("Años sin aportar (laguna)", f"{p.laguna} ({lag[0]}-{lag[1]})" if lag else "0"),
        ("Rentabilidad nominal Fondo 2", _pct(p.rent)),
        ("Comisión sobre saldo", _pct(p.comision)),
        ("Inflación anual", _pct(p.inflacion)),
        ("Tasa real neta", f"{_pct(resumen(p)['tasa_real'])} ({'Fisher' if p.metodo == 'fisher' else 'diferencia simple'})"),
        ("Rentabilidad real en jubilación", _pct(p.rent_jub)),
    ]


def tabla_resultados(r):
    filas = [
        ("Fondo acumulado (nominal)", _s(r["fondo_nominal"])),
        ("Fondo acumulado (S/ de 2027)", _s(r["fondo_real"])),
        ("Pensión mensual (S/ de 2027)", _s(r["pension"])),
        ("Pensión anual (S/ de 2027)", _s(r["pension_anual"])),
        ("Pensión mensual al jubilarse (nominal)", _s(r["pension_nominal_jub"])),
        ("Tasa de reemplazo", f"{r['reemplazo'] * 100:.0f} %"),
        ("Años con aporte", str(r["anios_aporte"])),
        ("Total cobrado al jubilarse (S/ 2027)", _s(r["total_cobrado"])),
    ]
    if r["pension"] < PENSION_MINIMA and r["anios_aporte"] >= 20:
        filas.append(("Pensión mínima Ley 32123", "Aplica: se completaría hasta S/ 600"))
    return filas


def tabla_escenarios():
    out = []
    for k, e in ESCENARIOS.items():
        r = resumen(e)
        out.append({"Escenario": k, "Fondo nominal": r["fondo_nominal"], "Fondo (S/ 2027)": r["fondo_real"],
                    "Pensión mensual": r["pension"], "Pensión anual": r["pension_anual"],
                    "Reemplazo": r["reemplazo"], "Años con aporte": r["anios_aporte"]})
    return pd.DataFrame(out)


def _grafico(r, saldo_ini):
    filas = [{"Año": 2026, "Saldo (S/ 2027)": saldo_ini}] + r["filas"] + r["consumo"]
    x = [f["Año"] for f in filas]
    y = [f["Saldo (S/ 2027)"] / 1000 for f in filas]
    fig, ax = plt.subplots(figsize=(7, 2.6), dpi=150)
    ax.fill_between(x, y, color="#c9d6f3")
    ax.plot(x, y, color="#2b59c3", lw=2)
    ax.axvline(r["filas"][-1]["Año"], color="#555", ls="--", lw=1)
    if r["laguna"]:
        ax.axvspan(r["laguna"][0] - 1, r["laguna"][1], color="#e0115f", alpha=0.10)
    ax.set_ylabel("Miles de S/ de 2027")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf


class _PDF(FPDF):
    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*GRIS)
        self.cell(0, 6, f"Simulación de un plan de pensiones AFP - UNMSM - Página {self.page_no()}", align="C")


def _tabla(pdf, filas, anchos):
    pdf.set_font("Helvetica", "", 9)
    for i, (a, b) in enumerate(filas):
        pdf.set_fill_color(238, 241, 247) if i % 2 == 0 else pdf.set_fill_color(255, 255, 255)
        pdf.cell(anchos[0], 6, a, fill=True)
        pdf.cell(anchos[1], 6, b, fill=True, align="R", new_x="LMARGIN", new_y="NEXT")


def _titulo(pdf, texto):
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(*AZUL)
    pdf.cell(0, 7, texto, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)


def reporte_pdf(p, nombre):
    r = resumen(p)
    pdf = _PDF(format="A4")
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    if LOGO.exists():
        pdf.image(str(LOGO), x=15, y=10, h=18)
    pdf.set_xy(37, 11)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(*AZUL)
    pdf.cell(0, 6, "Reporte de proyección de pensión AFP", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(37)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*GRIS)
    pdf.cell(0, 5, "Universidad Nacional Mayor de San Marcos - Formulación, Evaluación y Gestión de Proyectos",
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(37)
    pdf.cell(0, 5, f"Carla Viviana García Galarza - Semestre 2026-I - Generado el {date.today():%d/%m/%Y}",
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

    _titulo(pdf, f"Resultado principal - escenario {nombre}")
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*MAGENTA)
    pdf.multi_cell(0, 6, f"Pensión estimada: {_s(r['pension'])} mensuales ({_s(r['pension_anual'])} al año), "
                         f"con un fondo de {_s(r['fondo_real'])} en soles de 2027.", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    y0 = pdf.get_y() + 2
    pdf.set_y(y0)
    _titulo(pdf, "Supuestos")
    _tabla(pdf, tabla_supuestos(p, nombre), (55, 35))
    y1 = pdf.get_y()
    pdf.set_y(y0)
    pdf.set_left_margin(110)
    _titulo(pdf, "Resultados")
    _tabla(pdf, tabla_resultados(r), (58, 32))
    pdf.set_left_margin(10)
    pdf.set_y(max(y1, pdf.get_y()) + 2)

    _titulo(pdf, "Evolución del fondo (acumulación y consumo en la jubilación)")
    pdf.image(_grafico(r, p.saldo), x=12, w=186)

    _titulo(pdf, "Comparación de escenarios preconfigurados (S/ de 2027)")
    esc = tabla_escenarios()
    cab, anchos = ["Escenario", "Fondo", "Pensión mensual", "Pensión anual", "Reemplazo", "Años aporte"], \
        [34, 32, 32, 32, 26, 26]
    pdf.set_font("Helvetica", "B", 9)
    for c, w in zip(cab, anchos):
        pdf.cell(w, 6, c, border="B", align="C")
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for _, f in esc.iterrows():
        vals = [f["Escenario"], _s(f["Fondo (S/ 2027)"]), _s(f["Pensión mensual"]), _s(f["Pensión anual"]),
                f"{f['Reemplazo'] * 100:.0f} %", str(f["Años con aporte"])]
        for v, w in zip(vals, anchos):
            pdf.cell(w, 6, v, align="C")
        pdf.ln()

    pdf.add_page()
    _titulo(pdf, "Proyección año por año")
    cab = ["Año", "Edad", "Sueldo", "Aporte anual", "Rentab. neta", "Saldo nominal", "Saldo S/ 2027"]
    anchos = [18, 14, 28, 30, 30, 36, 34]
    pdf.set_font("Helvetica", "B", 8)
    for c, w in zip(cab, anchos):
        pdf.cell(w, 5, c, border="B", align="C")
    pdf.ln()
    pdf.set_font("Helvetica", "", 8)
    for f in r["filas"]:
        if not f["Aporta"]:
            pdf.set_text_color(*MAGENTA)
        vals = [str(f["Año"]), str(f["Edad"]), _s(f["Sueldo"]), _s(f["Aporte anual"]) if f["Aporta"] else "sin aporte",
                _s(f["Rentabilidad neta"]), _s(f["Saldo"]), _s(f["Saldo (S/ 2027)"])]
        for v, w in zip(vals, anchos):
            pdf.cell(w, 4.6, v, align="R")
        pdf.ln()
        pdf.set_text_color(0, 0, 0)
    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*GRIS)
    pdf.multi_cell(0, 4, "Modelo determinístico con rentabilidad constante. Pensión por retiro programado en soles de "
                         "2027. No incluye el aporte por consumo de la Ley 32123 ni el cálculo actuarial de la SBS.")
    return bytes(pdf.output())


def reporte_excel(p, nombre):
    r = resumen(p)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame(tabla_supuestos(p, nombre), columns=["Supuesto", "Valor"]).to_excel(
            xw, sheet_name="Resumen", index=False)
        pd.DataFrame(tabla_resultados(r), columns=["Resultado", "Valor"]).to_excel(
            xw, sheet_name="Resumen", index=False, startrow=len(tabla_supuestos(p, nombre)) + 2)
        tabla_escenarios().to_excel(xw, sheet_name="Escenarios", index=False)
        proy = pd.DataFrame(r["filas"])
        proy["Aporta"] = proy["Aporta"].map({True: "Sí", False: "No"})
        proy.to_excel(xw, sheet_name="Proyección", index=False)
        for ws in xw.book.worksheets:
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = max(14, max(len(str(c.value or "")) for c in col) + 2)
    return buf.getvalue()
