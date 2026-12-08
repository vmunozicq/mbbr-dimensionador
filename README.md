# Dimensionador MBBR para campamentos + verificador DS 90 / DS 609 / DS 46

> Dimensiona una planta compacta MBBR para un campamento a partir de su población y dice qué norma de descarga cumple el efluente, y con cuánta holgura.

[![CI](https://github.com/vmunozicq/mbbr-dimensionador/actions/workflows/ci.yml/badge.svg)](https://github.com/vmunozicq/mbbr-dimensionador/actions/workflows/ci.yml)
[![Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://mbbr-dimensionador.streamlit.app)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-green.svg)](LICENSE)

![Dimensionamiento](docs/img/dimensionamiento.png)

**English summary.** Streamlit tool that sizes a Moving Bed Biofilm Reactor for a work camp from population (or flow and BOD), estimates aeration air corrected for altitude and sludge production, and checks the effluent against Chilean discharge standards DS 90, DS 609 and DS 46 (limits transcribed from the official text and cited). An SPC module adds I-MR control charts and Cpk against the regulatory limit on clearly labeled synthetic data. The sizing reproduces published worked examples within 0.5 %; 61 pytest tests.

> Proyecto personal de portafolio. No es un sistema implementado en una empresa ni usa datos de ninguna planta real.

---

## 1. Problema

Un campamento minero o de construcción necesita una planta compacta de aguas servidas que cumpla la norma de descarga que le corresponde: a un río, al alcantarillado o infiltrando al acuífero. El primer dimensionamiento suele hacerse en planillas que no muestran qué supuesto pesa más ni qué norma se rompe primero. Esta herramienta entrega el volumen del reactor, el área de carrier, el aire y los lodos, y verifica el efluente contra tres normas chilenas y con control estadístico.

**Tres resultados que la herramienta deja a la vista:**

- **Nitrificar no basta para infiltrar.** El NKT del efluente cumple el DS 46, pero el nitrato producido (~47 mg/L) supera el límite de N-nitrato + N-nitrito (10 mg/L). Sin etapa anóxica no se puede infiltrar en un acuífero de vulnerabilidad media.
- **La DBO5 que falla es la de los sólidos.** La DBO soluble que deja el reactor es baja; lo que acerca el efluente al límite de 35 mg/L del DS 90 es la DBO de los SST que escapan del sedimentador.
- **Cumplir en promedio no es ser capaz.** Con un efluente de ~31 mg/L contra un límite de 35 mg/L, el Cpk queda muy por debajo de 1,33.

## 2. Modelo

Dimensionamiento por tasa de carga superficial (SALR), como en Ødegaard (1999, 2006) y Metcalf & Eddy (2014, cap. 9).

| Variable | Ecuación | Fuente |
|---|---|---|
| Área de biopelícula | A = Q·S₀ / SALR | Ødegaard 1999 |
| Volumen de carrier y estanque | V_c = A / a_ss ; V = V_c / f | Bengtson, CED C04-045 |
| Eficiencia de DBO | SARR/SALR = 0,975 − 0,007·SALR | Ajuste de Bengtson sobre Ødegaard 1999 |
| Nitrificación a 15 °C | SARR = mín[3,3·N/(2,2 + N); 0,88·OD/3] | M&E 2014, ec. 9-48 y fig. 9-25 |
| Corrección por temperatura | SARR_T = SARR₁₅·θ^(T−15), θ = 1,058 o 1,098 | Salvetti et al. 2006 |
| Oxígeno | AOTR = Q·ΔDBO/0,68 − 1,42·Px + 4,57·Q·N_nitrif | M&E 2014 |
| Aire | SOTR = AOTR / [α·(β·C̄s,T,H − C)/C̄s,20·1,024^(T−20)] | M&E 2014, ec. 5-54 y 5-55 |
| Saturación de O2 | Benson y Krause (1984) | Standard Methods 4500-O |
| Capacidad | Cpk = (USL − x̄) / 3σ, σ = MR̄/1,128 | Montgomery |

Verificación normativa contra DS 90 (tablas 1 y 4), DS 609 (tabla 4) y DS 46 (tablas 1 y 2), con la regla de excedencias mensuales común a las tres normas. El desarrollo completo, con unidades y la justificación de cada término, está en [`docs/modelo.md`](docs/modelo.md).

## 3. Supuestos y límites

- Cada supuesto numérico tiene un código [S1] a [S27], visible en la app y en el código. La tabla con fuente y estado está en [`docs/modelo.md`](docs/modelo.md#9-supuestos); los marcados con ⚠ aún no tienen fuente citada.
- No dimensiona pretratamiento, sedimentador, desnitrificación ni remoción de fósforo. El caudal de aire es el de proceso: el mínimo de mezcla lo fija el proveedor del carrier.
- La producción de lodos no incluye los sólidos inertes del afluente: es un mínimo.
- Parámetros que el modelo no calcula (pH, temperatura, aceites y grasas, metales) aparecen como *No evaluado*, no como cumplidos.
- Los límites normativos se transcribieron de copias del texto de LeyChile ([`SOURCES.md`](SOURCES.md)). La norma de emisión de RILES está en revisión: confirma la versión vigente antes de usar los resultados.
- Datos: entradas ilustrativas y series de efluente **sintéticas**. Ningún dato proviene de una planta real.

## 4. Validación

El código reproduce los ejemplos resueltos de Bengtson, *Biological Wastewater Treatment II – MBBR Processes* (curso CED C04-045), que siguen a Ødegaard y Metcalf & Eddy:

| Variable | Referencia | Este código | Diferencia |
|---|---|---|---|
| Ej. 1, área de carrier (1,5 MGD, 175 mg/L, SALR 7,5) | 132.403 m² | 132.489 m² | +0,07 % (conversión de unidades de EE. UU.) |
| Ej. 1, volumen del estanque | 551,7 m³ | 552,0 m³ | +0,06 % |
| Ej. 1, TRH medio | 118 min | 117,6 min | −0,3 % |
| Ej. 2, DBO5 del efluente | 13 mg/L | 13,1 mg/L | redondeo |
| Ej. 3, área de la etapa 1 (SALR 25) | 39.721 m² | 39.747 m² | +0,07 % |
| Ej. 5, tasa de nitrificación a 7,2 °C | 0,65 g/m²·d | 0,57 g/m²·d | La ecuación que declara la propia fuente da 0,57; se usa el valor conservador |
| OD de saturación a 20 °C | 9,092 mg/L (Standard Methods) | 9,092 mg/L | < 0,005 mg/L |

Además hay casos calculados a mano para la aireación y la carta I-MR, y 16 límites normativos fijados en tests para que un error al editar un CSV no pase inadvertido. Los tests de validación están en [`tests/test_validacion.py`](tests/test_validacion.py).

## 5. Demo

- App en línea: https://mbbr-dimensionador.streamlit.app
- Ingresa la población del campamento y la temperatura mínima del agua. Mira el volumen y el aire en la pestaña 1, qué norma falla en la 2 y el Cpk del efluente en la 3. Todo se exporta a Excel desde la barra lateral.

| Verificación normativa | Control estadístico |
|---|---|
| ![Normativa](docs/img/normativa.png) | ![SPC](docs/img/spc.png) |

### Ejecutar en local

```bash
git clone https://github.com/vmunozicq/mbbr-dimensionador.git
cd mbbr-dimensionador
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pytest
streamlit run app/streamlit_app.py
```

## 6. Estructura

```
src/mbbr/         núcleo de cálculo: diseno, oxigeno, normativa, spc, informe (sin Streamlit)
app/              interfaz Streamlit
tests/            pytest: test_validacion.py (ejemplos publicados) + unidades
data/raw/normas/  límites de cada tabla normativa (CSV con source_id, ver SOURCES.md)
docs/             modelo.md (ecuaciones, supuestos, validación) y capturas
```

## 7. Hecho con Claude Code

Yo definí el modelo: supuestos, ecuaciones y casos de validación ([`docs/modelo.md`](docs/modelo.md)). [Claude Code](https://claude.com/claude-code) escribió el código, los tests y la interfaz a partir de ese documento, y yo revisé cada ecuación contra la bibliografía citada.

## Licencia y cita

Código bajo licencia [MIT](LICENSE). Los límites normativos son texto legal chileno; la bibliografía se cita, no se reproduce (ver [`SOURCES.md`](SOURCES.md)).

Proyecto personal de Vicente Muñoz, Ingeniero Civil Químico. [LinkedIn](https://www.linkedin.com/in/vicente-mu%C3%B1oz-748aa2230) · [Otros proyectos](https://github.com/vmunozicq)
