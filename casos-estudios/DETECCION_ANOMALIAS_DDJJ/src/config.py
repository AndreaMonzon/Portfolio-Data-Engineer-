"""Parámetros del generador de datos sintéticos.

Todos los valores son ficticios (rubros, montos y alícuotas). No reflejan
ninguna administración tributaria real.
"""
from pathlib import Path

SEED = 42

# Volumen (hito 1: chico, para validar a ojo)
N_CONTRIBUYENTES = 1_000
N_MESES = 36
PERIODO_INICIO = "2022-01"  # primer período (AAAAMM)

# Salida
RUTA_SALIDA = Path(__file__).resolve().parents[1] / "data" / "sintetico"

# Tamaños de contribuyente: probabilidad y multiplicador de ventas
TAMANOS = {
    "MICRO":   {"prob": 0.55, "mult": 0.3},
    "PEQUENO": {"prob": 0.30, "mult": 1.0},
    "MEDIANO": {"prob": 0.12, "mult": 4.0},
    "GRANDE":  {"prob": 0.03, "mult": 15.0},
}

# Rubros ficticios.
#   base_media : base imponible mensual media de un contribuyente PEQUENO
#   vol        : desvío del ruido mensual (lognormal)
#   amp_estac  : amplitud de la estacionalidad (0 = sin estacionalidad)
#   mes_pico   : mes del año con mayor actividad
#   alicuota   : alícuota ficticia
RUBROS = {
    "R01": {"nombre": "Comercio minorista",     "base_media": 2_000_000, "vol": 0.10, "amp_estac": 0.10, "mes_pico": 12, "alicuota": 0.035},
    "R02": {"nombre": "Comercio mayorista",     "base_media": 6_000_000, "vol": 0.12, "amp_estac": 0.05, "mes_pico": 11, "alicuota": 0.030},
    "R03": {"nombre": "Servicios profesionales", "base_media": 1_500_000, "vol": 0.08, "amp_estac": 0.03, "mes_pico": 6,  "alicuota": 0.040},
    "R04": {"nombre": "Construcción",           "base_media": 4_000_000, "vol": 0.20, "amp_estac": 0.15, "mes_pico": 3,  "alicuota": 0.030},
    "R05": {"nombre": "Gastronomía",            "base_media": 1_800_000, "vol": 0.12, "amp_estac": 0.20, "mes_pico": 1,  "alicuota": 0.045},
    "R06": {"nombre": "Turismo",                "base_media": 2_500_000, "vol": 0.15, "amp_estac": 0.45, "mes_pico": 1,  "alicuota": 0.045},
    "R07": {"nombre": "Transporte",             "base_media": 3_000_000, "vol": 0.10, "amp_estac": 0.05, "mes_pico": 12, "alicuota": 0.025},
    "R08": {"nombre": "Agro y ganadería",       "base_media": 5_000_000, "vol": 0.18, "amp_estac": 0.35, "mes_pico": 4,  "alicuota": 0.020},
}

TENDENCIA_MENSUAL = 0.002          # crecimiento nominal suave por mes
PROB_RECTIFICATIVA_NORMAL = 0.03   # rectificativas legítimas
PROB_PAGO_PARCIAL_NORMAL = 0.05    # pagos parciales o tardíos legítimos

# Anomalías inyectadas (hito 1: solo caída brusca)
PCT_CONTRIBUYENTES_ANOMALOS = 0.025
CAIDA_FACTOR_MIN, CAIDA_FACTOR_MAX = 0.20, 0.50   # la base cae a 20%-50%
CAIDA_MES_INICIO_MIN, CAIDA_MES_INICIO_MAX = 12, 28  # mes (0-index) en que empieza

# Cambio de alícuota LEGÍTIMO (afecta a todo un rubro; el detector no debe marcarlo)
#   rubro: (índice de mes desde el que rige, nueva alícuota)
CAMBIOS_ALICUOTA = {"R04": (24, 0.035)}

# Anomalía 2: alícuota aplicada menor a la vigente del rubro
PCT_CONTRIBUYENTES_ALICUOTA_BAJA = 0.02
ALICUOTA_FACTOR_MIN, ALICUOTA_FACTOR_MAX = 0.40, 0.80   # aplica 40%-80% de la alícuota vigente
ALICUOTA_MES_INICIO_MIN, ALICUOTA_MES_INICIO_MAX = 6, 28

# Anomalía 3: pagos sistemáticamente menores al impuesto determinado
# (distinta de los pagos parciales legítimos, que son esporádicos)
PCT_CONTRIBUYENTES_PAGO_BAJO = 0.02
PAGO_FACTOR_MIN, PAGO_FACTOR_MAX = 0.30, 0.80    # paga 30%-80% del impuesto
PAGO_PROB_PERIODO = 0.85                          # en ~85% de los períodos del tramo
PAGO_MES_INICIO_MIN, PAGO_MES_INICIO_MAX = 6, 28

# Anomalía 4: rectificativas repetidas en el mismo período
PCT_CONTRIBUYENTES_RECT_REPETIDAS = 0.02
RECT_PROB_PERIODO = 0.50            # en ~50% de los períodos desde el inicio
RECT_N_MIN, RECT_N_MAX = 2, 4       # cantidad de rectificativas por período afectado
RECT_MES_INICIO_MIN, RECT_MES_INICIO_MAX = 6, 28
RECT_VARIACION_BASE = 0.10          # una rectificativa cambia la base hasta +-10%

# Caso ambiguo (NO es anomalía): crisis de liquidez que luego se regulariza
PCT_CRISIS_LIQUIDEZ = 0.03
CRISIS_DURACION_MIN, CRISIS_DURACION_MAX = 3, 5   # meses consecutivos de pago parcial
CRISIS_FACTOR_MIN, CRISIS_FACTOR_MAX = 0.40, 0.80
CRISIS_MES_INICIO_MIN = 6

# Anomalía 5: omisión de presentaciones consecutivas (el contribuyente sigue activo)
PCT_CONTRIBUYENTES_OMISION = 0.02
OMISION_DURACION_MIN, OMISION_DURACION_MAX = 3, 6   # meses seguidos sin presentar
OMISION_MES_INICIO_MIN = 6

# Caso ambiguo (NO es anomalía): cese de actividad con baja registrada
PCT_CESE_CON_BAJA = 0.02
CESE_MES_INICIO_MIN, CESE_MES_INICIO_MAX = 12, 30
