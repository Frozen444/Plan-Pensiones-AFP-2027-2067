# Simulación de un plan de pensiones en AFP Integra, 2027–2067

Efecto de aportar y de dejar de aportar sobre la pensión.

Trabajo del curso **Formulación, Evaluación y Gestión de Proyectos**, Facultad de Ciencias Matemáticas, Universidad Nacional Mayor de San Marcos. Semestre 2026-I.

- **Autora:** Carla Viviana García Galarza
- **Docente:** Mg. Luis Javier Vásquez Serpa
- **Aplicación:** https://plan-pensiones-afp.streamlit.app/
- **Repositorio:** https://github.com/Frozen444/Plan-Pensiones-AFP-2027-2067

## Descripción

Simulador de mi cuenta individual en AFP Integra (Fondo 2): en el caso base empiezo a aportar en 2027 con 24 años y aporto hasta 2067. Permite:

- Ingresar sueldo, saldo, edad de inicio, edad de jubilación y edad de vida esperada.
- Definir el crecimiento del sueldo y aumentos periódicos por ascenso.
- Indicar los años sin aportar (laguna) y su momento: al inicio, a mitad o al final.
- Fijar la rentabilidad nominal, la comisión y la inflación, y calcular la tasa real con la fórmula de Fisher o con la diferencia simple.
- Cargar tres escenarios preconfigurados: básico, intermedio y optimista.
- Ver el fondo acumulado, la pensión mensual y anual, la comparativa entre escenarios y las acciones recomendadas.
- Exportar un reporte resumen en PDF y Excel, y la proyección año por año en CSV.

Se puede abrir un escenario directamente con `?escenario=basico`, `?escenario=intermedio` o `?escenario=optimista`.

## Escenarios preconfigurados

| | Básico | Intermedio | Optimista |
|---|---|---|---|
| Rentabilidad nominal / inflación | 5 % / 3 % | 7 % / 2 % | 9 % / 2 % |
| Crecimiento del sueldo | 2.5 % | 3 % | 3 % + 10 % cada 5 años |
| Años sin aportar | 10 (a mitad) | 0 | 0 |
| Fondo (S/ de 2027) | 52,328 | 173,030 | 353,273 |
| Pensión mensual (S/ de 2027) | 293 | 969 | 1,979 |

## Supuestos base (escenario intermedio)

| Parámetro | Valor | Fuente |
|---|---|---|
| Sueldo inicial | S/ 1,230 | RMV vigente, DS 015-2026-TR |
| Saldo inicial | S/ 380 | Estado de cuenta (aprox.) |
| Aporte obligatorio | 10 % | SPP |
| Comisión sobre saldo | 0.78 % anual | AFP Integra |
| Rentabilidad nominal Fondo 2 | 7 % anual | Supuesto prudente vs. histórico SBS |
| Crecimiento del sueldo | 3 % anual | 2 % inflación + 1 % real |
| Inflación | 2 % anual | Meta del BCRP |
| Rentabilidad real en jubilación | 3 % anual | Supuesto |
| Edad de vida esperada | 85 años | Supuesto editable |

## Modelo

Sueldo con crecimiento anual y ascensos (aumento $k$ cada $m$ años):

$$W_t = W_0(1+g)^t(1+k)^{\lfloor t/m\rfloor}$$

Acumulación:

$$S_t = S_{t-1}(1+r_n) + 12\cdot a\cdot W_t\cdot\delta_t,\qquad r_n=(1+r)(1-c)-1$$

Tasa real:

$$r_{\text{real}}=\frac{1+r_n}{1+\pi}-1\ \text{(Fisher)}\qquad r_{\text{real}}\approx r_n-\pi\ \text{(diferencia simple)}$$

Desacumulación, en soles de 2027:

$$P_{\text{mensual}} = \frac{1}{12}\cdot F\cdot\frac{i}{1-(1+i)^{-n}}$$

## Ejecución local

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Estructura

- `app.py`: interfaz del simulador en Streamlit.
- `modelo.py`: supuestos, escenarios y funciones de cálculo.
- `reporte.py`: exportación del reporte en PDF y Excel.
- `requirements.txt`: dependencias.
