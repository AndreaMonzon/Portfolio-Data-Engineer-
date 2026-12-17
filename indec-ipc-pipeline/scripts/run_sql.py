"""
Ejecuta las queries de la carpeta sql/ contra Oracle y muestra los resultados.
"""

import sys
from pathlib import Path
from dotenv import load_dotenv

# Agregar la raíz del proyecto al sys.path
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

# Cargar variables de entorno
load_dotenv(ROOT / ".env")

from conexion import get_connection


def run_query(cursor, sql: str):
    cursor.execute(sql)
    columns = [d[0] for d in cursor.description]
    rows = cursor.fetchall()
    return columns, rows


def main():
    conn = get_connection()
    if conn is None:
        raise RuntimeError("No se pudo conectar a Oracle")

    cursor = conn.cursor()
    try:
        for sql_file in sorted(Path(ROOT / "sql").glob("*.sql")):
            print(f"\n{'=' * 60}")
            print(f"ARCHIVO: {sql_file.name}")
            print(f"{'=' * 60}")

            sql = sql_file.read_text(encoding="utf-8")
            columns, rows = run_query(cursor, sql)

            print(f"Columnas: {columns}")
            print(f"Filas: {len(rows)}")
            print()
            for row in rows[:10]:
                print(row)
            if len(rows) > 10:
                print(f"... ({len(rows) - 10} filas más)")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()