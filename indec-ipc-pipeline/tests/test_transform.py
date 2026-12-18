"""Tests para src.transform."""

import pandas as pd
import pytest

from src.transform import transform_ipc, MAPEO_RUBROS, INDICADORES


def _sample_rows():
    return [
        {"descripcion": "Salud", "periodo": "202608",
         "tipo_de_indicador": "Indice", "valor": 100.0},
        {"descripcion": "Salud", "periodo": "202608",
         "tipo_de_indicador": "v_m", "valor": 1.5},
        {"descripcion": "Salud", "periodo": "202608",
         "tipo_de_indicador": "v_ia", "valor": 30.0},
        {"descripcion": "NIVEL GENERAL", "periodo": "202608",
         "tipo_de_indicador": "Indice", "valor": 200.0},
        {"descripcion": "Nivel general", "periodo": "202609",
         "tipo_de_indicador": "Indice", "valor": 204.0},
    ]


def test_transform_pivot():
    df = transform_ipc(_sample_rows())
    assert len(df) == 3

    salud = df[(df["rubro"] == "Salud") & (df["periodo"] == "202608")].iloc[0]
    assert salud["ipc"] == 100.0
    assert salud["var_im"] == 0.015
    assert salud["var_ia"] == 0.30


def test_transform_unifica_casing():
    df = transform_ipc(_sample_rows())
    ipc_nac = df[df["rubro"] == "IPC - Nacional"]
    assert set(ipc_nac["periodo"]) == {"202608", "202609"}


def test_transform_vacio():
    df = transform_ipc([])
    assert df.empty


# --- Tests de estructura y calidad ---

def test_columnas_esperadas():
    """Verifica que el DataFrame tenga exactamente las columnas esperadas, en orden."""
    df = transform_ipc(_sample_rows())
    columnas_esperadas = [
        "rubro", "periodo", "ipc", "var_im", "var_ia",
        "periodo_fecha", "anio", "mes",
    ]
    assert df.columns.tolist() == columnas_esperadas


def test_no_hay_nan_en_columnas_clave():
    """Verifica que no haya NaN en las columnas que deberían estar completas."""
    df = transform_ipc(_sample_rows())
    # rubro y periodo siempre deben estar
    assert df["rubro"].isna().sum() == 0
    assert df["periodo"].isna().sum() == 0
    # ipc siempre debe estar
    assert df["ipc"].isna().sum() == 0


def test_rubros_esperados():
    """Verifica que solo aparezcan rubros del mapeo."""
    df = transform_ipc(_sample_rows())
    rubros_validos = set(MAPEO_RUBROS.values())
    assert set(df["rubro"].unique()).issubset(rubros_validos)


def test_no_hay_duplicados():
    """Verifica que no haya duplicados en (rubro, periodo)."""
    df = transform_ipc(_sample_rows())
    duplicados = df.duplicated(subset=["rubro", "periodo"]).sum()
    assert duplicados == 0


def test_var_im_en_rango():
    """Verifica que var_im esté entre -1 y 1 (no más de 100% mensual)."""
    df = transform_ipc(_sample_rows())
    assert (df["var_im"].dropna().abs() <= 1).all()


def test_ipc_positivo():
    """Verifica que el IPC sea positivo."""
    df = transform_ipc(_sample_rows())
    assert (df["ipc"] > 0).all()


def test_periodo_fecha_consistente():
    """Verifica que periodo_fecha coincida con periodo (AAAAMM)."""
    df = transform_ipc(_sample_rows())
    for _, row in df.iterrows():
        esperado = pd.Timestamp(
            year=row["anio"], month=row["mes"], day=1
        )
        assert row["periodo_fecha"] == esperado


def test_anio_mes_consistente_con_periodo():
    """Verifica que anio y mes coincidan con periodo."""
    df = transform_ipc(_sample_rows())
    for _, row in df.iterrows():
        assert str(row["anio"]) == row["periodo"][:4]
        assert int(row["mes"]) == int(row["periodo"][4:])


def test_var_im_no_invertida():
    """Verifica que var_im no tenga valores de interanual (regresión)."""
    # En los datos de prueba, var_im = 1.5% y var_ia = 30%
    # Si se invirtieran, var_im sería 30 y var_ia sería 1.5
    df = transform_ipc(_sample_rows())
    salud = df[(df["rubro"] == "Salud") & (df["periodo"] == "202608")].iloc[0]
    assert salud["var_im"] == 0.015   # 1.5%, no 30%
    assert salud["var_ia"] == 0.30    # 30%, no 1.5%