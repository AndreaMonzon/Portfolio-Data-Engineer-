"""
Carga del DataFrame transformado a SQLite.

Se usa SQLite para el portfolio por ser zero-config y versionable
(el archivo .db se genera localmente y no se sube al repo).
"""

import sqlite3
from pathlib import Path

import pandas as pd

import logging
from conexion import get_connection
def load_to_sqlite(df: pd.DataFrame, db_path: str = "data/ipc.db") -> None:
    """
    Carga el DataFrame a una tabla 'ipc' en SQLite.

    Args:
        df: DataFrame transformado.
        db_path: ruta del archivo SQLite.
    """
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        df.to_sql("ipc", conn, if_exists="replace", index=False)
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_ipc_rubro_periodo "
            "ON ipc(rubro, periodo)"
        )
        conn.commit()
    finally:
        conn.close()
        
        
        # Agregar al final de src/load.py


logger = logging.getLogger(__name__)


def load_to_oracle(
    df: pd.DataFrame,
    table_name: str = "ANALITICDESA.TABLA_IPC_API",
    mode: str = "merge",
) -> None:
    """Carga el DataFrame a una tabla Oracle usando conexion.get_connection()."""
    if df.empty:
        logger.warning("DataFrame vacío, no se carga nada.")
        return

    conn = get_connection()
    if conn is None:
        raise RuntimeError("No se pudo obtener conexión a Oracle.")

    cursor = conn.cursor()
    try:
        rows = [
         [None if pd.isna(v) else v for v in row]
          for row in df.itertuples(index=False, name=None)
            ]
        if mode == "insert":
            sql = f"""
                INSERT INTO {table_name} (
                    RUBRO, PERIODO, IPC, VAR_IM, VAR_IA,
                    PERIODO_FECHA, ANIO, MES
                ) VALUES (:1, :2, :3, :4, :5, :6, :7, :8)
            """
            cursor.executemany(sql, rows)
        elif mode == "merge":
            sql = f"""
                MERGE INTO {table_name} t
                USING (SELECT :1 AS RUBRO, :2 AS PERIODO,
                              :3 AS IPC, :4 AS VAR_IM, :5 AS VAR_IA,
                              :6 AS PERIODO_FECHA, :7 AS ANIO, :8 AS MES
                       FROM DUAL) s
                ON (t.RUBRO = s.RUBRO AND t.PERIODO = s.PERIODO)
                WHEN MATCHED THEN
                    UPDATE SET t.IPC = s.IPC,
                               t.VAR_IM = s.VAR_IM,
                               t.VAR_IA = s.VAR_IA,
                               t.PERIODO_FECHA = s.PERIODO_FECHA,
                               t.ANIO = s.ANIO,
                               t.MES = s.MES
                WHEN NOT MATCHED THEN
                    INSERT (RUBRO, PERIODO, IPC, VAR_IM, VAR_IA,
                            PERIODO_FECHA, ANIO, MES)
                    VALUES (s.RUBRO, s.PERIODO, s.IPC, s.VAR_IM, s.VAR_IA,
                            s.PERIODO_FECHA, s.ANIO, s.MES)
            """
          
            cursor.executemany(sql, rows)
        else:
            raise ValueError(f"Modo no soportado: {mode}")

        conn.commit()
        logger.info("Cargadas %s filas en %s (modo=%s)", len(rows), table_name, mode)
    except Exception as e:
        conn.rollback()
        logger.error("Error en carga a Oracle: %s", e)
        raise
    finally:
        cursor.close()
        conn.close()