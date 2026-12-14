"""Gráfico de control: algunos contribuyentes normales y anómalos."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config as cfg
from generador import generar

tablas = generar()
decl, etiq, contrib = tablas["declaraciones"], tablas["etiquetas_anomalias"], tablas["contribuyentes"]
decl = decl[decl["nro_rectificativa"] == 0]  # solo declaraciones originales

anomalos = etiq[etiq["tipo_anomalia"] == "CAIDA_BRUSCA"]["id_contribuyente"].head(4).tolist()
normales = (contrib[~contrib["id_contribuyente"].isin(etiq["id_contribuyente"])]
            .groupby("rubro_codigo").head(1)["id_contribuyente"].head(4).tolist())

fig, ejes = plt.subplots(2, 4, figsize=(16, 6), sharex=False)
for fila, (titulo, ids) in enumerate([("Normal", normales), ("Caída brusca", anomalos)]):
    for col, cid in enumerate(ids):
        d = decl[decl["id_contribuyente"] == cid].sort_values("periodo")
        ejes[fila][col].plot(d["periodo"], d["base_imponible"])
        ejes[fila][col].set_title(f"{titulo} · id {cid}", fontsize=9)
        ejes[fila][col].set_xticks(d["periodo"][::6])
        ejes[fila][col].tick_params(axis="x", labelrotation=45, labelsize=7)
fig.tight_layout()
fig.savefig("validacion_visual.png", dpi=110)
print("Gráfico guardado: validacion_visual.png")
