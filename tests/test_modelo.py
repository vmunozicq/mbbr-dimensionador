import pytest

from mbbr.diseno import (
    Afluente,
    Campamento,
    Carrier,
    ParametrosProceso,
    dimensionar,
    razon_remocion_dbo,
    tasa_nitrificacion,
)
from mbbr.oxigeno import (
    Aireacion,
    calcular_aire,
    demanda_oxigeno,
    oxigeno_saturacion,
    presion_barometrica_kPa,
)

# --- Afluente desde población -------------------------------------------------


def test_campamento_caudal_y_concentraciones():
    c = Campamento(
        poblacion_hab=400,
        dotacion_L_hab_d=150,
        coef_recuperacion=0.8,
        aporte_dbo5_g_hab_d=50,
        aporte_nkt_g_hab_d=10,
        aporte_sst_g_hab_d=55,
    )
    a = c.afluente()
    assert a.caudal_m3d == pytest.approx(48.0)
    assert a.dbo5_mgL == pytest.approx(400 * 50 / 48)  # 416,7 mg/L
    assert a.nkt_mgL == pytest.approx(400 * 10 / 48)


def test_afluente_rechaza_valores_no_fisicos():
    with pytest.raises(ValueError):
        Afluente(caudal_m3d=0, dbo5_mgL=200, nkt_mgL=40, sst_mgL=200)


def test_carrier_rechaza_llenado_excesivo():
    with pytest.raises(ValueError):
        Carrier(fraccion_llenado=0.8)


# --- Cinética ------------------------------------------------------------------


def test_razon_remocion_rango():
    assert razon_remocion_dbo(7.5) == pytest.approx(0.9225)
    with pytest.raises(ValueError):
        razon_remocion_dbo(40)


def test_nitrificacion_limitada_por_amonio_a_baja_concentracion():
    # Con NH4 = 0,5 mg/L: 3,3·0,5/2,7 = 0,611 < 0,88 → limita el amonio
    tasa, regimen = tasa_nitrificacion(0.5, od_mgL=3.0, temperatura_C=15)
    assert regimen == "limitada por amonio"
    assert tasa == pytest.approx(3.3 * 0.5 / 2.7)


def test_nitrificacion_baja_con_temperatura():
    t10, _ = tasa_nitrificacion(3, temperatura_C=10)
    t20, _ = tasa_nitrificacion(3, temperatura_C=20)
    assert t10 < 0.88 < t20


# --- Oxígeno -------------------------------------------------------------------


def test_saturacion_oxigeno_standard_methods():
    # Standard Methods 4500-O, tabla de solubilidad a 1 atm y salinidad 0
    assert oxigeno_saturacion(20) == pytest.approx(9.092, abs=0.005)
    assert oxigeno_saturacion(10) == pytest.approx(11.288, abs=0.005)
    assert oxigeno_saturacion(30) == pytest.approx(7.559, abs=0.005)


def test_presion_barometrica():
    assert presion_barometrica_kPa(0) == pytest.approx(101.325)
    # A 3000 m la presión cae ~30 %, relevante para campamentos mineros en altura
    assert presion_barometrica_kPa(3000) == pytest.approx(70.5, abs=1.0)


def test_demanda_oxigeno_balance():
    # 100 m³/d, 200 mg/L de DBO removida, Px = 6 kg SSV/d, 30 mg/L nitrificado
    o2_c, o2_n = demanda_oxigeno(100, 200, 6.0, 30)
    assert o2_c == pytest.approx(100 * 200 / 0.68 / 1000 - 1.42 * 6)
    assert o2_n == pytest.approx(4.57 * 100 * 30 / 1000)


def test_aire_aumenta_con_altitud():
    a0 = calcular_aire(30, 10, 15, Aireacion(altitud_m=0))
    a3 = calcular_aire(30, 10, 15, Aireacion(altitud_m=3000))
    assert a3.sotr_kg_d > a0.sotr_kg_d
    assert a3.caudal_aire_m3h_std > a0.caudal_aire_m3h_std


def test_aire_caso_a_mano():
    """Caso calculado a mano en docs/modelo.md (V7): nivel del mar, 20 °C, OD = 0, α = β = 1.

    Con esas condiciones el factor de conversión es Cs,campo/Cs,std = 1 y SOTR = AOTR.
    """
    a = Aireacion(
        alfa=1,
        beta=1,
        od_operacion_mgL=0,
        altitud_m=0,
        sote_pct_por_m=1.5,
        profundidad_difusor_m=4.0,
    )
    r = calcular_aire(100, 0, 20, a)
    assert r.sotr_kg_d == pytest.approx(100)
    # SOTE = 6 %; aire = 100 / (0,06 · 1,204 · 0,2318) / 24 = 248,9 m³/h
    assert r.caudal_aire_m3h_std == pytest.approx(100 / (0.06 * 1.204 * 0.2318) / 24, rel=1e-9)


def test_od_imposible():
    with pytest.raises(ValueError):
        calcular_aire(10, 0, 30, Aireacion(od_operacion_mgL=12))


# --- Planta completa ----------------------------------------------------------


def _planta(nitrificar: bool, **kw):
    a = Campamento(poblacion_hab=300).afluente(temperatura_C=15)
    return dimensionar(
        a, Carrier(), ParametrosProceso(nitrificar=nitrificar, salr_dbo_g_m2_d=5, **kw)
    )


def test_planta_sin_nitrificacion_no3_cero():
    r = _planta(False)
    assert len(r.etapas) == 1
    assert r.efluente["N-Nitrato + N-Nitrito"] == 0
    assert r.efluente["DBO5"] > r.efluente["DBO5 soluble"]


def test_planta_con_nitrificacion_balance_de_nitrogeno():
    r = _planta(True)
    assert len(r.etapas) == 2
    e = r.efluente
    n_asim = r.lodos["N asimilado en biomasa (mg/L)"]
    # NKT afluente = N asimilado + NO3 producido + NKT efluente
    assert r.afluente.nkt_mgL == pytest.approx(n_asim + e["N-Nitrato + N-Nitrito"] + e["NKT"])


def test_planta_lodos_coherentes():
    r = _planta(False)
    delta = r.afluente.dbo5_mgL - r.efluente["DBO5 soluble"]
    assert r.lodos["SSV producidos (kg/d)"] == pytest.approx(
        0.30 * delta * r.afluente.caudal_m3d / 1000
    )
    assert r.lodos["SST producidos (kg/d)"] == pytest.approx(
        r.lodos["SSV producidos (kg/d)"] / 0.85
    )


def test_desinfeccion_reduce_coliformes():
    sin = _planta(False, desinfeccion=False).efluente["Coliformes fecales"]
    con = _planta(False, desinfeccion=True).efluente["Coliformes fecales"]
    assert con == pytest.approx(sin / 1000)


def test_volumen_escala_lineal_con_poblacion():
    v1 = dimensionar(Campamento(200).afluente(), Carrier(), ParametrosProceso()).volumen_total_m3
    v2 = dimensionar(Campamento(400).afluente(), Carrier(), ParametrosProceso()).volumen_total_m3
    assert v2 == pytest.approx(2 * v1)
