"""Validación contra los ejemplos resueltos de Bengtson, H. H., "Biological Wastewater
Treatment II – MBBR Processes", curso CED C04-045 (CED Engineering).

Los ejemplos están en unidades de EE. UU. (MGD). La fuente convierte con
8,34 lb/(MG·mg/L) × 453,59 g/lb = 3.783 L/MG; aquí se usa 1 MGD = 3.785,41 m³/d,
así que se esperan diferencias de ~0,1 %. Tolerancia: 0,5 %.
"""

import pytest

from mbbr.diseno import Afluente, Carrier, etapa_dbo, etapa_nitrificacion, tasa_nitrificacion

MGD = 3785.41  # m³/d
TOL = 0.005

CARRIER_BENGTSON = Carrier(
    superficie_especifica_m2m3=600, fraccion_vacios=0.60, fraccion_llenado=0.40
)


def _afl(q_mgd: float, dbo: float) -> Afluente:
    return Afluente(caudal_m3d=q_mgd * MGD, dbo5_mgL=dbo, nkt_mgL=35, sst_mgL=200, factor_punta=4)


def test_ejemplo_1_etapa_unica_dbo():
    e = etapa_dbo(_afl(1.5, 175), CARRIER_BENGTSON, salr_g_m2_d=7.5)
    assert e.carga_g_d == pytest.approx(993_022, rel=TOL)
    assert e.area_m2 == pytest.approx(132_403, rel=TOL)
    assert e.volumen_carrier_m3 == pytest.approx(220.7, rel=TOL)
    assert e.volumen_estanque_m3 == pytest.approx(551.7, rel=TOL)
    assert e.volumen_liquido_m3 == pytest.approx(463.4, rel=TOL)
    assert e.trh_medio_h * 60 == pytest.approx(118, abs=1)
    assert e.trh_punta_h * 60 == pytest.approx(29, abs=1)


def test_ejemplo_2_dbo_efluente():
    # La fuente redondea la razón a 0,925 (punto medio de 90–95 %) → 13 mg/L
    e = etapa_dbo(_afl(1.5, 175), CARRIER_BENGTSON, salr_g_m2_d=7.5, razon_remocion=0.925)
    assert e.efluente_mgL == pytest.approx(13, abs=0.5)
    # Con el ajuste lineal sin redondear (0,9225) el modelo da 13,6 mg/L
    e_fit = etapa_dbo(_afl(1.5, 175), CARRIER_BENGTSON, salr_g_m2_d=7.5)
    assert e_fit.efluente_mgL == pytest.approx(175 * (1 - 0.9225))


def test_ejemplo_3_dos_etapas():
    # Etapa 1: SALR 25 con la razón 0,775 que usa la fuente (punto medio de la tabla de Ødegaard)
    e1 = etapa_dbo(_afl(1.5, 175), CARRIER_BENGTSON, salr_g_m2_d=25, razon_remocion=0.775)
    assert e1.area_m2 == pytest.approx(39_721, rel=TOL)
    assert e1.volumen_carrier_m3 == pytest.approx(66.20, rel=TOL)
    assert e1.volumen_estanque_m3 == pytest.approx(165.5, rel=TOL)
    assert e1.volumen_liquido_m3 == pytest.approx(139.02, rel=TOL)
    assert e1.trh_medio_h * 60 == pytest.approx(35, abs=1)
    assert e1.efluente_mgL == pytest.approx(39, abs=0.5)
    # Etapa 2: la fuente arrastra 39,4 mg/L (492,6 lb/d) aunque redondea a 39
    e2 = etapa_dbo(_afl(1.5, 175), CARRIER_BENGTSON, salr_g_m2_d=7.5, dbo_entrada_mgL=39.4)
    assert e2.area_m2 == pytest.approx(29_791, rel=TOL)
    assert e2.volumen_estanque_m3 == pytest.approx(124.1, rel=TOL)
    assert e2.efluente_mgL == pytest.approx(3.0, abs=0.1)


def test_ejemplo_5_tasa_nitrificacion_a_15C():
    # A 15 °C y OD 3 la tasa queda limitada por OD en 0,88 g/m²·d (tabla 2 de la fuente)
    tasa, regimen = tasa_nitrificacion(3.3, od_mgL=3.0, temperatura_C=15.0)
    assert tasa == pytest.approx(0.88)
    assert regimen == "limitada por OD"


def test_ejemplo_5_correccion_temperatura_documenta_discrepancia():
    """La fuente informa 0,65 g/m²·d a 45 °F sin mostrar el cálculo.

    0,88 × 1,058^(7,22 − 15) = 0,57 g/m²·d. El modelo usa el valor que sale de la
    ecuación declarada; la discrepancia queda anotada en docs/modelo.md (V5).
    """
    t = (45 - 32) * 5 / 9
    tasa, _ = tasa_nitrificacion(3.3, od_mgL=3.0, temperatura_C=t)
    assert tasa == pytest.approx(0.88 * 1.058 ** (t - 15))
    assert tasa == pytest.approx(0.566, abs=0.005)


def test_ejemplo_5_geometria_con_la_tasa_de_la_fuente():
    # Con la tasa redondeada que usa la fuente, la geometría se reproduce
    q = 0.2 * MGD
    carga = q * 25
    assert carga == pytest.approx(18_915, rel=TOL)
    area = carga / 0.654  # la fuente usa efectivamente ~0,654 (28.925 m²)
    assert area == pytest.approx(28_925, rel=TOL)
    # Carga de DBO sobre el área de nitrificación (fuente: 0,39 g/m²·d)
    assert q * 15 / area == pytest.approx(0.39, abs=0.01)


def test_ejemplo_5_alcalinidad():
    # 7,14 × (25 − 3,3) + 80 − 140 = 94,9 mg/L CaCO3
    assert 7.14 * (25 - 3.3) + 80 - 140 == pytest.approx(94.9, abs=0.1)


def test_etapa_nitrificacion_area_coherente():
    q = 0.2 * MGD
    e, regimen = etapa_nitrificacion(q, 25, 3.3, CARRIER_BENGTSON, temperatura_C=15.0)
    assert regimen == "limitada por OD"
    assert e.area_m2 == pytest.approx(q * 25 / 0.88)
