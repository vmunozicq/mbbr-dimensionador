"""App Streamlit: dimensionador MBBR para campamentos + verificador normativo + SPC del efluente.

Ejecutar desde la raíz del repo:  streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mbbr import normativa as nv  # noqa: E402
from mbbr import spc  # noqa: E402
from mbbr.diseno import Afluente, Campamento, Carrier, ParametrosProceso, dimensionar  # noqa: E402
from mbbr.informe import a_excel  # noqa: E402
from mbbr.oxigeno import Aireacion, calcular_aire, demanda_oxigeno  # noqa: E402

st.set_page_config(page_title="Dimensionador MBBR", page_icon="💧", layout="wide")

st.title("Dimensionador MBBR para campamentos")
st.caption(
    "Proyecto personal de portafolio. Datos de entrada ilustrativos y series de efluente "
    "**sintéticas**: "
    "no corresponden a ninguna planta real. Los límites normativos se transcribieron de LeyChile; "
    "verifique la versión vigente antes de usarlos. Desarrollado con apoyo de Claude Code."
)

# ---------------------------------------------------------------------------
# Entradas
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Afluente")
    modo = st.radio("Cómo ingresar el afluente", ["Desde la población", "Caudal y concentraciones"])
    temp = st.number_input(
        "Temperatura mínima del agua (°C)",
        5.0,
        30.0,
        15.0,
        0.5,
        help="Diseñe con la temperatura del mes más frío.",
    )
    punta = st.number_input("Factor de punta horario", 1.0, 6.0, 4.0, 0.1)
    if modo == "Desde la población":
        pob = st.number_input("Población del campamento (hab)", 10, 20000, 300, 10)
        dot = st.number_input("Dotación (L/hab·d) [S1]", 50.0, 400.0, 200.0, 10.0)
        rec = st.number_input("Coeficiente de recuperación [S2]", 0.5, 1.0, 0.8, 0.05)
        a_dbo = st.number_input("Aporte DBO5 (g/hab·d) [S3]", 20.0, 100.0, 50.0, 1.0)
        a_nkt = st.number_input("Aporte NKT (g/hab·d) [S4]", 4.0, 20.0, 10.0, 0.5)
        a_sst = st.number_input("Aporte SST (g/hab·d) [S5]", 20.0, 120.0, 55.0, 1.0)
        afl = Campamento(int(pob), dot, rec, a_dbo, a_nkt, a_sst).afluente(temp, punta)
    else:
        q = st.number_input("Caudal medio (m³/d)", 1.0, 50000.0, 36.0, 1.0)
        dbo = st.number_input("DBO5 afluente (mg/L)", 20.0, 2000.0, 300.0, 10.0)
        nkt = st.number_input("NKT afluente (mg/L)", 5.0, 300.0, 60.0, 1.0)
        sst = st.number_input("SST afluente (mg/L)", 10.0, 2000.0, 300.0, 10.0)
        afl = Afluente(q, dbo, nkt, sst, temperatura_C=temp, factor_punta=punta)
    afl.alcalinidad_mgL_caco3 = st.number_input(
        "Alcalinidad afluente (mg/L CaCO3) [S11]", 0.0, 1000.0, 200.0, 10.0
    )

    st.header("Carrier")
    ssa = st.number_input(
        "Superficie específica protegida (m²/m³) [S6]", 200.0, 1200.0, 500.0, 10.0
    )
    vac = st.number_input("Fracción de vacíos [S7]", 0.3, 0.95, 0.60, 0.05)
    fill = st.slider("Fracción de llenado [S8]", 0.20, 0.70, 0.50, 0.05)

    st.header("Proceso")
    salr = st.slider(
        "SALR etapa DBO (g DBO/m²·d) [S9]",
        2.0,
        30.0,
        5.0,
        0.5,
        help="7,5 ≈ 90–95 % de remoción (Ødegaard 1999). Bajar a 4–5 si sigue nitrificación.",
    )
    nitrif = st.checkbox("Agregar etapa de nitrificación", value=True)
    nh4_obj = st.number_input("NH4-N objetivo (mg/L)", 0.5, 20.0, 3.0, 0.5, disabled=not nitrif)
    od = st.number_input("OD de operación (mg/L)", 1.0, 6.0, 3.0, 0.5)
    sst_e = st.number_input("SST efluente tras sedimentador (mg/L) [S17]", 5.0, 100.0, 25.0, 1.0)
    desinf = st.checkbox("Desinfección (cloración/UV)", value=True)
    log_des = st.number_input(
        "Reducción log de la desinfección [S21]", 1.0, 5.0, 3.0, 0.5, disabled=not desinf
    )

    st.header("Aireación")
    alt = st.number_input("Altitud del sitio (m s. n. m.)", 0.0, 5000.0, 0.0, 100.0)
    prof = st.number_input("Sumergencia del difusor (m)", 2.0, 8.0, 4.5, 0.1)
    sote_m = st.number_input("SOTE (%/m de sumergencia) [S26]", 0.5, 4.0, 1.5, 0.1)
    alfa = st.number_input("α [S24]", 0.3, 1.0, 0.60, 0.05)

carrier = Carrier(ssa, vac, fill)
par = ParametrosProceso(
    salr_dbo_g_m2_d=salr,
    nitrificar=nitrif,
    nh4_objetivo_mgL=nh4_obj,
    od_mgL=od,
    sst_efluente_mgL=sst_e,
    desinfeccion=desinf,
    log_remocion_desinfeccion=log_des,
)
res = dimensionar(afl, carrier, par)
o2_c, o2_n = demanda_oxigeno(
    afl.caudal_m3d,
    afl.dbo5_mgL - res.efluente["DBO5 soluble"],
    res.lodos["SSV producidos (kg/d)"],
    res.alcalinidad["N nitrificado (mg/L)"],
)
aire = calcular_aire(
    o2_c,
    o2_n,
    afl.temperatura_C,
    Aireacion(
        alfa=alfa,
        od_operacion_mgL=od,
        sote_pct_por_m=sote_m,
        profundidad_difusor_m=prof,
        altitud_m=alt,
    ),
)

tab_dim, tab_norma, tab_spc, tab_sup = st.tabs(
    [
        "1 · Dimensionamiento",
        "2 · Verificación normativa",
        "3 · Control estadístico (SPC)",
        "4 · Supuestos",
    ]
)

# ---------------------------------------------------------------------------
with tab_dim:
    c = st.columns(5)
    c[0].metric("Caudal medio", f"{afl.caudal_m3d:,.1f} m³/d")
    c[1].metric("Volumen de reactores", f"{res.volumen_total_m3:,.1f} m³")
    c[2].metric("Área de biopelícula", f"{res.area_total_m2:,.0f} m²")
    c[3].metric("Aire (estándar)", f"{aire.caudal_aire_m3h_std:,.0f} m³/h")
    c[4].metric("Lodos (SST)", f"{res.lodos['SST producidos (kg/d)']:,.1f} kg/d")

    st.subheader("Afluente")
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Caudal (m³/d)": afl.caudal_m3d,
                    "DBO5 (mg/L)": afl.dbo5_mgL,
                    "NKT (mg/L)": afl.nkt_mgL,
                    "SST (mg/L)": afl.sst_mgL,
                    "Carga DBO5 (kg/d)": afl.caudal_m3d * afl.dbo5_mgL / 1000,
                    "T (°C)": afl.temperatura_C,
                }
            ]
        ).round(1),
        hide_index=True,
    )

    st.subheader("Etapas")
    df_etapas = pd.DataFrame([e.como_dict() for e in res.etapas]).rename(
        columns={
            "nombre": "Etapa",
            "carga_g_d": "Carga (g/d)",
            "salr_g_m2_d": "SALR (g/m²·d)",
            "area_m2": "Área (m²)",
            "volumen_carrier_m3": "Carrier (m³)",
            "volumen_estanque_m3": "Estanque (m³)",
            "volumen_liquido_m3": "Líquido (m³)",
            "trh_medio_h": "TRH medio (h)",
            "trh_punta_h": "TRH punta (h)",
            "efluente_mgL": "Salida (mg/L)",
        }
    )
    st.dataframe(df_etapas.round(2), hide_index=True)
    if res.regimen_nitrificacion:
        st.caption(f"Nitrificación {res.regimen_nitrificacion} a {afl.temperatura_C:g} °C.")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Oxígeno y aire")
        df_aire = pd.DataFrame(
            {
                "Variable": [
                    "O2 para carbono (kg/d)",
                    "O2 para nitrificación (kg/d)",
                    "AOTR (kg/d)",
                    "SOTR (kg/d)",
                    "SOTE total (%)",
                    "Presión barométrica (kPa)",
                    "OD saturación media en campo (mg/L)",
                    "Caudal de aire estándar (m³/h)",
                ],
                "Valor": [
                    aire.o2_carbono_kg_d,
                    aire.o2_nitrificacion_kg_d,
                    aire.aotr_kg_d,
                    aire.sotr_kg_d,
                    aire.sote * 100,
                    aire.presion_kPa,
                    aire.cs_media_campo_mgL,
                    aire.caudal_aire_m3h_std,
                ],
            }
        )
        st.dataframe(df_aire.round(2), hide_index=True)
    with col2:
        st.subheader("Lodos y alcalinidad")
        df_lodos = pd.DataFrame(
            {
                "Variable": list(res.lodos) + list(res.alcalinidad),
                "Valor": list(res.lodos.values()) + list(res.alcalinidad.values()),
            }
        )
        st.dataframe(df_lodos.round(2), hide_index=True)

    st.subheader("Efluente estimado")
    df_efl = pd.DataFrame({"Parámetro": list(res.efluente), "Valor": list(res.efluente.values())})
    st.dataframe(df_efl.round(2), hide_index=True)
    for a in res.advertencias:
        st.warning(a)

# ---------------------------------------------------------------------------
with tab_norma:
    st.markdown(
        "Compara el efluente estimado con cada tabla. Lo que el modelo no estima queda "
        "**No evaluado**; no se da por cumplido."
    )
    with st.expander(
        "Parámetros que el modelo no calcula (ingrese supuestos si quiere evaluarlos)"
    ):
        incluir = st.checkbox("Incluir estos supuestos en la verificación", value=True)
        ph = st.number_input("pH efluente", 4.0, 10.0, 7.2, 0.1)
        t_e = st.number_input("Temperatura efluente (°C)", 0.0, 50.0, 20.0, 0.5)
        ayg = st.number_input("Aceites y grasas (mg/L)", 0.0, 200.0, 10.0, 1.0)
        p_tot = st.number_input("Fósforo total (mg/L)", 0.0, 50.0, 6.0, 0.5)
    efl = dict(res.efluente)
    if incluir:
        efl.update({"pH": ph, "Temperatura": t_e, "Aceites y grasas": ayg, "Fósforo": p_tot})

    claves = st.multiselect(
        "Escenarios de descarga",
        list(nv.ESCENARIOS),
        default=["DS90_T1", "DS609_T4", "DS46_T1"],
        format_func=lambda k: (
            f"{nv.ESCENARIOS[k].norma} {nv.ESCENARIOS[k].tabla} · {nv.ESCENARIOS[k].descripcion}"
        ),
    )
    tablas_norma = {}
    for k in claves:
        esc = nv.ESCENARIOS[k]
        df = nv.verificar(efl, k)
        tablas_norma[k] = df
        evaluados = df[df["Estado"] != "No evaluado"]
        n_no = (evaluados["Estado"] == "No cumple").sum()
        icono = "✅" if n_no == 0 else "❌"
        st.subheader(f"{icono} {esc.norma}, {esc.tabla}: {esc.descripcion}")
        st.caption(
            f"Fuente: {esc.articulo}, texto en LeyChile ({esc.fuente_url}). "
            f"{len(evaluados)} parámetros evaluados, {n_no} no cumplen."
        )
        ver_todo = st.toggle("Mostrar también los no evaluados", key=f"t_{k}")
        mostrar = df if ver_todo else evaluados

        def _color(v):
            return {
                "Cumple": "background-color: #d4edda",
                "No cumple": "background-color: #f8d7da",
            }.get(v, "")

        st.dataframe(
            mostrar.style.map(_color, subset=["Estado"]).format(
                {"Efluente": "{:.3g}", "% del límite": "{:.0f}"}, na_rep="—"
            ),
            hide_index=True,
        )
    st.info(
        "DS 609 regula riles a alcantarillado; se incluye para comparar. "
        "Un campamento que descarga "
        "a alcantarillado público suele regirse por el convenio con la sanitaria. "
        "El DS 46 no limita DBO5: para infiltrar, el problema es el nitrógeno (NKT y nitrato)."
    )

# ---------------------------------------------------------------------------
with tab_spc:
    st.markdown(
        "Serie diaria **sintética** del efluente, generada alrededor del valor de diseño. "
        "Desde el día del cambio la media sube (simula pérdida de biopelícula o sobrecarga) "
        "para mostrar qué detecta la carta."
    )
    c1, c2, c3, c4 = st.columns(4)
    param = c1.selectbox("Parámetro", ["DBO5", "SST", "NKT"])
    clave_lim = c2.selectbox(
        "Límite (USL) desde", ["DS90_T1", "DS90_T4", "DS609_T4", "DS46_T1", "DS46_T2"]
    )
    cv = c3.slider("Coeficiente de variación", 0.05, 0.8, 0.25, 0.05)
    cambio = c4.slider("Día del cambio (0 = sin cambio)", 0, 120, 60, 5)
    factor = st.slider("Factor de cambio de la media", 1.0, 3.0, 1.6, 0.1)
    base_n = st.slider("Días de la fase I (para calcular límites)", 20, 120, 45, 5)

    tabla_lim = nv.cargar_tabla(clave_lim).set_index("parametro")
    if param not in tabla_lim.index:
        st.warning(f"{param} no tiene límite en {clave_lim}. Elija otra tabla.")
    else:
        usl = float(tabla_lim.loc[param, "limite_max"])
        media_dis = max(res.efluente[param], 0.5)
        serie = spc.serie_sintetica(
            media_dis, cv=cv, n=120, cambio_en=cambio or None, factor_cambio=factor
        )
        carta = spc.carta_imr(serie["valor"], n_base=base_n)
        cap = spc.capacidad_superior(serie["valor"].iloc[:base_n], usl)

        fig = go.Figure()
        fig.add_scatter(
            x=serie["fecha"],
            y=serie["valor"],
            mode="lines+markers",
            name=param,
            marker=dict(color=np.where(carta.datos["fuera_control"], "#d62728", "#1f77b4")),
        )
        for y, nombre, estilo in [
            (carta.media, "Media", "solid"),
            (carta.lcs, "LCS", "dash"),
            (max(carta.lci, 0), "LCI", "dash"),
            (usl, f"Límite {clave_lim}", "dot"),
        ]:
            fig.add_hline(
                y=y,
                line_dash=estilo,
                annotation_text=f"{nombre} {y:.1f}",
                line_color="#d62728" if nombre.startswith("Límite") else "#555",
            )
        fig.add_vrect(
            x0=serie["fecha"].iloc[0],
            x1=serie["fecha"].iloc[base_n - 1],
            opacity=0.07,
            fillcolor="green",
            annotation_text="Fase I",
            line_width=0,
        )
        fig.update_layout(
            title=f"Carta de individuos · {param} (mg/L) · datos SINTÉTICOS",
            height=420,
            margin=dict(l=10, r=10, t=50, b=10),
        )
        st.plotly_chart(fig, width="stretch")

        fig_mr = go.Figure()
        fig_mr.add_scatter(x=serie["fecha"], y=carta.datos["mr"], mode="lines+markers", name="MR")
        fig_mr.add_hline(y=carta.mr_medio, annotation_text=f"MR̄ {carta.mr_medio:.2f}")
        fig_mr.add_hline(
            y=carta.lcs_mr, line_dash="dash", annotation_text=f"LCS {carta.lcs_mr:.2f}"
        )
        fig_mr.update_layout(
            title="Carta de rangos móviles", height=260, margin=dict(l=10, r=10, t=50, b=10)
        )
        st.plotly_chart(fig_mr, width="stretch")

        k = st.columns(5)
        k[0].metric("Cpk (σ corto plazo)", f"{cap.cpk:.2f}")
        k[1].metric("Ppk (σ global)", f"{cap.ppk:.2f}")
        k[2].metric("Cpk sobre ln(x)", f"{cap.cpk_log:.2f}" if cap.cpk_log is not None else "—")
        k[3].metric("Shapiro-Wilk p", f"{cap.p_normalidad:.3f}")
        k[4].metric("Puntos fuera de control", int(carta.datos["fuera_control"].sum()))
        st.caption(
            "Capacidad calculada con la fase I. Si p < 0,05 los datos no son normales "
            "y el Cpk sobre "
            "ln(x) es la referencia más honesta. Cpk ≥ 1,33 suele tomarse como proceso capaz."
        )
        reglas = (
            carta.datos.loc[carta.datos["fuera_control"], ["regla"]]
            .assign(fecha=serie["fecha"], valor=serie["valor"])
            .dropna()
        )
        if not reglas.empty:
            st.markdown(
                "**Primeras señales** (R1: punto fuera de 3σ · R2: 2 de 3 sobre 2σ · "
                "R3: 4 de 5 sobre 1σ · R4: 8 seguidos del mismo lado)"
            )
            st.dataframe(reglas.head(10), hide_index=True)

        st.subheader("Cumplimiento mensual (regla de excedencias)")
        st.caption(
            "DS 90 punto 6.4.2 / DS 46 art. 25 / DS 609 punto 6.4.4: "
            "con ≤ 10 muestras al mes puede "
            "exceder 1; con > 10, el 10 % (entero superior); ninguna sobre el 100 % del límite. "
            "Se supone un autocontrol de 4 muestras al mes (lunes de cada semana)."
        )
        muestras = serie[serie["fecha"].dt.dayofweek == 0]
        filas = []
        for mes, g in muestras.groupby(muestras["fecha"].dt.to_period("M")):
            ev = nv.evaluar_mes(list(g["valor"]), usl)
            filas.append({"Mes": str(mes), **ev})
        st.dataframe(pd.DataFrame(filas), hide_index=True)

# ---------------------------------------------------------------------------
with tab_sup:
    modelo = Path(__file__).resolve().parents[1] / "docs" / "modelo.md"
    st.markdown(
        modelo.read_text(encoding="utf-8")
        if modelo.exists()
        else "Ver docs/modelo.md en el repositorio."
    )

# ---------------------------------------------------------------------------
hojas = {
    "Afluente": pd.DataFrame([vars(afl)]),
    "Etapas": df_etapas,
    "Aire": df_aire,
    "Lodos": df_lodos,
    "Efluente": df_efl,
}
for k, df in locals().get("tablas_norma", {}).items():
    hojas[f"Norma {k}"] = df
st.sidebar.download_button(
    "Descargar resultados (Excel)",
    a_excel(hojas),
    "dimensionamiento_mbbr.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
