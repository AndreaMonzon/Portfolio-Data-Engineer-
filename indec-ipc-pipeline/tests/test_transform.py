"""Tests para src.transform."""

import pandas as pd

from src.transform import transform_ipc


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