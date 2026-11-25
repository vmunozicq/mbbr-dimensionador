"""Dimensionamiento de un MBBR (Moving Bed Biofilm Reactor) por tasa de carga superficial.

Método: el área de biopelícula requerida se obtiene de la carga del contaminante
dividida por la tasa de carga superficial de diseño (SALR, g/m²·d), como en
Ødegaard (1999, 2006) y Metcalf & Eddy (2014, cap. 9). Cada supuesto numérico
lleva una marca [S#] que remite a docs/modelo.md, donde está su justificación y fuente.

Unidades internas: caudal en m³/d, concentraciones en mg/L (= g/m³), cargas en g/d.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

# ---------------------------------------------------------------------------
# Afluente
# ---------------------------------------------------------------------------


@dataclass
class Afluente:
    """Caudal y calidad del agua servida que entra al reactor."""

    caudal_m3d: float
    dbo5_mgL: float
    nkt_mgL: float
    sst_mgL: float
    coliformes_nmp100mL: float = 1e7  # [S10] agua servida cruda típica
    alcalinidad_mgL_caco3: float = 200.0  # [S11]
    temperatura_C: float = 15.0
    factor_punta: float = 4.0  # [S12] caudal punta horario / caudal medio

    def __post_init__(self) -> None:
        for nombre in ("caudal_m3d", "dbo5_mgL", "nkt_mgL", "sst_mgL"):
            if getattr(self, nombre) <= 0:
                raise ValueError(f"{nombre} debe ser positivo")


@dataclass
class Campamento:
    """Población y aportes per cápita. Permite estimar el afluente desde la población."""

    poblacion_hab: int
    dotacion_L_hab_d: float = 200.0  # [S1]
    coef_recuperacion: float = 0.8  # [S2] fracción de la dotación que llega como agua servida
    aporte_dbo5_g_hab_d: float = 50.0  # [S3]
    aporte_nkt_g_hab_d: float = 10.0  # [S4]
    aporte_sst_g_hab_d: float = 55.0  # [S5]

    def afluente(self, temperatura_C: float = 15.0, factor_punta: float = 4.0) -> Afluente:
        q = self.poblacion_hab * self.dotacion_L_hab_d * self.coef_recuperacion / 1000.0  # m³/d
        if q <= 0:
            raise ValueError("la población y la dotación deben ser positivas")
        return Afluente(
            caudal_m3d=q,
            dbo5_mgL=self.poblacion_hab * self.aporte_dbo5_g_hab_d / q,
            nkt_mgL=self.poblacion_hab * self.aporte_nkt_g_hab_d / q,
            sst_mgL=self.poblacion_hab * self.aporte_sst_g_hab_d / q,
            temperatura_C=temperatura_C,
            factor_punta=factor_punta,
        )


# ---------------------------------------------------------------------------
# Carrier y reactor
# ---------------------------------------------------------------------------


@dataclass
class Carrier:
    """Soporte plástico de la biopelícula."""

    superficie_especifica_m2m3: float = 500.0  # [S6] área protegida por m³ de carrier a granel
    fraccion_vacios: float = 0.60  # [S7] usado solo para el volumen líquido
    fraccion_llenado: float = 0.50  # [S8] volumen de carrier / volumen del estanque

    def __post_init__(self) -> None:
        if not 0 < self.fraccion_llenado <= 0.70:
            raise ValueError(
                "la fracción de llenado debe estar entre 0 y 0,70 (límite práctico de mezcla)"
            )
        if not 0 < self.fraccion_vacios < 1:
            raise ValueError("la fracción de vacíos debe estar entre 0 y 1")


@dataclass
class Etapa:
    """Resultado geométrico e hidráulico de una etapa MBBR."""

    nombre: str
    carga_g_d: float
    salr_g_m2_d: float
    area_m2: float
    volumen_carrier_m3: float
    volumen_estanque_m3: float
    volumen_liquido_m3: float
    trh_medio_h: float
    trh_punta_h: float
    efluente_mgL: float

    def como_dict(self) -> dict:
        return asdict(self)


def razon_remocion_dbo(salr_g_m2_d: float) -> float:
    """Fracción removida SARR/SALR para DBO en función de la carga superficial.

    Ajuste lineal SARR/SALR = 0,975 − 0,007·SALR usado por Bengtson (CED C04-045)
    sobre los puntos medios de la tabla de Ødegaard (1999). [S9] Fuera de
    2–30 g/m²·d el ajuste no tiene respaldo y se rechaza.
    """
    if not 2.0 <= salr_g_m2_d <= 30.0:
        raise ValueError("SALR de DBO fuera del rango con respaldo (2 a 30 g/m²·d)")
    return 0.975 - 0.007 * salr_g_m2_d


def _geometria(
    nombre: str,
    carga_g_d: float,
    salr: float,
    carrier: Carrier,
    q_m3d: float,
    factor_punta: float,
    efluente_mgL: float,
) -> Etapa:
    area = carga_g_d / salr
    v_carrier = area / carrier.superficie_especifica_m2m3
    v_estanque = v_carrier / carrier.fraccion_llenado
    # El plástico sólido ocupa (1 − vacíos) del volumen a granel del carrier
    v_liquido = v_estanque - v_carrier * (1.0 - carrier.fraccion_vacios)
    trh_h = v_liquido / q_m3d * 24.0
    return Etapa(
        nombre=nombre,
        carga_g_d=carga_g_d,
        salr_g_m2_d=salr,
        area_m2=area,
        volumen_carrier_m3=v_carrier,
        volumen_estanque_m3=v_estanque,
        volumen_liquido_m3=v_liquido,
        trh_medio_h=trh_h,
        trh_punta_h=trh_h / factor_punta,
        efluente_mgL=efluente_mgL,
    )


def etapa_dbo(
    afluente: Afluente,
    carrier: Carrier,
    salr_g_m2_d: float = 7.5,
    dbo_entrada_mgL: float | None = None,
    nombre: str = "Etapa DBO",
    razon_remocion: float | None = None,
) -> Etapa:
    """Etapa de remoción de DBO5. SALR por defecto 7,5 g/m²·d (90–95 % de remoción, Ødegaard 1999).

    razon_remocion permite fijar SARR/SALR a mano (por ejemplo, el punto medio de la
    tabla de Ødegaard) en vez de usar el ajuste lineal.
    """
    s0 = afluente.dbo5_mgL if dbo_entrada_mgL is None else dbo_entrada_mgL
    carga = afluente.caudal_m3d * s0
    eficiencia = razon_remocion_dbo(salr_g_m2_d) if razon_remocion is None else razon_remocion
    se = s0 * (1.0 - eficiencia)
    return _geometria(
        nombre, carga, salr_g_m2_d, carrier, afluente.caudal_m3d, afluente.factor_punta, se
    )


# ---------------------------------------------------------------------------
# Nitrificación
# ---------------------------------------------------------------------------

SARR_MAX_15C_DO3 = 0.88  # g N/m²·d a OD = 3 mg/L y 15 °C (M&E 2014 fig. 9-25, vía Bengtson tabla 2)
THETA_LIMITADO_OD = 1.058  # Salvetti et al. (2006)
THETA_LIMITADO_NH3 = 1.098  # Salvetti et al. (2006)


def tasa_nitrificacion(
    nh4_efluente_mgL: float, od_mgL: float = 3.0, temperatura_C: float = 15.0
) -> tuple[float, str]:
    """Tasa de remoción superficial de amonio (g N/m²·d) y régimen limitante.

    Rama limitada por amonio (M&E 2014, ec. 9-48, a 15 °C): SARR = 3,3·N/(2,2 + N).
    Rama limitada por OD: SARRmax = 0,88 g/m²·d a OD = 3 mg/L; para otros OD se
    escala en proporción al OD [S13, supuesto a revisar]. Se toma el menor de los dos
    y se corrige por temperatura con θ^(T−15), θ según el régimen.
    """
    if nh4_efluente_mgL <= 0 or od_mgL <= 0:
        raise ValueError("NH4 de salida y OD deben ser positivos")
    sarr_nh3 = 3.3 * nh4_efluente_mgL / (2.2 + nh4_efluente_mgL)
    sarr_od = SARR_MAX_15C_DO3 * od_mgL / 3.0
    if sarr_od < sarr_nh3:
        return sarr_od * THETA_LIMITADO_OD ** (temperatura_C - 15.0), "limitada por OD"
    return sarr_nh3 * THETA_LIMITADO_NH3 ** (temperatura_C - 15.0), "limitada por amonio"


def etapa_nitrificacion(
    q_m3d: float,
    nh4_entrada_mgL: float,
    nh4_salida_mgL: float,
    carrier: Carrier,
    temperatura_C: float,
    od_mgL: float = 3.0,
    factor_punta: float = 4.0,
) -> tuple[Etapa, str]:
    """Etapa de nitrificación dimensionada con la carga de N amoniacal que entra.

    Como en Bengtson (ej. 5), el área se calcula con la carga total de NH4-N que entra
    a la etapa dividida por la tasa (que ya incorpora la concentración de salida).
    """
    salr, regimen = tasa_nitrificacion(nh4_salida_mgL, od_mgL, temperatura_C)
    carga = q_m3d * nh4_entrada_mgL
    return _geometria(
        "Etapa nitrificación", carga, salr, carrier, q_m3d, factor_punta, nh4_salida_mgL
    ), regimen


# ---------------------------------------------------------------------------
# Planta completa
# ---------------------------------------------------------------------------


@dataclass
class ParametrosProceso:
    salr_dbo_g_m2_d: float = 7.5  # [S9]
    nitrificar: bool = False
    nh4_objetivo_mgL: float = 3.0
    od_mgL: float = 3.0
    rendimiento_ssv_kg_kgdbo: float = 0.30  # [S14] Yobs, kg SSV / kg DBO5 removida
    razon_ssv_sst: float = 0.85  # [S15]
    fraccion_n_en_biomasa: float = 0.12  # [S16] g N / g SSV
    sst_efluente_mgL: float = 25.0  # [S17] tras sedimentador secundario
    dbo_por_sst_efluente: float = 0.5  # [S18] mg DBO5 particulada / mg SST efluente
    n_organico_efluente_mgL: float = 2.0  # [S19]
    log_remocion_coliformes_bio: float = 1.0  # [S20]
    desinfeccion: bool = True
    log_remocion_desinfeccion: float = 3.0  # [S21]
    alcalinidad_residual_mgL: float = 80.0  # Bengtson ej. 5
    concentracion_purga_pct: float = 1.0  # [S22] sólidos en la purga del sedimentador


@dataclass
class ResultadoPlanta:
    afluente: Afluente
    etapas: list[Etapa]
    regimen_nitrificacion: str | None
    efluente: dict[str, float]
    lodos: dict[str, float]
    alcalinidad: dict[str, float]
    advertencias: list[str] = field(default_factory=list)

    @property
    def volumen_total_m3(self) -> float:
        return sum(e.volumen_estanque_m3 for e in self.etapas)

    @property
    def area_total_m2(self) -> float:
        return sum(e.area_m2 for e in self.etapas)

    @property
    def dbo_removida_kg_d(self) -> float:
        return (
            self.afluente.caudal_m3d
            * (self.afluente.dbo5_mgL - self.efluente["DBO5 soluble"])
            / 1000.0
        )


def dimensionar(afluente: Afluente, carrier: Carrier, p: ParametrosProceso) -> ResultadoPlanta:
    """Dimensiona la etapa de DBO, la de nitrificación (opcional) y estima efluente y lodos."""
    adv: list[str] = []
    q = afluente.caudal_m3d

    e1 = etapa_dbo(afluente, carrier, p.salr_dbo_g_m2_d)
    etapas = [e1]
    dbo_sol_e = e1.efluente_mgL
    delta_dbo = afluente.dbo5_mgL - dbo_sol_e  # mg/L

    # Lodos biológicos
    px_ssv = p.rendimiento_ssv_kg_kgdbo * delta_dbo * q / 1000.0  # kg SSV/d
    px_sst = px_ssv / p.razon_ssv_sst
    n_asimilado = p.fraccion_n_en_biomasa * px_ssv * 1000.0 / q  # mg/L
    nh4_disponible = max(afluente.nkt_mgL - n_asimilado - p.n_organico_efluente_mgL, 0.0)

    regimen = None
    if p.nitrificar:
        if p.nh4_objetivo_mgL >= nh4_disponible:
            adv.append(
                "El NH4 objetivo es mayor que el disponible: "
                "la etapa de nitrificación no hace falta."
            )
            nh4_e = nh4_disponible
            n_nitrificado = 0.0
        else:
            e2, regimen = etapa_nitrificacion(
                q,
                nh4_disponible,
                p.nh4_objetivo_mgL,
                carrier,
                afluente.temperatura_C,
                p.od_mgL,
                afluente.factor_punta,
            )
            carga_dbo_e2 = q * dbo_sol_e / e2.area_m2
            if carga_dbo_e2 > 0.5:
                adv.append(
                    f"Carga de DBO a la etapa de nitrificación {carga_dbo_e2:.2f} g/m²·d > 0,5: "
                    "los heterótrofos compiten con los nitrificantes (Bengtson ej. 5). "
                    "Baje la SALR de la etapa DBO."
                )
            etapas.append(e2)
            nh4_e = p.nh4_objetivo_mgL
            n_nitrificado = nh4_disponible - nh4_e
    else:
        nh4_e = nh4_disponible
        n_nitrificado = 0.0

    nkt_e = nh4_e + p.n_organico_efluente_mgL
    no3_e = n_nitrificado  # sin desnitrificación todo lo nitrificado sale como nitrato [S23]

    # Alcalinidad: 7,14 g CaCO3 por g N nitrificado (estequiometría)
    alc_consumida = 7.14 * n_nitrificado
    alc_restante = afluente.alcalinidad_mgL_caco3 - alc_consumida
    alc_dosis_mgL = max(p.alcalinidad_residual_mgL - alc_restante, 0.0)
    if alc_dosis_mgL > 0:
        adv.append(
            f"Hay que dosificar {alc_dosis_mgL:.0f} mg/L de alcalinidad (como CaCO3) "
            "para no bajar de la alcalinidad residual mínima."
        )

    log_total = p.log_remocion_coliformes_bio + (
        p.log_remocion_desinfeccion if p.desinfeccion else 0.0
    )
    coli_e = afluente.coliformes_nmp100mL * 10 ** (-log_total)

    efluente = {
        "DBO5 soluble": dbo_sol_e,
        "DBO5": dbo_sol_e + p.dbo_por_sst_efluente * p.sst_efluente_mgL,
        "SST": p.sst_efluente_mgL,
        "NKT": nkt_e,
        "NH4-N": nh4_e,
        "N-Nitrato + N-Nitrito": no3_e,
        "Coliformes fecales": coli_e,
    }

    # Purga del sedimentador secundario (densidad ~1000 kg/m³)
    v_purga = px_sst / (p.concentracion_purga_pct / 100.0) / 1000.0  # m³/d
    lodos = {
        "SSV producidos (kg/d)": px_ssv,
        "SST producidos (kg/d)": px_sst,
        "Volumen de purga (m³/d)": v_purga,
        "N asimilado en biomasa (mg/L)": n_asimilado,
    }
    alcalinidad = {
        "N nitrificado (mg/L)": n_nitrificado,
        "Alcalinidad consumida (mg/L CaCO3)": alc_consumida,
        "Dosis requerida (mg/L CaCO3)": alc_dosis_mgL,
        "Dosis requerida (kg/d CaCO3)": alc_dosis_mgL * q / 1000.0,
    }
    if afluente.temperatura_C < 10 and p.nitrificar:
        adv.append(
            "Temperatura < 10 °C: la corrección θ^(T−15) se extrapola lejos de 15 °C; "
            "verifique con el proveedor."
        )
    return ResultadoPlanta(afluente, etapas, regimen, efluente, lodos, alcalinidad, adv)
