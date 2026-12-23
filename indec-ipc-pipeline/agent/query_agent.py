"""
Agente de consulta en lenguaje natural sobre la tabla de IPC.

Usa Claude con tool use (function calling) para:
1. Recibir una pregunta en lenguaje natural.
2. Generar SQL contra ANALITICdesa.TABLA_IPC_API.
3. Ejecutar el SQL.
4. Interpretar el resultado y responder.
"""

import json
import os
from dotenv import load_dotenv
load_dotenv()

from google import genai
from google.genai import types
from agent.tools import ejecutar_sql


from agent.tools import ejecutar_sql

# Definición de la herramienta para Claude
TOOLS = [
    {
        "name": "ejecutar_sql",
        "description": (
            "Ejecuta una consulta SQL SELECT contra la base de datos Oracle. "
            "La tabla disponible es ANALITICdesa.TABLA_IPC_API con columnas: "
            "RUBRO (VARCHAR), PERIODO (VARCHAR, formato AAAAMM), "
            "IPC (NUMBER), VAR_IM (NUMBER, variación mensual en decimal), "
            "VAR_IA (NUMBER, variación interanual en decimal), "
            "ANIO (NUMBER), MES (NUMBER). "
            "Usá esta herramienta para responder preguntas sobre el IPC."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "La consulta SQL SELECT a ejecutar.",
                }
            },
            "required": ["query"],
        },
    }
]

SYSTEM_PROMPT = """
Sos un analista de datos especializado en el IPC (Índice de Precios al Consumidor) de Argentina.

Tenés acceso a la tabla ANALITICdesa.TABLA_IPC_API con estas columnas:
- RUBRO: nombre del rubro (ej: 'IPC - Nacional', 'Alimentos y bebidas', 'Salud')
- PERIODO: período en formato AAAAMM (ej: '202610' para octubre 2026)
- IPC: índice de precios
- VAR_IM: variación mensual (en decimal, ej: 0.022 = 2.2%)
- VAR_IA: variación interanual (en decimal, ej: 0.331 = 33.1%)
- ANIO: año
- MES: mes (1-12)

Cuando el usuario haga una pregunta, generá una consulta SQL SELECT
para responderla, ejecutala con la herramienta ejecutar_sql,
e interpretá el resultado para dar una respuesta clara en español.

Reglas:
- Solo usá SELECT (nunca INSERT, UPDATE, DELETE, DROP).
- Si la pregunta es ambigua, pedí aclaración.
- Si el resultado está vacío, decilo claramente.
- Respondé en español, de forma concisa.
"""


def preguntar(pregunta: str, max_iteraciones: int = 5) -> str:
    """
    Recibe una pregunta en lenguaje natural y devuelve una respuesta.

    Args:
        pregunta: la pregunta del usuario.
        max_iteraciones: máximo de ciclos de tool use.

    Returns:
        Respuesta en lenguaje natural.
    """
    client = anthropic.Anthropic()  # lee ANTHROPIC_API_KEY del entorno

    messages = [{"role": "user", "content": pregunta}]

    for _ in range(max_iteraciones):
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        # Si Claude no llamó a ninguna herramienta, ya tiene la respuesta
        if response.stop_reason != "tool_use":
            # Extraer el texto de la respuesta
            for block in response.content:
                if block.type == "text":
                    return block.text
            return "No se pudo generar una respuesta."

        # Claude llamó a una herramienta: ejecutarla
        tool_use = next(
            (b for b in response.content if b.type == "tool_use"), None
        )
        if tool_use is None:
            return "Error: no se encontró tool_use en la respuesta."

        # Ejecutar la herramienta
        if tool_use.name == "ejecutar_sql":
            query = tool_use.input["query"]
            resultado = ejecutar_sql(query)
        else:
            resultado = f"Herramienta desconocida: {tool_use.name}"

        # Agregar la respuesta del asistente y el resultado de la herramienta
        messages.append({"role": "assistant", "content": response.content})
        messages.append(
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use.id,
                        "content": resultado,
                    }
                ],
            }
        )

    return "Se alcanzó el máximo de iteraciones sin una respuesta final"