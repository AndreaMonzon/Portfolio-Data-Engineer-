import logging
from dotenv import load_dotenv

load_dotenv()  # carga .env antes de leer variables
from src.load import load_to_oracle
from src.client import IndecClient
from src.transform import transform_ipc


import os
LOAD_TARGET = os.getenv("LOAD_TARGET", "oracle")  # "sqlite" o "oracle"

if LOAD_TARGET == "oracle":
    from src.load import load_to_oracle as load_fn
else:
    from src.load import load_to_sqlite as load_fn
    
    
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def run(periodo: str = "gte.201612", table_name: str = "ANALITICdesa.TABLA_IPC_API"):
    logger.info("Iniciando pipeline IPC INDEC")

    client = IndecClient()
    rows = client.fetch_ipc(periodo=periodo)
    logger.info("Filas crudas: %s", len(rows))

    df = transform_ipc(rows)
    logger.info("Filas transformadas: %s", len(df))

    load_to_oracle(df, table_name=table_name, mode="merge")
    logger.info("Carga finalizada")

if __name__ == "__main__":  
    run()