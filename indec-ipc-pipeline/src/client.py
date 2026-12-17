"""
Cliente para la API de IPC Nacional del INDEC.

Maneja:
- Autenticación con Bearer token (desde variable de entorno).
- Reintentos con backoff exponencial ante errores 429/5xx.
- Paginación automática con limit/offset.
- Timeout configurable.
"""

import os
import logging
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class IndecClient:
    """Cliente para el endpoint /v1/ipc_nacional del INDEC."""

    BASE_URL = "https://api.indec.gob.ar/v1/ipc_nacional"

    def __init__(self, token: str | None = None, timeout: int = 30):
        self.token = token or os.getenv("INDEC_API_TOKEN")
        if not self.token:
            raise ValueError(
                "Falta INDEC_API_TOKEN. "
                "Configuralo en .env o como variable de entorno."
            )
        self.timeout = timeout
        self.session = self._build_session()

    def _build_session(self) -> requests.Session:
        #Crea una sesión reutilizable. Mantiene cookies, headers, conexiones
        session = requests.Session()
        retry = Retry(
            #máximo 3 reintentos
            total=3,
            #espera 1s, 2s, 4s entre reintentos  (backoff exponencial)
            backoff_factor=1,
            #reintenta solo en estos códigos 
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
      
        session.headers.update({
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        })
        return session

    def fetch_ipc(
        self,
        #periodo mayor o igual a 201612
        periodo: str = "gte.201612",
        region: str = "eq.Nacional",
        limit: int = 1000,
    ) -> list[dict[str, Any]]:
        """
        Obtiene todos los registros de IPC paginando automáticamente.

        Args:
            periodo: filtro de período, ej. "gte.202608".
            region: filtro de región, ej. "eq.Nacional".
            limit: tamaño de página (máx. 1000 según la API).

        Returns:
            Lista de diccionarios con las filas devueltas por la API.
        """
        all_rows: list[dict[str, Any]] = []
        offset = 0

        while True:
            params = {
                "periodo": periodo,
                "region": region,
                "limit": limit,
                "offset": offset,
            }
            logger.info("GET %s offset=%s limit=%s", self.BASE_URL, offset, limit)

            resp = self.session.get(
                self.BASE_URL, params=params, timeout=self.timeout
            )
            resp.raise_for_status()
            batch = resp.json()

            if not batch:
                break

            all_rows.extend(batch)
            offset += len(batch)

            if len(batch) < limit:
                break

        logger.info("Total de filas obtenidas: %s", len(all_rows))
        return all_rows