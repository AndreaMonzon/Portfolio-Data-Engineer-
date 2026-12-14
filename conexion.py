import oracledb
import os
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    try:
        oracledb.init_oracle_client(lib_dir=os.getenv('DB_LIB_DIR'))
        conn = oracledb.connect(
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASS'),
            dsn=os.getenv('DB_DSN')
        )
        return conn
    except Exception as e:
        print(f" Error de conexion a oracle: {e}")
        return None



