"""
Genera un gráfico de evolución del IPC Nacional y lo guarda en docs/.
"""
import sys
from pathlib import Path
from dotenv import load_dotenv

# Agregar la raíz al sys.path
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

# Cargar variables de entorno desde .env
load_dotenv(ROOT / ".env")

import matplotlib.pyplot as plt
from src.client import IndecClient
from src.transform import transform_ipc

# Obtener datos
client = IndecClient()
rows = client.fetch_ipc(periodo="gte.201612")
df = transform_ipc(rows)

# Filtrar IPC Nacional
ipc_nac = df[df["rubro"] == "IPC - Nacional"].sort_values("periodo_fecha")

# Graficar
plt.figure(figsize=(12, 5))
plt.plot(ipc_nac["periodo_fecha"], ipc_nac["ipc"], linewidth=2, color="#1f77b4")
plt.title("IPC Nacional - Argentina (base dic-2016)", fontsize=14)
plt.xlabel("Fecha", fontsize=11)
plt.ylabel("Índice", fontsize=11)
plt.grid(True, alpha=0.3)
plt.tight_layout()

# Guardar
output = Path("docs/ipc_evolucion.png")
output.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(output, dpi=150)
print(f"Gráfico guardado en {output}")