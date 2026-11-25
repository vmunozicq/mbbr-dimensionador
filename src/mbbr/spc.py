"""Control estadístico del efluente: carta I-MR, reglas de Western Electric y capacidad (Cpk).

Para un límite normativo solo hay especificación superior (USL), así que la
capacidad relevante es Cpu = (USL − μ) / 3σ. Se informa con σ de corto plazo
(MR̄/d2, "Cpk") y con σ global (desviación estándar muestral, "Ppk").
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

D2_N2 = 1.128  # constante d2 para rangos móviles de 2 observaciones
D4_N2 = 3.267  # constante D4 para el límite superior de la carta MR


@dataclass
class CartaIMR:
    datos: pd.DataFrame  # columnas: valor, mr, fuera_control, regla
    media: float
    lcs: float
    lci: float
    mr_medio: float
    lcs_mr: float
    sigma_corto: float


def carta_imr(valores: np.ndarray | list[float], n_base: int | None = None) -> CartaIMR:
    """Carta de individuos y rangos móviles.

    n_base: número de puntos iniciales con que se calculan los límites (fase I).
    Si es None se usan todos los puntos.
    """
    x = np.asarray(valores, dtype=float)
    if x.size < 3:
        raise ValueError("se necesitan al menos 3 datos")
    base = x if n_base is None else x[:n_base]
    mr_base = np.abs(np.diff(base))
    media = float(base.mean())
    mr_medio = float(mr_base.mean())
    sigma = mr_medio / D2_N2
    lcs, lci = media + 3 * sigma, media - 3 * sigma
    mr = np.concatenate([[np.nan], np.abs(np.diff(x))])
    df = pd.DataFrame({"valor": x, "mr": mr})
    df["regla"] = reglas_western_electric(x, media, sigma)
    df["fuera_control"] = df["regla"] != ""
    return CartaIMR(df, media, lcs, lci, mr_medio, D4_N2 * mr_medio, sigma)


def reglas_western_electric(x: np.ndarray, media: float, sigma: float) -> list[str]:
    """Marca cada punto con la primera regla que dispara (vacío si ninguna).

    R1: un punto fuera de ±3σ. R2: 2 de 3 consecutivos más allá de 2σ del mismo lado.
    R3: 4 de 5 más allá de 1σ del mismo lado. R4: 8 consecutivos del mismo lado de la media.
    """
    z = (x - media) / sigma
    marcas = [""] * len(x)
    for i in range(len(x)):
        if abs(z[i]) > 3:
            marcas[i] = "R1"
            continue
        for signo in (1, -1):
            v3 = z[max(0, i - 2): i + 1] * signo
            if len(v3) == 3 and (v3 > 2).sum() >= 2 and z[i] * signo > 2:
                marcas[i] = "R2"
                break
            v5 = z[max(0, i - 4): i + 1] * signo
            if len(v5) == 5 and (v5 > 1).sum() >= 4 and z[i] * signo > 1:
                marcas[i] = "R3"
                break
            v8 = z[max(0, i - 7): i + 1] * signo
            if len(v8) == 8 and (v8 > 0).all():
                marcas[i] = "R4"
                break
    return marcas


@dataclass
class Capacidad:
    usl: float
    media: float
    sigma_corto: float
    sigma_global: float
    cpk: float
    ppk: float
    p_normalidad: float
    cpk_log: float | None
    fraccion_sobre_usl_esperada: float


def capacidad_superior(valores: np.ndarray | list[float], usl: float) -> Capacidad:
    """Capacidad frente a un límite superior. Incluye prueba de normalidad (Shapiro-Wilk).

    Las concentraciones de efluente suelen ser asimétricas a la derecha; si p < 0,05
    se informa además el Cpk calculado sobre ln(x) contra ln(USL).
    """
    x = np.asarray(valores, dtype=float)
    media = float(x.mean())
    sigma_c = float(np.abs(np.diff(x)).mean() / D2_N2)
    sigma_g = float(x.std(ddof=1))
    cpk = (usl - media) / (3 * sigma_c)
    ppk = (usl - media) / (3 * sigma_g)
    p_norm = float(stats.shapiro(x).pvalue) if 3 <= x.size <= 5000 else float("nan")
    cpk_log = None
    if np.all(x > 0):
        lx = np.log(x)
        s_lx = float(np.abs(np.diff(lx)).mean() / D2_N2)
        cpk_log = (np.log(usl) - float(lx.mean())) / (3 * s_lx)
    frac = float(1 - stats.norm.cdf((usl - media) / sigma_g))
    return Capacidad(usl, media, sigma_c, sigma_g, cpk, ppk, p_norm, cpk_log, frac)


def serie_sintetica(media: float, cv: float = 0.25, n: int = 90, inicio: str = "2026-01-05",
                    cambio_en: int | None = 60, factor_cambio: float = 1.6,
                    semilla: int = 7) -> pd.DataFrame:
    """Serie diaria SINTÉTICA de concentración en el efluente (lognormal).

    No representa ninguna planta real. Si cambio_en no es None, desde ese día la
    media se multiplica por factor_cambio (simula, por ejemplo, pérdida de biopelícula
    o sobrecarga) para que la carta tenga algo que detectar.
    """
    rng = np.random.default_rng(semilla)
    s = np.sqrt(np.log(1 + cv**2))
    mu = np.log(media) - s**2 / 2
    x = rng.lognormal(mu, s, n)
    if cambio_en is not None and 0 <= cambio_en < n:
        x[cambio_en:] *= factor_cambio
    fechas = pd.date_range(inicio, periods=n, freq="D")
    return pd.DataFrame({"fecha": fechas, "valor": x, "origen": "SINTÉTICO"})
