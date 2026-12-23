"""
Herramientas que el agente puede usar.

Por ahora, solo ejecutar_sql: ejecuta una query SELECT contra Oracle.
"""

from conexion import get_connection


def ejecutar_sql(query: str) -> str:
    """
    Ejecuta una query SELECT contra Oracle y devuelve los resultados como string.

    Args:
        query: la query SQL a ejecutar (solo SELECT).

    Returns:
        String con las columnas y las primeras 20 filas.
    """
    # Validación básica: solo SELECT
    query_limpia = query.strip().upper()
    if not query_limpia.startswith("SELECT") and not query_limpia.startswith("WITH"):
        return "Error: solo se permiten consultas SELECT."

    conn = get_connection()
    if conn is None:
        return "Error: no se pudo conectar a Oracle."

    cursor = conn.cursor()
    try:
        cursor.execute(query)
        columns = [d[0] for d in cursor.description]
        rows = cursor.fetchall()

        # Formatear resultado
        resultado = {
            "columns": columns,
            "rows": rows[:20],  # primeras 20 filas
            "total_rows": len(rows),
        }
        return str(resultado)
    except Exception as e:
        return f"Error al ejecutar SQL: {e}"
    finally:
        cursor.close()
        conn.close()