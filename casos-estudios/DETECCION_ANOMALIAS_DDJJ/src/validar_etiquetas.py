"""Verifica que cada anomalía etiquetada (y cada caso ambiguo) aparezca en los datos."""
import numpy as np

from generador import generar

t = generar()
decl_all, etiq, amb = t["declaraciones"], t["etiquetas_anomalias"], t["etiquetas_casos_ambiguos"]
contrib, alic = t["contribuyentes"], t["alicuotas_rubro"]

print("Anomalías por tipo:\n", etiq["tipo_anomalia"].value_counts().to_string())
print("Casos ambiguos:\n", amb["tipo_caso"].value_counts().to_string(), "\n")

# --- 0) Integridad de etiquetas
assert etiq["id_contribuyente"].is_unique, "Un contribuyente tiene dos anomalías"
assert not set(etiq.id_contribuyente) & set(amb.id_contribuyente), "Ambiguo coincide con anomalía"

orig = decl_all[decl_all.nro_rectificativa == 0].merge(
    contrib[["id_contribuyente", "rubro_codigo"]], on="id_contribuyente")
assert not orig.duplicated(["id_contribuyente", "periodo"]).any(), "Original duplicada"

# --- 1) ALICUOTA_BAJA
def vigente(rubro, periodo):
    f = alic[(alic.rubro_codigo == rubro) & (alic.vigencia_desde <= periodo)
             & (alic.vigencia_hasta.isna() | (alic.vigencia_hasta >= periodo))]
    return f["alicuota"].iloc[0]

orig["ratio"] = orig["alicuota_aplicada"] / [vigente(r, p) for r, p in zip(orig.rubro_codigo, orig.periodo)]
e = etiq[etiq.tipo_anomalia == "ALICUOTA_BAJA"]
ok = sum(int((orig[(orig.id_contribuyente == r.id_contribuyente) & (orig.periodo >= r.periodo_desde)]["ratio"] < 0.85).all())
         for _, r in e.iterrows())
print(f"ALICUOTA_BAJA: {ok}/{len(e)} con alícuota < 85% de la vigente en todo el tramo")
sanos = orig[~orig.id_contribuyente.isin(etiq.id_contribuyente)]
print(f"  Sanos con alícuota distinta de la vigente: {(~np.isclose(sanos.ratio, 1.0)).sum()} filas (esperado 0)")

# --- 2) PAGO_BAJO y CRISIS (casos ambiguos)
pagos = t["pagos"].merge(orig[["id_contribuyente", "periodo", "impuesto_determinado"]],
                         on=["id_contribuyente", "periodo"])
pagos["ratio_pago"] = pagos["monto_pagado"] / pagos["impuesto_determinado"]

e = etiq[etiq.tipo_anomalia == "PAGO_BAJO"]
fr = [(pagos[(pagos.id_contribuyente == r.id_contribuyente) & (pagos.periodo >= r.periodo_desde)]["ratio_pago"] < 0.90).mean()
      for _, r in e.iterrows()]
print(f"PAGO_BAJO: fracción de períodos con pago < 90% -> mín {min(fr):.2f}, media {np.mean(fr):.2f}")

ok_bajo, ok_reg = 0, 0
for _, r in amb[amb.tipo_caso == "CRISIS_LIQUIDEZ_REGULARIZA"].iterrows():
    d = pagos[pagos.id_contribuyente == r.id_contribuyente].sort_values("periodo")
    crisis = d[(d.periodo >= r.periodo_desde) & (d.periodo <= r.periodo_hasta)]
    ok_bajo += int((crisis.ratio_pago < 0.90).all())
    tramo = d[(d.periodo >= r.periodo_desde)]
    n = len(crisis) + 1
    tramo = tramo.head(n)   # crisis + mes de regularización
    ok_reg += int(np.isclose(tramo.monto_pagado.sum(), tramo.impuesto_determinado.sum(), rtol=1e-3))
n_crisis = (amb.tipo_caso == "CRISIS_LIQUIDEZ_REGULARIZA").sum()
print(f"CRISIS_LIQUIDEZ: {ok_bajo}/{n_crisis} con pago < 90% en todo el episodio; "
      f"{ok_reg}/{n_crisis} regularizan (suma pagada = suma debida)")

normales = pagos[~pagos.id_contribuyente.isin(set(etiq.id_contribuyente) | set(amb.id_contribuyente))]
por_c = normales.groupby("id_contribuyente")["ratio_pago"].apply(lambda x: (x < 0.90).mean())
print(f"Sanos puros: % pagos < 90% = {(normales.ratio_pago < 0.90).mean():.3f}; máx. por contribuyente = {por_c.max():.2f}")

# --- 3) RECTIFICATIVAS_REPETIDAS
rects = decl_all[decl_all.nro_rectificativa > 0]
por_periodo = rects.groupby(["id_contribuyente", "periodo"]).size().rename("n_rect").reset_index()
e = etiq[etiq.tipo_anomalia == "RECTIFICATIVAS_REPETIDAS"]
cnt = []
for _, r in e.iterrows():
    d = por_periodo[(por_periodo.id_contribuyente == r.id_contribuyente) & (por_periodo.periodo >= r.periodo_desde)]
    cnt.append(int((d.n_rect >= 2).sum()))
print(f"RECTIFICATIVAS_REPETIDAS: períodos con >=2 rectificativas por contribuyente -> mín {min(cnt)}, media {np.mean(cnt):.1f}")
sanos_rect = por_periodo[~por_periodo.id_contribuyente.isin(e.id_contribuyente)]
print(f"  Resto: máx. rectificativas en un período = {sanos_rect.n_rect.max()} (esperado 1); "
      f"% de declaraciones originales rectificadas = {len(sanos_rect) / len(sanos):.3f}")

# --- 4) OMISION_PRESENTACIONES y CESE_CON_BAJA
per_all = sorted(set(orig["periodo"]) | set(t["pagos"]["periodo"]))
presentados = decl_all.groupby("id_contribuyente")["periodo"].apply(set)

e = etiq[etiq.tipo_anomalia == "OMISION_PRESENTACIONES"]
ok = 0
for _, r in e.iterrows():
    tramo = [p for p in per_all if r.periodo_desde <= p <= r.periodo_hasta]
    falt = [p for p in tramo if p not in presentados[r.id_contribuyente]]
    ok += int(len(falt) == len(tramo) and len(tramo) >= 3)
print(f"OMISION_PRESENTACIONES: {ok}/{len(e)} sin ninguna presentación en un tramo >= 3 meses")

ceses = amb[amb.tipo_caso == "CESE_CON_BAJA"]
ok_c, ok_b = 0, 0
for _, r in ceses.iterrows():
    tramo = [p for p in per_all if p >= r.periodo_desde]
    ok_c += int(all(p not in presentados[r.id_contribuyente] for p in tramo))
    baja = contrib.loc[contrib.id_contribuyente == r.id_contribuyente, "fecha_baja"].iloc[0]
    ok_b += int(baja is not None and str(baja).startswith(r.periodo_desde[:4] + "-" + r.periodo_desde[4:]))
print(f"CESE_CON_BAJA: {ok_c}/{len(ceses)} sin presentaciones tras el cese; {ok_b}/{len(ceses)} con fecha_baja coherente")

# El resto de contribuyentes debe tener TODOS los períodos
extraños = [c for c, ps in presentados.items()
            if c not in set(e.id_contribuyente) | set(ceses.id_contribuyente) and len(ps) != len(per_all)]
print(f"Contribuyentes sin etiqueta con períodos faltantes: {len(extraños)} (esperado 0)")
sin_baja = contrib[~contrib.id_contribuyente.isin(ceses.id_contribuyente)]["fecha_baja"].notna().sum()
print(f"Contribuyentes con fecha_baja sin ser cese: {sin_baja} (esperado 0)")
# pagos coherentes con declaraciones
assert set(zip(t["pagos"].id_contribuyente, t["pagos"].periodo)) <= set(zip(decl_all.id_contribuyente, decl_all.periodo))
print("Todos los pagos corresponden a períodos con declaración: OK")
