"""Demanda de oxígeno y caudal de aire para aireación con burbuja gruesa.

Sigue el procedimiento de Metcalf & Eddy (2014, cap. 5 y 8): demanda real (AOTR)
desde el balance de DBO última y nitrificación, y conversión a condiciones
estándar (SOTR) con α, β, θ, temperatura, altitud y profundidad del difusor.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

G = 9.81  # m/s²
M_AIRE = 0.028964  # kg/mol
R = 8.314  # J/mol·K
P_ESTANDAR_KPA = 101.325
RHO_AGUA = 997.0  # kg/m³ (aprox. 15–25 °C)
RHO_AIRE_STD = 1.204  # kg/m³ a 20 °C, 1 atm
FRACCION_MASICA_O2 = 0.2318


def oxigeno_saturacion(temperatura_C: float) -> float:
    """OD de saturación (mg/L) en agua dulce a 1 atm, ecuación de Benson y Krause (1984).

    Es la ecuación de Standard Methods 4500-O. A 20 °C da 9,09 mg/L.
    """
    t = temperatura_C + 273.15
    ln_cs = (
        -139.34411 + 1.575701e5 / t - 6.642308e7 / t**2 + 1.243800e10 / t**3 - 8.621949e11 / t**4
    )
    return math.exp(ln_cs)


def presion_barometrica_kPa(altitud_m: float, temperatura_aire_C: float = 15.0) -> float:
    """Presión a una altitud, fórmula barométrica isoterma: Pb = P0·exp(−g·M·z / (R·T))."""
    t = temperatura_aire_C + 273.15
    return P_ESTANDAR_KPA * math.exp(-G * M_AIRE * altitud_m / (R * t))


@dataclass
class Aireacion:
    alfa: float = 0.60  # [S24]
    beta: float = 0.95  # [S25]
    theta: float = 1.024
    factor_ensuciamiento: float = 1.0  # burbuja gruesa: sin ensuciamiento apreciable
    od_operacion_mgL: float = 3.0
    sote_pct_por_m: float = 1.5  # [S26] eficiencia estándar de transferencia por m de sumergencia
    profundidad_difusor_m: float = 4.5
    altitud_m: float = 0.0
    temperatura_aire_C: float = 15.0
    razon_dbo5_dbou: float = 0.68  # [S27]


@dataclass
class ResultadoAire:
    aotr_kg_d: float
    sotr_kg_d: float
    sote: float
    cs_media_campo_mgL: float
    presion_kPa: float
    caudal_aire_m3h_std: float
    o2_carbono_kg_d: float
    o2_nitrificacion_kg_d: float


def demanda_oxigeno(
    q_m3d: float,
    dbo_removida_mgL: float,
    px_ssv_kg_d: float,
    n_nitrificado_mgL: float,
    razon_dbo5_dbou: float = 0.68,
) -> tuple[float, float]:
    """AOTR en kg O2/d.

    Carbono = DBOu removida − 1,42·Px,SSV; nitrificación = 4,57·N nitrificado.
    """
    o2_c = q_m3d * dbo_removida_mgL / razon_dbo5_dbou / 1000.0 - 1.42 * px_ssv_kg_d
    o2_n = 4.57 * q_m3d * n_nitrificado_mgL / 1000.0
    return max(o2_c, 0.0), o2_n


def calcular_aire(
    aotr_c_kg_d: float, aotr_n_kg_d: float, temperatura_agua_C: float, a: Aireacion
) -> ResultadoAire:
    aotr = aotr_c_kg_d + aotr_n_kg_d
    sote = a.sote_pct_por_m / 100.0 * a.profundidad_difusor_m
    if not 0 < sote < 0.6:
        raise ValueError("SOTE total fuera de rango (revise %/m y profundidad del difusor)")

    pb = presion_barometrica_kPa(a.altitud_m, a.temperatura_aire_C)
    p_hidro = RHO_AGUA * G * a.profundidad_difusor_m / 1000.0  # kPa
    # Fracción de O2 en el gas que sale (M&E ec. 5-55)
    ot = 21.0 * (1 - sote) / (79.0 + 21.0 * (1 - sote))

    def cs_media(cs_sup: float, p_atm: float) -> float:
        # Saturación media en la columna (M&E ec. 5-54)
        return cs_sup * 0.5 * ((p_atm + p_hidro) / p_atm + ot / 21.0)

    cs_campo = cs_media(oxigeno_saturacion(temperatura_agua_C) * pb / P_ESTANDAR_KPA, pb)
    cs_std = cs_media(oxigeno_saturacion(20.0), P_ESTANDAR_KPA)

    factor = (
        a.alfa
        * a.factor_ensuciamiento
        * (a.beta * cs_campo - a.od_operacion_mgL)
        / cs_std
        * a.theta ** (temperatura_agua_C - 20.0)
    )
    if factor <= 0:
        raise ValueError(
            "El OD de operación supera la saturación en campo: no hay transferencia posible"
        )
    sotr = aotr / factor
    caudal_aire = sotr / (sote * RHO_AIRE_STD * FRACCION_MASICA_O2) / 24.0  # m³/h estándar
    return ResultadoAire(aotr, sotr, sote, cs_campo, pb, caudal_aire, aotr_c_kg_d, aotr_n_kg_d)
