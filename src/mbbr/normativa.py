"""Verificación del efluente contra normas chilenas de emisión de residuos líquidos.

Los límites están en data/raw/normas/*.csv, transcritos de las copias de LeyChile (BCN)
indicadas en FUENTES. Revise SOURCES.md antes de usarlos: la norma vigente es la
que publica LeyChile, no este archivo.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DIR_NORMAS = Path(__file__).resolve().parents[2] / "data" / "raw" / "normas"


@dataclass(frozen=True)
class Escenario:
    clave: str
    norma: str
    tabla: str
    descripcion: str
    archivo: str
    articulo: str
    fuente_url: str


FUENTES = {
    "DS 90": "https://www.bcn.cl/leychile/navegar?idNorma=182637",
    "DS 609": "https://www.bcn.cl/leychile/navegar?idNorma=121486",
    "DS 46": "https://www.bcn.cl/leychile/navegar?idNorma=206883",
}

ESCENARIOS: dict[str, Escenario] = {
    e.clave: e
    for e in [
        Escenario(
            "DS90_T1",
            "DS 90/2000 MINSEGPRES",
            "Tabla Nº 1",
            "Descarga a cuerpo fluvial (sin capacidad de dilución)",
            "ds90_tabla1.csv",
            "punto 4.2",
            FUENTES["DS 90"],
        ),
        Escenario(
            "DS90_T4",
            "DS 90/2000 MINSEGPRES",
            "Tabla Nº 4",
            "Descarga marina dentro de la zona de protección litoral",
            "ds90_tabla4.csv",
            "punto 4.4.2",
            FUENTES["DS 90"],
        ),
        Escenario(
            "DS609_T4",
            "DS 609/1998 MOP",
            "Tabla Nº 4",
            "Descarga a alcantarillado con planta de tratamiento de aguas servidas",
            "ds609_tabla4.csv",
            "punto 4.3 (texto según DS 601/2004)",
            FUENTES["DS 609"],
        ),
        Escenario(
            "DS46_T1",
            "DS 46/2002 MINSEGPRES",
            "Tabla Nº 1",
            "Infiltración a acuífero de vulnerabilidad media",
            "ds46_tabla1.csv",
            "artículo 10",
            FUENTES["DS 46"],
        ),
        Escenario(
            "DS46_T2",
            "DS 46/2002 MINSEGPRES",
            "Tabla Nº 2",
            "Infiltración a acuífero de vulnerabilidad baja",
            "ds46_tabla2.csv",
            "artículo 11",
            FUENTES["DS 46"],
        ),
    ]
}


def cargar_tabla(clave: str) -> pd.DataFrame:
    esc = ESCENARIOS[clave]
    df = pd.read_csv(DIR_NORMAS / esc.archivo, dtype={"nota": str}).fillna({"nota": ""})
    return df


def verificar(efluente: dict[str, float], clave: str) -> pd.DataFrame:
    """Compara cada parámetro del efluente con el límite de la tabla.

    Devuelve una fila por parámetro de la tabla. Los parámetros que el modelo no
    estima quedan como 'No evaluado' en vez de darse por cumplidos.
    """
    tabla = cargar_tabla(clave)
    filas = []
    for _, r in tabla.iterrows():
        valor = efluente.get(r["parametro"])
        lmin = None if pd.isna(r["limite_min"]) else float(r["limite_min"])
        lmax = None if pd.isna(r["limite_max"]) else float(r["limite_max"])
        if valor is None or (isinstance(valor, float) and math.isnan(valor)):
            estado, uso = "No evaluado", None
        else:
            cumple = (lmin is None or valor >= lmin) and (lmax is None or valor <= lmax)
            estado = "Cumple" if cumple else "No cumple"
            uso = valor / lmax * 100 if lmax else None
        filas.append(
            {
                "Parámetro": r["parametro"],
                "Unidad": r["unidad"],
                "Efluente": valor,
                "Límite": _formato_limite(lmin, lmax),
                "% del límite": uso,
                "Estado": estado,
                "Nota de la norma": r["nota"],
            }
        )
    return pd.DataFrame(filas)


def _formato_limite(lmin: float | None, lmax: float | None) -> str:
    if lmin is not None and lmax is not None:
        return f"{lmin:g} – {lmax:g}"
    return f"≤ {lmax:g}" if lmax is not None else f"≥ {lmin:g}"


def resumen(df: pd.DataFrame) -> dict[str, int]:
    return df["Estado"].value_counts().to_dict()


def excedencias_permitidas(n_muestras: int) -> int:
    """Muestras del mes que pueden exceder el límite (hasta en 100 %) sin incumplir.

    DS 90 punto 6.4.2, DS 46 art. 25 y DS 609 punto 6.4.4 usan la misma regla:
    con 10 o menos muestras, 1; con más de 10, el 10 % aproximado al entero superior.
    """
    if n_muestras <= 0:
        return 0
    if n_muestras <= 10:
        return 1
    return math.ceil(0.10 * n_muestras)


def evaluar_mes(valores: list[float], limite: float) -> dict[str, object]:
    """Aplica la regla de excedencias a las muestras de un mes (parámetro con límite máximo)."""
    n = len(valores)
    excedidas = [v for v in valores if v > limite]
    sobre_100 = [v for v in excedidas if v > 2 * limite]
    permitidas = excedencias_permitidas(n)
    cumple = len(excedidas) <= permitidas and not sobre_100
    return {
        "muestras": n,
        "excedidas": len(excedidas),
        "permitidas": permitidas,
        "excedidas_sobre_100pct": len(sobre_100),
        "cumple": cumple,
    }
