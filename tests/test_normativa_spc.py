import numpy as np
import pytest

from mbbr import normativa as nv
from mbbr import spc

# --- Tablas normativas ----------------------------------------------------------
# Valores de referencia de los parámetros clave, revisados contra las copias de
# LeyChile citadas en SOURCES.md. Si alguien edita un CSV por error, estos tests fallan.


@pytest.mark.parametrize(
    "clave,parametro,lmax",
    [
        ("DS90_T1", "DBO5", 35),
        ("DS90_T1", "SST", 80),
        ("DS90_T1", "NKT", 50),
        ("DS90_T1", "Coliformes fecales", 1000),
        ("DS90_T1", "Fósforo", 10),
        ("DS90_T1", "Aceites y grasas", 20),
        ("DS90_T4", "DBO5", 60),
        ("DS90_T4", "SST", 100),
        ("DS609_T4", "DBO5", 300),
        ("DS609_T4", "SST", 300),
        ("DS609_T4", "NH4-N", 80),
        ("DS609_T4", "Aceites y grasas", 150),
        ("DS46_T1", "NKT", 10),
        ("DS46_T1", "N-Nitrato + N-Nitrito", 10),
        ("DS46_T2", "NKT", 15),
        ("DS46_T2", "N-Nitrato + N-Nitrito", 15),
    ],
)
def test_limites_clave(clave, parametro, lmax):
    t = nv.cargar_tabla(clave).set_index("parametro")
    assert t.loc[parametro, "limite_max"] == lmax


def test_ph_rango():
    t = nv.cargar_tabla("DS90_T1").set_index("parametro")
    assert (t.loc["pH", "limite_min"], t.loc["pH", "limite_max"]) == (6.0, 8.5)
    t = nv.cargar_tabla("DS609_T4").set_index("parametro")
    assert (t.loc["pH", "limite_min"], t.loc["pH", "limite_max"]) == (5.5, 9.0)


def test_ds46_no_limita_dbo():
    # El DS 46 no fija DBO5: la restricción para infiltrar está en el nitrógeno
    assert "DBO5" not in set(nv.cargar_tabla("DS46_T1")["parametro"])


def test_tablas_sin_duplicados():
    for clave in nv.ESCENARIOS:
        t = nv.cargar_tabla(clave)
        assert not t["parametro"].duplicated().any(), clave


def test_verificar_estados():
    efl = {"DBO5": 20, "SST": 90, "pH": 7.2}
    df = nv.verificar(efl, "DS90_T1").set_index("Parámetro")
    assert df.loc["DBO5", "Estado"] == "Cumple"
    assert df.loc["SST", "Estado"] == "No cumple"
    assert df.loc["pH", "Estado"] == "Cumple"
    assert df.loc["Zinc", "Estado"] == "No evaluado"


def test_verificar_ph_bajo():
    df = nv.verificar({"pH": 5.8}, "DS90_T1").set_index("Parámetro")
    assert df.loc["pH", "Estado"] == "No cumple"


@pytest.mark.parametrize(
    "n,esperado", [(0, 0), (1, 1), (10, 1), (11, 2), (20, 2), (21, 3), (30, 3)]
)
def test_excedencias_permitidas(n, esperado):
    assert nv.excedencias_permitidas(n) == esperado


def test_evaluar_mes():
    # 4 muestras, una excede en menos de 100 %: cumple
    assert nv.evaluar_mes([20, 30, 50, 25], 35)["cumple"]
    # Dos excedencias en un mes de 4 muestras: no cumple
    assert not nv.evaluar_mes([40, 30, 50, 25], 35)["cumple"]
    # Una excedencia sobre el 100 % (> 70): no cumple
    assert not nv.evaluar_mes([20, 30, 75, 25], 35)["cumple"]


# --- SPC ------------------------------------------------------------------------


def test_limites_imr_caso_a_mano():
    # x = 10, 12, 11, 13, 9 → x̄ = 11; MR = 2, 1, 2, 4 → MR̄ = 2,25; σ = 2,25/1,128
    c = spc.carta_imr([10, 12, 11, 13, 9])
    assert c.media == pytest.approx(11)
    assert c.mr_medio == pytest.approx(2.25)
    assert c.lcs == pytest.approx(11 + 3 * 2.25 / 1.128)
    assert c.lcs_mr == pytest.approx(3.267 * 2.25)


def test_regla_1_detecta_punto_fuera():
    x = [10, 10.5, 9.5, 10, 10.2, 9.8, 10.1, 30]
    c = spc.carta_imr(x, n_base=7)
    assert c.datos["regla"].iloc[-1] == "R1"


def test_regla_4_ocho_del_mismo_lado():
    rng = np.random.default_rng(1)
    base = rng.normal(10, 1, 30)
    ref = spc.carta_imr(base)
    # 8 puntos a +0,5σ: no disparan R1 a R3, solo R4
    x = np.concatenate([base, np.full(8, ref.media + 0.5 * ref.sigma_corto)])
    c = spc.carta_imr(x, n_base=30)
    assert c.datos["regla"].iloc[-1] == "R4"
    assert "R4" in set(c.datos["regla"])


def test_carta_detecta_cambio_en_serie_sintetica():
    s = spc.serie_sintetica(media=12, cv=0.2, n=90, cambio_en=60, factor_cambio=1.8)
    c = spc.carta_imr(s["valor"], n_base=60)
    assert c.datos["fuera_control"].iloc[60:].any()
    assert (s["origen"] == "SINTÉTICO").all()


def test_cpk_caso_conocido():
    rng = np.random.default_rng(3)
    x = rng.normal(20, 3, 2000)
    cap = spc.capacidad_superior(x, usl=35)
    # (35 − 20)/(3·3) = 1,67
    assert cap.ppk == pytest.approx(1.667, abs=0.08)
    assert cap.cpk == pytest.approx(1.667, abs=0.08)
    assert cap.p_normalidad > 0.01


def test_cpk_detecta_no_normalidad():
    s = spc.serie_sintetica(media=12, cv=0.6, n=200, cambio_en=None)
    cap = spc.capacidad_superior(s["valor"], usl=35)
    assert cap.p_normalidad < 0.05
    assert cap.cpk_log is not None


def test_serie_sintetica_media():
    s = spc.serie_sintetica(media=15, cv=0.25, n=5000, cambio_en=None)
    assert s["valor"].mean() == pytest.approx(15, rel=0.02)
