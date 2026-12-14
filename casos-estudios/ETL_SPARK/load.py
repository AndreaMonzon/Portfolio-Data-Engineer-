"""
Carga del DataFrame transformado a Oracle.

Reutiliza get_connection() de conexion.py (que ya maneja
init_oracle_client, credenciales y manejo de errores).
"""

import logging
import pandas as pd

from conexion import get_connection

logger = logging.getLogger(__name__)


def load_to_oracle(
    df: pd.DataFrame,
    table_name: str = "TABLA_IPC",
    mode: str = "merge",  # "insert" o "merge"
) -> None:
    """
    Carga el DataFrame a una tabla Oracle.

    Args:
        df: DataFrame transformado (columnas: rubro, periodo, ipc,
            var_im, var_ia, periodo_fecha, anio, mes).
        table_name: nombre de la tabla destino (puede incluir schema,
            ej. "ANALITIC.TABLA_IPC").
        mode: "insert" inserta directo; "merge" hace upsert por
            (rubro, periodo).
    """
    if df.empty:
        logger.warning("DataFrame vacío, no se carga nada.")
        return

    conn = get_connection()
    if conn is None:
        raise RuntimeError("No se pudo obtener conexión a Oracle.")

    cursor = conn.cursor()

    try:
        # Convertir NaN de pandas a None de Python
        rows = df.where(pd.notna(df), None).values.tolist()

        if mode == "insert":
            sql = f"""
                INSERT INTO {table_name} (
                    RUBRO, PERIODO, IPC, VAR_IM, VAR_IA,
                    PERIODO_FECHA, ANIO, MES
                ) VALUES (
                    :1, :2, :3, :4, :5, :6, :7, :8
                )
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