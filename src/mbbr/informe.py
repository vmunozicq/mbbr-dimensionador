"""Exportación de resultados a Excel."""

from __future__ import annotations

import io

import pandas as pd


def a_excel(hojas: dict[str, pd.DataFrame]) -> bytes:
    """Escribe cada DataFrame en una hoja y devuelve el archivo .xlsx en memoria."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for nombre, df in hojas.items():
            df.to_excel(xw, sheet_name=nombre[:31], index=False)
            ws = xw.sheets[nombre[:31]]
            for col in ws.columns:
                ancho = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[col[0].column_letter].width = min(max(ancho + 2, 10), 60)
    return buf.getvalue()
