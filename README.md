# Simulación de un plan de pensiones en AFP Integra, 2027–2067

Efecto de aportar y de dejar de aportar sobre la pensión.

Trabajo del curso **Formulación, Evaluación y Gestión de Proyectos**, Facultad de Ciencias Matemáticas, Universidad Nacional Mayor de San Marcos. Semestre 2026-I.

- **Autora:** Carla Viviana García Galarza
- **Docente:** Mg. Luis Javier Vásquez Serpa

## Descripción

Simulador de la cuenta individual en AFP Integra (Fondo 2) para una afiliada que empieza a aportar en 2027 con 24 años y aporta hasta 2067. Permite:

- Proyectar el fondo año por año y la pensión mensual por retiro programado hasta la edad de vida esperada.
- Medir la consecuencia de dejar de aportar (laguna previsional) al inicio, a mitad o al final de la vida laboral.
- Calcular el aporte voluntario mensual que recupera el fondo perdido por una laguna.

## Supuestos base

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

Acumulación (2027–2067):

$$S_t = S_{t-1}(1+r_n) + 12\cdot a\cdot W_t\cdot\delta_t,\qquad r_n=(1+r)(1-c)-1,\qquad W_t=W_0(1+g)^t$$

Desacumulación (desde 2068), en soles de 2027:

$$P_{\text{mensual}} = \frac{1}{12}\cdot F\cdot\frac{i}{1-(1+i)^{-n}}$$

## Ejecución local

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Estructura

- `app.py`: interfaz del simulador en Streamlit.
- `modelo.py`: funciones de cálculo (acumulación, desacumulación y aporte voluntario).
- `requirements.txt`: dependencias.
