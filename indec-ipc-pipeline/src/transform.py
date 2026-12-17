"""
Transformación de los datos crudos de la API a formato tabular.

- Mapea descripciones de rubros a nombres de negocio.
- Pivotea formato largo (tipo_de_indicador) a ancho.
- Normaliza variaciones de porcentaje a decimal.
- Agrega columnas de fecha, año y mes.
- Asegura el orden de las columnas para la carga a Oracle.
"""

import pandas as pd

# Mapeo de descripciones de la API a nombres de negocio
MAPEO_RUBROS = {
    "Nivel general": "IPC - Nacional",
    "NIVEL GENERAL": "IPC - Nacional",
    "Nivel General": "IPC - Nacional",
    "Alimentos y bebidas no alcohólicas": "Alimentos y bebidas",
    "Prendas de vestir y calzado": "Prendas de vestir y calzado",
    "Vivienda, agua, electricidad, gas y otros combustibles":
        "Vivienda, agua, electricidad y otros combustibles",
    "Equipamiento y mantenimiento del hogar":
        "Equipamiento y mantenimiento del hogar",
    "Salud": "Salud",
    "Educación": "Educación",
    "Bienes y servicios varios": "Bienes y servicios varios",
}

# Indicadores que nos interesan
INDICADORES = ["Indice", "v_m", "v_ia"]


def transform_ipc(rows: list[dict]) -> pd.DataFrame:
    """
    Transforma las filas crudas de la API en un DataFrame tabular.

    Args:
        rows: lista de diccionarios devuelta por IndecClient.fetch_ipc.

    Returns:
        DataFrame con columnas:
        rubro, periodo, ipc, var_im, var_ia, periodo_fecha, anio, mes.
    """
    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)

    # Mapear rubros y filtrar los que no nos interesan
    df["rubro"] = df["descripcion"].map(MAPEO_RUBROS)
    df = df[df["rubro"].notna()].copy()

    # Filtrar indicadores de interés
    df = df[df["tipo_de_indicador"].isin(INDICADORES)].copy()

    # Pivot: una fila por (rubro, periodo)
    pivot = df.pivot_table(
        index=["rubro", "periodo"],
        columns="tipo_de_indicador",
        values="valor",
        aggfunc="first",
    ).reset_index()

    pivot = pivot.rename(columns={
        "Indice": "ipc",
        "v_m": "var_im",
        "v_ia": "var_ia",
    })

    # La API devuelve variaciones en porcentaje; normalizamos a decimal
    pivot["var_im"] = pivot["var_im"] / 100
    pivot["var_ia"] = pivot["var_ia"] / 100

    # Metadatos de fecha
    pivot["periodo_fecha"] = pd.to_datetime(
        pivot["periodo"].astype(str), format="%Y%m"
    )
    pivot["anio"] = pivot["periodo_fecha"].dt.year
    pivot["mes"] = pivot["periodo_fecha"].dt.month

    # Orden explícito de columnas para que coincida con el MERGE de Oracle
    pivot = pivot[[
        "rubro", "periodo", "ipc", "var_im", "var_ia",
        "periodo_fecha", "anio", "mes",
    ]]

    return pivot.sort_values(["rubro", "periodo"]).reset_index(drop=True)