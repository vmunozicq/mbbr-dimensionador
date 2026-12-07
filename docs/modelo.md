# Modelo de cálculo: MBBR para campamentos

Documento para revisar y defender cada ecuación. Cada supuesto numérico tiene un código **[S#]** que aparece también en el código y en la app. La columna **Revisado** está vacía a propósito: márcala cuando hayas contrastado el valor con tu bibliografía o tu experiencia.

> Regla del proyecto: si no puedes explicar una fórmula de este documento en una entrevista, el repo todavía no está listo para publicarse.

## 1. Alcance

El modelo dimensiona el tren biológico de una planta compacta de aguas servidas domésticas para un campamento: una etapa MBBR para remover DBO5 y, opcionalmente, una segunda etapa MBBR para nitrificar. Estima el efluente, el aire y los lodos, y compara el efluente con las tablas de los DS 90, DS 609 y DS 46.

**Fuera del alcance:** pretratamiento (rejas, desarenador, trampa de grasas), dimensionamiento del sedimentador secundario o de la flotación, desnitrificación, remoción de fósforo, verificación hidráulica de rejillas de retención del carrier, mezcla mínima por aire y estanque de ecualización. El modelo **no** reemplaza el diseño del proveedor del carrier.

## 2. Afluente

Si se ingresa la población:

$$Q = \frac{P \cdot D \cdot R}{1000} \quad [\mathrm{m^3/d}]$$

$$C_i = \frac{P \cdot a_i}{Q} \quad [\mathrm{mg/L}]$$

con P población (hab), D dotación (L/hab·d) [S1], R coeficiente de recuperación [S2] y a_i el aporte per cápita del contaminante i (g/hab·d) [S3–S5]. Como 1 mg/L = 1 g/m³, la carga es simplemente Q·C en g/d.

**Temperatura de diseño:** se usa la del agua en el mes más frío, porque la nitrificación es la etapa más sensible.

## 3. Etapa de remoción de DBO5

Método de la tasa de carga superficial (SALR, *surface area loading rate*), como en Ødegaard (1999, 2006) y Metcalf & Eddy (2014, cap. 9):

| Paso | Ecuación | Unidad |
|---|---|---|
| Carga | $L = Q \cdot S_0$ | g DBO/d |
| Área de biopelícula | $A = L / \mathrm{SALR}$ | m² |
| Volumen de carrier | $V_c = A / a_{ss}$ | m³ |
| Volumen del estanque | $V = V_c / f$ | m³ |
| Volumen líquido | $V_L = V - V_c\,(1-\varepsilon)$ | m³ |
| Tiempo de retención | $\mathrm{TRH} = V_L / Q$ | h |
| TRH en punta | $\mathrm{TRH}_p = \mathrm{TRH} / F_p$ | h |

con a_ss superficie específica protegida del carrier [S6], ε fracción de vacíos del carrier a granel [S7], f fracción de llenado [S8] y F_p factor de punta [S12].

**Por qué SALR y no tiempo de retención:** en un MBBR la biomasa está adherida al carrier, así que la capacidad del reactor la fija el área de biopelícula, no el volumen. Por eso el volumen sale *después* del área.

**Efluente.** La fracción removida depende de la carga:

$$\frac{\mathrm{SARR}}{\mathrm{SALR}} = 0{,}975 - 0{,}007\cdot\mathrm{SALR} \qquad S_e = S_0\left(1 - \frac{\mathrm{SARR}}{\mathrm{SALR}}\right)$$

Es el ajuste lineal que usa Bengtson (CED C04-045) sobre los puntos medios de la tabla de Ødegaard (1999): 7,5 g/m²·d da 90–95 % de remoción y 15 g/m²·d da 85–90 %. Solo se acepta entre 2 y 30 g/m²·d [S9].

Este S_e es DBO "del reactor". La DBO5 que mide el laboratorio en el efluente incluye la de los sólidos que escapan del sedimentador:

$$\mathrm{DBO5}_{efl} = S_e + k_p \cdot \mathrm{SST}_{efl}$$

con SST_efl [S17] y k_p [S18]. Este término es el que muchas veces hace fallar el DS 90 aunque la parte soluble esté bien.

**Supuesto conservador:** la DBO que sigue removiéndose en la etapa de nitrificación no se descuenta.

## 4. Etapa de nitrificación (opcional)

Tasa de remoción superficial de amonio a 15 °C (Metcalf & Eddy 2014, ec. 9-48 y fig. 9-25, a partir de Ødegaard 2006), tomando el menor de dos regímenes:

$$\mathrm{SARR}_{NH_3} = 3{,}3\,\frac{N_e}{2{,}2 + N_e} \qquad \mathrm{SARR}_{OD} = 0{,}88\cdot\frac{\mathrm{OD}}{3}$$

donde N_e es el NH4-N objetivo de salida (mg/L). El valor 0,88 g N/m²·d corresponde a OD = 3 mg/L; para otros OD se escala en proporción [S13].

Corrección por temperatura (Salvetti et al. 2006):

$$\mathrm{SARR}_T = \mathrm{SARR}_{15}\cdot\theta^{(T-15)} \qquad \theta = 1{,}058 \text{ (limitada por OD)},\ 1{,}098 \text{ (limitada por NH}_3)$$

**Nitrógeno disponible para nitrificar:**

$$N_{disp} = \mathrm{NKT}_0 - N_{asim} - N_{org,e} \qquad N_{asim} = \frac{f_N \cdot P_{x,SSV}}{Q}$$

con f_N [S16] y N_org,e [S19]. El área es $A_N = Q\cdot N_{disp} / \mathrm{SARR}_T$.

**Verificación:** la carga de DBO soluble que llega a la etapa de nitrificación debe ser menor que 0,5 g/m²·d; si no, los heterótrofos desplazan a los nitrificantes (Bengtson, ej. 5). La app avisa si no se cumple.

**Efluente de nitrógeno:** NKT_e = N_e + N_org,e. Sin desnitrificación, todo lo nitrificado sale como nitrato [S23]. **Este es el resultado clave para el DS 46**: un campamento que nitrifica y luego infiltra no cumple el límite de N-nitrato + N-nitrito (10 mg/L) sin una etapa anóxica.

**Alcalinidad:** se consumen 7,14 g CaCO3 por g de N nitrificado (estequiometría). Si la alcalinidad que queda es menor que 80 mg/L (residual mínima usada por Bengtson, ej. 5), la app calcula la dosis.

## 5. Lodos

$$P_{x,SSV} = Y_{obs}\cdot Q\cdot (S_0 - S_e) \qquad P_{x,SST} = P_{x,SSV} / (\mathrm{SSV/SST})$$

$$V_{purga} = \frac{P_{x,SST}}{c_{purga}\cdot \rho}$$

con Y_obs [S14], SSV/SST [S15] y c_purga [S22]. **Limitación:** no se suman los sólidos inertes del afluente que no se degradan; la producción real será mayor.

## 6. Oxígeno y aire

**Demanda real (AOTR)**, balance de Metcalf & Eddy:

$$\mathrm{AOTR} = \frac{Q\,(S_0 - S_e)}{\mathrm{DBO_5/DBO_u}} - 1{,}42\,P_{x,SSV} + 4{,}57\,Q\,N_{nitrif}$$

con DBO5/DBOu [S27]. 1,42 g O2/g SSV es la demanda de oxidar biomasa; 4,57 g O2/g N es la estequiometría de la nitrificación completa.

**Saturación de oxígeno** (Benson y Krause 1984, Standard Methods 4500-O), T en K:

$$\ln C_s = -139{,}34411 + \frac{1{,}575701\times10^5}{T} - \frac{6{,}642308\times10^7}{T^2} + \frac{1{,}243800\times10^{10}}{T^3} - \frac{8{,}621949\times10^{11}}{T^4}$$

**Altitud** (fórmula barométrica isoterma), importante en faenas mineras en altura:

$$P_b = 101{,}325\cdot\exp\left(-\frac{g\,M\,z}{R\,T_{aire}}\right) \qquad C_{s,T,H} = C_{s,T}\cdot\frac{P_b}{101{,}325}$$

**Saturación media en la columna** (M&E ec. 5-54 y 5-55):

$$C_{\bar s} = C_{s,T,H}\cdot\frac12\left(\frac{P_b + \rho g h_d}{P_b} + \frac{O_t}{21}\right) \qquad O_t = \frac{21(1-E)}{79 + 21(1-E)}$$

**Conversión a condiciones estándar:**

$$\mathrm{SOTR} = \frac{\mathrm{AOTR}}{\alpha F\,\dfrac{\beta\,C_{\bar s,T,H} - C_L}{C_{\bar s,20}}\,\theta^{T-20}} \qquad \theta = 1{,}024$$

con α [S24], β [S25], F = 1 (burbuja gruesa) y C_L el OD de operación.

**Caudal de aire** (20 °C, 1 atm):

$$Q_{aire} = \frac{\mathrm{SOTR}}{E\cdot\rho_{aire}\cdot 0{,}2318} \qquad E = \mathrm{SOTE}_{\%/m}\cdot h_d$$

con SOTE por metro [S26] y h_d la sumergencia del difusor.

**Limitación:** en un MBBR el aire también mueve el carrier. El caudal que se calcula es el de proceso; el proveedor fija el mínimo de mezcla, que en estanques pequeños puede mandar.

## 7. Verificación normativa

Se compara cada parámetro estimado con el límite máximo (o rango, en pH) de la tabla elegida. Lo que el modelo no calcula (pH, temperatura, aceites y grasas, fósforo, metales) aparece como **No evaluado**, salvo que el usuario ingrese un valor supuesto.

| Escenario | Norma | Tabla | Ubicación en la norma |
|---|---|---|---|
| Río sin dilución | DS 90/2000 MINSEGPRES | Nº 1 | punto 4.2 |
| Mar, zona de protección litoral | DS 90/2000 | Nº 4 | punto 4.4.2 |
| Alcantarillado con PTAS | DS 609/1998 MOP (texto según DS 601/2004) | Nº 4 | punto 4.3 |
| Infiltración, vulnerabilidad media | DS 46/2002 MINSEGPRES | Nº 1 | art. 10 |
| Infiltración, vulnerabilidad baja | DS 46/2002 | Nº 2 | art. 11 |

**Regla de excedencias**, igual en las tres normas (DS 90 punto 6.4.2, DS 609 punto 6.4.4, DS 46 art. 25): en un mes con 10 o menos muestras puede exceder una, hasta en 100 % del límite; con más de 10, el 10 % (entero superior). La app la aplica en el módulo SPC.

**Matices que conviene saber decir:**

- La nota (*) de la Tabla 1 del DS 90 dice que en plantas de aguas servidas domésticas no se considera el contenido de algas en DBO5 y SST.
- El DS 609 limita **nitrógeno amoniacal** (80 mg/L), no NKT, y regula riles a alcantarillado: un campamento que descarga a la red suele regirse por el convenio con la sanitaria. Se incluye para comparar.
- El DS 46 **no limita DBO5**. Para infiltrar, el problema es el nitrógeno.
- La Tabla 2 del DS 90 (con capacidad de dilución) no está implementada: requiere la tasa de dilución del cuerpo receptor.
- En 2026 el MMA tenía en trámite una nueva norma de RILES que revisa el DS 90 (ver SOURCES.md). Antes de publicar, confirma en LeyChile qué está vigente.

## 8. Control estadístico (SPC)

**Carta I-MR** (individuos y rangos móviles), porque el autocontrol entrega una muestra compuesta por día:

$$\bar{x} \pm 3\,\frac{\overline{MR}}{d_2} \qquad d_2 = 1{,}128 \qquad \mathrm{LCS}_{MR} = D_4\,\overline{MR},\ D_4 = 3{,}267$$

Los límites se calculan con la fase I (los primeros días) y se aplican a toda la serie. Reglas de Western Electric: R1 un punto fuera de 3σ; R2 2 de 3 sobre 2σ del mismo lado; R3 4 de 5 sobre 1σ; R4 8 seguidos del mismo lado.

**Capacidad frente a un límite superior** (solo hay USL):

$$C_{pk} = \frac{\mathrm{USL} - \bar{x}}{3\,\sigma_{corto}} \qquad P_{pk} = \frac{\mathrm{USL} - \bar{x}}{3\,s}$$

**Advertencia que hay que saber explicar:** el Cpk supone normalidad, y las concentraciones de efluente suelen ser lognormales. La app hace la prueba de Shapiro-Wilk y, si p < 0,05, informa además el Cpk de ln(x) contra ln(USL).

**Mensaje de ingeniería:** cumplir "en promedio" no basta. Con el efluente de diseño en ~31 mg/L y un límite de 35 mg/L, el Cpk queda muy por debajo de 1,33 aunque la planta "cumpla". Para tener capacidad, la media debe estar varias desviaciones por debajo del límite.

**Datos:** la serie es **sintética** (lognormal con CV elegido, semilla fija), generada alrededor del efluente de diseño, con un cambio de nivel inyectado para que la carta tenga algo que detectar. Está rotulada como SINTÉTICO en el código y en la app.

## 9. Supuestos

| Código | Supuesto | Valor por defecto | Fuente o justificación | Estado | Revisado |
|---|---|---|---|---|---|
| S1 | Dotación de agua potable | 200 L/hab·d | Supuesto de diseño. El DS 594, arts. 14 y 15, fija solo un mínimo de 100 L/persona·d en faenas o campamentos sin red; von Sperling (2007, tabla 2.5) da 90–140 L/hab·d en localidades < 5.000 hab. Sensibilidad (300 hab, 15 °C): con 150 L/hab·d la DBO5 del efluente sube a 37,5 mg/L y no cumple el DS 90; con 250, el Cpk sube a 0,67 | Supuesto de diseño | ☐ |
| S2 | Coeficiente de recuperación | 0,8 | NCh 1105:2019, cláusula 6.4.1: entre 0,7 y 1,0, justificado por el proyectista. Von Sperling (2007, sec. 2.1.2.4): 0,8 es el valor usual | Fuente pública | ☐ |
| S3 | Aporte de DBO5 | 50 g/hab·d | RAS 2000, Título E (Colombia), tabla E.2.6: intervalo 25–80, valor sugerido 50 | Fuente pública | ☐ |
| S4 | Aporte de NKT | 10 g/hab·d | RAS 2000, Título E, tabla E.2.6: intervalo 9,3–13,7, valor sugerido 12. Con 12 el nitrato del efluente sube de 46,9 a 59,4 mg/L (300 hab, 15 °C) | Fuente pública | ☐ |
| S5 | Aporte de SST | 55 g/hab·d | RAS 2000, Título E, tabla E.2.6: intervalo 30–100, valor sugerido 50 | Fuente pública | ☐ |
| S6 | Superficie específica protegida del carrier | 500 m²/m³ | Bengtson: rango 350–1.200 m²/m³ (usa 600 en sus ejemplos). El valor real lo da el proveedor | Ficha del proveedor | ☐ |
| S7 | Fracción de vacíos del carrier | 0,60 | Bengtson, ejemplos 3–6 | Fuente pública | ☐ |
| S8 | Fracción de llenado | 0,50 (máx. 0,70) | Bengtson usa 0,40; sobre ~0,67–0,70 la mezcla se complica | Verificar con Ødegaard | ☐ |
| S9 | SALR de DBO y ajuste de eficiencia | 5 g/m²·d (7,5 sin nitrificación) | Ødegaard (1999) vía Bengtson; ajuste lineal SARR/SALR = 0,975 − 0,007·SALR | Fuente pública | ☐ |
| S10 | Coliformes fecales en el afluente | 10⁷ NMP/100 mL | Orden de magnitud de agua servida cruda | ⚠ Verificar | ☐ |
| S11 | Alcalinidad del afluente | 200 mg/L CaCO3 | Depende del agua potable del sitio | Dato de terreno | ☐ |
| S12 | Factor de punta horario | 4 | Bengtson, ejemplos. La NCh 1105:2019, cláusula 6.6.1.1, usa Harmon solo desde 1.000 hab; entre 100 y 1.000 hab interpola la tabla de Boston (anexo A, tabla A.1) con el caudal de Harmon a 1.000 hab, lo que para 300 hab y 160 L/hab·d da del orden de 7,8. Solo afecta el TRH en punta (1,2 h → ~0,6 h con 7,8); el volumen se dimensiona con la carga media | ⚠ Verificar | ☐ |
| S13 | SARR limitada por OD proporcional al OD | 0,88·OD/3 | Solo está validado el punto OD = 3 mg/L. Ødegaard muestra una relación aproximadamente lineal en el tramo limitado por OD | ⚠ Supuesto propio | ☐ |
| S14 | Rendimiento observado | 0,30 kg SSV/kg DBO5 | Orden de magnitud para biopelícula; **confirmar con M&E** | ⚠ Verificar | ☐ |
| S15 | Razón SSV/SST | 0,85 | Valor típico de lodo biológico | Verificar | ☐ |
| S16 | Nitrógeno en la biomasa | 0,12 g N/g SSV | Fórmula C5H7NO2 (14/113 = 0,124) | Estequiometría | ☐ |
| S17 | SST del efluente tras el sedimentador | 25 mg/L | Supuesto de diseño del clarificador | ⚠ Verificar | ☐ |
| S18 | DBO5 particulada por mg de SST | 0,5 mg/mg | Del orden de 0,65·1,42·0,68·(SSV/SST) ≈ 0,5 | Derivación propia | ☐ |
| S19 | N orgánico soluble no degradable en el efluente | 2 mg/L | Orden de magnitud | ⚠ Verificar | ☐ |
| S20 | Reducción de coliformes en el tratamiento biológico | 1 log | Conservador | ⚠ Verificar | ☐ |
| S21 | Reducción de coliformes en la desinfección | 3 log | Cloración o UV bien operadas | ⚠ Verificar | ☐ |
| S22 | Concentración de la purga | 1 % | Purga típica de sedimentador secundario | Verificar | ☐ |
| S23 | Sin desnitrificación | — | Decisión de alcance | Alcance | ☐ |
| S24 | α (burbuja gruesa en MBBR) | 0,60 | Rango 0,5–0,7 habitual; **confirmar** | ⚠ Verificar | ☐ |
| S25 | β | 0,95 | Valor típico de agua servida | M&E | ☐ |
| S26 | SOTE de burbuja gruesa | 1,5 %/m | **Confirmar con ficha de difusor o M&E** | ⚠ Verificar | ☐ |
| S27 | Razón DBO5/DBOu | 0,68 | k = 0,23 d⁻¹ (base e) → 1 − e^(−0,23·5) ≈ 0,68 | M&E | ☐ |

## 10. Validación

| ID | Qué se valida | Referencia | Resultado | Test |
|---|---|---|---|---|
| V1 | Carga, área, volumen de carrier y estanque, volumen líquido, TRH | Bengtson, ej. 1 (1,5 MGD, 175 mg/L, SALR 7,5) | Coincide dentro de 0,5 % (la diferencia viene del factor de conversión de unidades de EE. UU.) | `test_ejemplo_1_etapa_unica_dbo` |
| V2 | DBO5 del efluente | Bengtson, ej. 2 | 13 mg/L con la razón 0,925 de la fuente; el ajuste sin redondear da 13,6 mg/L | `test_ejemplo_2_dbo_efluente` |
| V3 | Dos etapas en serie | Bengtson, ej. 3 | Coincide dentro de 0,5 %. La fuente arrastra 39,4 mg/L entre etapas aunque escribe 39 | `test_ejemplo_3_dos_etapas` |
| V4 | Tasa de nitrificación a 15 °C | Bengtson, tabla 2 (M&E fig. 9-25) | 0,88 g/m²·d, limitada por OD | `test_ejemplo_5_tasa_nitrificacion_a_15C` |
| V5 | Corrección por temperatura | Bengtson, ej. 5 | **Discrepancia**: la fuente informa 0,65 g/m²·d a 45 °F sin mostrar el cálculo; la ecuación que la misma fuente declara da 0,57. El modelo usa 0,57 (más conservador: área ~15 % mayor) | `test_ejemplo_5_correccion_temperatura_documenta_discrepancia` |
| V6 | Saturación de oxígeno | Standard Methods 4500-O (9,092 mg/L a 20 °C; 11,288 a 10 °C; 7,559 a 30 °C) | Coincide a 0,005 mg/L | `test_saturacion_oxigeno_standard_methods` |
| V7 | Conversión AOTR → SOTR → aire | Caso a mano: 20 °C, nivel del mar, OD 0, α = β = 1 ⇒ SOTR = AOTR | Exacto | `test_aire_caso_a_mano` |
| V8 | Límites de carta I-MR | Caso a mano de 5 datos | Exacto | `test_limites_imr_caso_a_mano` |
| V9 | Límites normativos clave | Copias de LeyChile citadas en SOURCES.md | 16 valores fijados en tests | `test_limites_clave` |

**Pendiente para Vicente:** agregar un ejemplo resuelto de Metcalf & Eddy (5ª ed., cap. 9, ejemplo de MBBR) transcribiendo los datos de entrada y resultados a `tests/test_validacion.py`. Con eso la validación descansa en dos fuentes independientes.
