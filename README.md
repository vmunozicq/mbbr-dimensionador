# Dimensionador MBBR para campamentos + verificador DS 90 / DS 609 / DS 46

> Proyecto personal de portafolio. No es un sistema implementado en una empresa ni usa datos de ninguna planta real.

**Problema.** Un campamento minero o de construcción necesita una planta compacta de aguas servidas que cumpla la norma de descarga que le aplica. El primer dimensionamiento suele hacerse en planillas que no dicen qué supuesto pesa más ni qué norma se rompe primero. Esta herramienta toma la población del campamento y entrega el volumen del reactor MBBR, el área de carrier, el aire, los lodos, el cumplimiento frente a tres normas chilenas y el control estadístico del efluente.

*English summary: Streamlit tool that sizes a Moving Bed Biofilm Reactor for a work camp from population or flow and BOD, estimates air and sludge, checks the effluent against Chilean discharge standards (DS 90, DS 609, DS 46, limits transcribed from the official text and cited), and adds an SPC module (I-MR charts, Cpk) on labeled synthetic effluent data. Validated against published worked examples; 61 pytest tests.*

![Dimensionamiento](docs/img/dimensionamiento.png)

## Qué hace

1. **Dimensionamiento** por tasa de carga superficial (SALR): etapa de DBO5 y etapa opcional de nitrificación, con área de biopelícula, volumen de carrier y de estanque, tiempo de retención medio y en punta.
2. **Aire** con corrección por temperatura, α, β, profundidad del difusor y **altitud** (relevante en faenas en altura: a 3.000 m la presión cae ~30 %).
3. **Lodos y alcalinidad**: producción de lodo, volumen de purga y dosis de alcalinidad si la nitrificación la consume.
4. **Verificación normativa** contra DS 90 (tablas 1 y 4), DS 609 (tabla 4) y DS 46 (tablas 1 y 2). Lo que el modelo no estima queda como *No evaluado*; no se da por cumplido.
5. **Control estadístico**: carta I-MR con reglas de Western Electric, Cpk y Ppk contra el límite normativo, prueba de normalidad y evaluación mensual con la regla de excedencias de las normas. Los datos son sintéticos y están rotulados.
6. **Exportación a Excel** de todos los resultados.

## Tres resultados que la herramienta deja a la vista

- **Nitrificar no basta para infiltrar.** Con nitrificación, el NKT del efluente cumple el DS 46, pero el nitrato producido (~47 mg/L) supera el límite de N-nitrato + N-nitrito (10 mg/L). Sin una etapa anóxica no se puede infiltrar en un acuífero de vulnerabilidad media.
- **La DBO5 que falla es la de los sólidos.** La DBO soluble que deja el reactor es baja; lo que acerca el efluente al límite de 35 mg/L del DS 90 es la DBO de los SST que escapan del sedimentador.
- **Cumplir en promedio no es ser capaz.** Con un efluente de diseño de ~31 mg/L contra un límite de 35 mg/L, el Cpk queda muy por debajo de 1,33.

## Ecuaciones principales

| Variable | Ecuación |
|---|---|
| Área de biopelícula | A = Q·S₀ / SALR |
| Volumen de carrier | V_c = A / a_ss |
| Volumen del estanque | V = V_c / f |
| Eficiencia de DBO | SARR/SALR = 0,975 − 0,007·SALR (Ødegaard 1999 vía Bengtson) |
| Nitrificación a 15 °C | SARR = mín[3,3·N/(2,2 + N); 0,88·OD/3] (M&E 2014, ec. 9-48) |
| Corrección por temperatura | SARR_T = SARR₁₅·θ^(T−15), θ = 1,058 o 1,098 |
| Oxígeno | AOTR = Q·ΔDBO/0,68 − 1,42·Px + 4,57·Q·N_nitrif |
| Aire | SOTR = AOTR / [α·(β·C̄s,T,H − C)/C̄s,20·1,024^(T−20)] |
| Capacidad | Cpk = (USL − x̄) / 3σ, con σ = MR̄/1,128 |

El desarrollo completo, con unidades y la justificación de cada término, está en [MODELO.md](MODELO.md).

## Supuestos y límites

- Cada supuesto numérico tiene un código [S1] a [S27] visible en la app y en el código; la tabla con fuente y estado está en [MODELO.md](MODELO.md#9-supuestos). Los marcados con ⚠ aún no tienen una fuente citada.
- No dimensiona pretratamiento, sedimentador, desnitrificación ni remoción de fósforo. El caudal de aire es el de proceso; el mínimo de mezcla lo fija el proveedor del carrier.
- La producción de lodos no incluye los sólidos inertes del afluente: es un mínimo.
- Los límites normativos se transcribieron de copias del texto de LeyChile (ver [SOURCES.md](SOURCES.md)). La norma de emisión de RILES está en revisión: confirma la versión vigente en LeyChile antes de usar los resultados.
- Datos: entradas ilustrativas y series de efluente **sintéticas**. Ningún dato proviene de una planta real.

## Validación

El código reproduce los ejemplos resueltos de Bengtson (*Biological Wastewater Treatment II – MBBR Processes*, CED C04-045), que siguen a Ødegaard y Metcalf & Eddy:

| Ejemplo | Resultado de la fuente | Este modelo |
|---|---|---|
| Ej. 1, área de carrier (1,5 MGD, 175 mg/L, SALR 7,5) | 132.403 m² | 132.490 m² (+0,07 %, factor de conversión de unidades) |
| Ej. 1, volumen del estanque | 551,7 m³ | 552,0 m³ |
| Ej. 1, TRH medio | 118 min | 118 min |
| Ej. 2, DBO5 del efluente | 13 mg/L | 13,1 mg/L |
| Ej. 3, dos etapas: área de la etapa 1 | 39.721 m² | 39.747 m² |
| Ej. 5, tasa de nitrificación a 7,2 °C | 0,65 g/m²·d | 0,57 g/m²·d (la ecuación que declara la propia fuente da 0,57; se usa el valor conservador) |

Además: saturación de oxígeno contra Standard Methods 4500-O, casos calculados a mano para la aireación y la carta I-MR, y 16 límites normativos fijados en tests para que un error al editar un CSV no pase inadvertido. Detalle en [MODELO.md](MODELO.md#10-validación).

## Cómo ejecutarlo

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/streamlit_app.py
pytest
```

## Estructura

```
src/mbbr/       núcleo de cálculo (diseno, oxigeno, normativa, spc, informe)
app/            interfaz Streamlit
data/normas/    límites de cada tabla normativa (CSV)
tests/          validación contra ejemplos publicados y casos a mano
MODELO.md       ecuaciones, supuestos y validación
SOURCES.md      normas y bibliografía, con fecha de consulta
```

## Cómo se hizo

El modelo (ecuaciones, supuestos y casos de validación) lo definí y revisé yo. El código, los tests y la interfaz los escribí con apoyo de **Claude Code**.

## Licencia

Código bajo licencia MIT. Los límites normativos son texto legal chileno de dominio público; la bibliografía se cita, no se reproduce.
