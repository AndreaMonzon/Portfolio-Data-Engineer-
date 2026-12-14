"""Generador de datos sintéticos de declaraciones juradas (hito 1).

Produce: contribuyentes, alicuotas_rubro, declaraciones, pagos y
etiquetas_anomalias (esta última solo sirve para evaluar el detector).
"""
import numpy as np
import pandas as pd

import config as cfg


def periodos() -> pd.DatetimeIndex:
    return pd.period_range(cfg.PERIODO_INICIO, periods=cfg.N_MESES, freq="M")


def generar_contribuyentes(rng: np.random.Generator) -> pd.DataFrame:
    n = cfg.N_CONTRIBUYENTES
    tamanos = list(cfg.TAMANOS)
    probs = [cfg.TAMANOS[t]["prob"] for t in tamanos]
    rubros = list(cfg.RUBROS)

    fecha_alta = pd.to_datetime("2015-01-01") + pd.to_timedelta(
        rng.integers(0, 365 * 7, size=n), unit="D"
    )
    return pd.DataFrame({
        "id_contribuyente": np.arange(1, n + 1),
        "rubro_codigo": rng.choice(rubros, size=n),
        "tamano": rng.choice(tamanos, size=n, p=probs),
        "regimen": rng.choice(["DIRECTO", "CONVENIO"], size=n, p=[0.7, 0.3]),
        "fecha_alta": fecha_alta.date,
        "fecha_baja": None,
    })


def tabla_alicuotas() -> pd.DataFrame:
    """Alícuota por rubro con vigencias. Incluye cambios legítimos de alícuota."""
    per = [str(p).replace("-", "") for p in periodos()]
    filas = []
    for k, v in cfg.RUBROS.items():
        if k in cfg.CAMBIOS_ALICUOTA:
            idx, nueva = cfg.CAMBIOS_ALICUOTA[k]
            filas.append({"rubro_codigo": k, "alicuota": v["alicuota"],
                          "vigencia_desde": per[0], "vigencia_hasta": per[idx - 1]})
            filas.append({"rubro_codigo": k, "alicuota": nueva,
                          "vigencia_desde": per[idx], "vigencia_hasta": None})
        else:
            filas.append({"rubro_codigo": k, "alicuota": v["alicuota"],
                          "vigencia_desde": per[0], "vigencia_hasta": None})
    return pd.DataFrame(filas)


def alicuota_vigente(rubro: str, idx_mes: int) -> float:
    if rubro in cfg.CAMBIOS_ALICUOTA:
        idx, nueva = cfg.CAMBIOS_ALICUOTA[rubro]
        if idx_mes >= idx:
            return nueva
    return cfg.RUBROS[rubro]["alicuota"]


def generar_base_imponible(contrib: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Matriz contribuyente x mes con la base imponible 'normal'."""
    per = periodos()
    meses = np.array([p.month for p in per])
    t = np.arange(cfg.N_MESES)

    filas = []
    for rubro_cod, r in cfg.RUBROS.items():
        sub = contrib[contrib["rubro_codigo"] == rubro_cod]
        if sub.empty:
            continue
        mult_tam = sub["tamano"].map(lambda x: cfg.TAMANOS[x]["mult"]).to_numpy()
        mult_ind = rng.lognormal(0, 0.3, size=len(sub))  # heterogeneidad individual
        nivel = r["base_media"] * mult_tam * mult_ind                      # (n,)
        estac = 1 + r["amp_estac"] * np.cos(2 * np.pi * (meses - r["mes_pico"]) / 12)  # (T,)
        tend = (1 + cfg.TENDENCIA_MENSUAL) ** t                            # (T,)
        ruido = rng.lognormal(0, r["vol"], size=(len(sub), cfg.N_MESES))   # (n,T)
        base = nivel[:, None] * estac[None, :] * tend[None, :] * ruido
        df = pd.DataFrame(base, index=sub["id_contribuyente"].to_numpy(), columns=per)
        filas.append(df)
    return pd.concat(filas).sort_index()


def inyectar_caida_brusca(base: pd.DataFrame, rng: np.random.Generator):
    """Caída brusca y sostenida de la base imponible. Devuelve base y etiquetas."""
    n_anom = int(round(cfg.PCT_CONTRIBUYENTES_ANOMALOS * len(base)))
    elegidos = rng.choice(base.index.to_numpy(), size=n_anom, replace=False)
    per = list(base.columns)
    etiquetas = []
    base = base.copy()
    for cid in elegidos:
        inicio = int(rng.integers(cfg.CAIDA_MES_INICIO_MIN, cfg.CAIDA_MES_INICIO_MAX + 1))
        factor = rng.uniform(cfg.CAIDA_FACTOR_MIN, cfg.CAIDA_FACTOR_MAX)
        base.loc[cid, per[inicio:]] = base.loc[cid, per[inicio:]].to_numpy() * factor
        etiquetas.append({
            "id_contribuyente": int(cid),
            "periodo_desde": str(per[inicio]).replace("-", ""),
            "periodo_hasta": str(per[-1]).replace("-", ""),
            "tipo_anomalia": "CAIDA_BRUSCA",
        })
    return base, pd.DataFrame(etiquetas)


def generar_declaraciones(base: pd.DataFrame, contrib: pd.DataFrame,
                          rng: np.random.Generator) -> pd.DataFrame:
    largo = base.stack().rename("base_imponible").reset_index()
    largo.columns = ["id_contribuyente", "periodo", "base_imponible"]
    largo = largo.merge(contrib[["id_contribuyente", "rubro_codigo"]], on="id_contribuyente")
    idx_por_periodo = {p: i for i, p in enumerate(periodos())}
    idx_mes = largo["periodo"].map(idx_por_periodo).to_numpy()
    largo["alicuota_aplicada"] = [
        alicuota_vigente(r, i) for r, i in zip(largo["rubro_codigo"], idx_mes)
    ]
    largo["base_imponible"] = largo["base_imponible"].round(2)
    largo["impuesto_determinado"] = (largo["base_imponible"] * largo["alicuota_aplicada"]).round(2)
    largo["es_rectificativa"] = False   # las rectificativas se agregan después como filas nuevas
    largo["nro_rectificativa"] = 0

    # presentación entre el día 10 y 25 del mes siguiente
    inicio_mes = largo["periodo"].dt.to_timestamp()
    dias = rng.integers(40, 56, size=len(largo))
    largo["fecha_presentacion"] = (inicio_mes + pd.to_timedelta(dias, unit="D")).dt.date

    largo["periodo"] = largo["periodo"].astype(str).str.replace("-", "", regex=False)
    largo.insert(0, "id_declaracion", np.arange(1, len(largo) + 1))
    return largo.drop(columns="rubro_codigo")


def inyectar_alicuota_baja(decl: pd.DataFrame, excluir: set, rng: np.random.Generator):
    """Contribuyentes que aplican una alícuota menor a la vigente de su rubro.

    Recalcula impuesto_determinado con la alícuota reducida. Devuelve decl y etiquetas.
    """
    candidatos = np.array(sorted(set(decl["id_contribuyente"]) - excluir))
    n_anom = int(round(cfg.PCT_CONTRIBUYENTES_ALICUOTA_BAJA * decl["id_contribuyente"].nunique()))
    elegidos = rng.choice(candidatos, size=n_anom, replace=False)
    per = [str(p).replace("-", "") for p in periodos()]
    decl = decl.copy()
    etiquetas = []
    for cid in elegidos:
        inicio = int(rng.integers(cfg.ALICUOTA_MES_INICIO_MIN, cfg.ALICUOTA_MES_INICIO_MAX + 1))
        factor = rng.uniform(cfg.ALICUOTA_FACTOR_MIN, cfg.ALICUOTA_FACTOR_MAX)
        mask = (decl["id_contribuyente"] == cid) & (decl["periodo"] >= per[inicio])
        decl.loc[mask, "alicuota_aplicada"] = (decl.loc[mask, "alicuota_aplicada"] * factor).round(5)
        decl.loc[mask, "impuesto_determinado"] = (
            decl.loc[mask, "base_imponible"] * decl.loc[mask, "alicuota_aplicada"]
        ).round(2)
        etiquetas.append({
            "id_contribuyente": int(cid),
            "periodo_desde": per[inicio],
            "periodo_hasta": per[-1],
            "tipo_anomalia": "ALICUOTA_BAJA",
        })
    return decl, pd.DataFrame(etiquetas)


def generar_pagos(decl: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    n = len(decl)
    parcial = rng.random(n) < cfg.PROB_PAGO_PARCIAL_NORMAL
    factor = np.where(parcial, rng.uniform(0.6, 0.95, size=n), 1.0)
    atraso = np.where(parcial, rng.integers(5, 30, size=n), rng.integers(0, 3, size=n))
    fecha = pd.to_datetime(decl["fecha_presentacion"]) + pd.to_timedelta(atraso, unit="D")
    return pd.DataFrame({
        "id_pago": np.arange(1, n + 1),
        "id_contribuyente": decl["id_contribuyente"].to_numpy(),
        "periodo": decl["periodo"].to_numpy(),
        "fecha_pago": fecha.dt.date,
        "monto_pagado": (decl["impuesto_determinado"].to_numpy() * factor).round(2),
    })


def inyectar_pago_bajo(pagos: pd.DataFrame, decl: pd.DataFrame, excluir: set,
                       rng: np.random.Generator):
    """Contribuyentes que pagan sistemáticamente menos que el impuesto determinado.

    A diferencia del pago parcial legítimo (esporádico), acá el patrón se repite
    en la mayoría de los períodos desde un mes de inicio.
    """
    candidatos = np.array(sorted(set(pagos["id_contribuyente"]) - excluir))
    n_anom = int(round(cfg.PCT_CONTRIBUYENTES_PAGO_BAJO * pagos["id_contribuyente"].nunique()))
    elegidos = rng.choice(candidatos, size=n_anom, replace=False)
    per = [str(p).replace("-", "") for p in periodos()]

    impuesto = decl.set_index(["id_contribuyente", "periodo"])["impuesto_determinado"]
    pagos = pagos.copy()
    etiquetas = []
    for cid in elegidos:
        inicio = int(rng.integers(cfg.PAGO_MES_INICIO_MIN, cfg.PAGO_MES_INICIO_MAX + 1))
        factor_base = rng.uniform(cfg.PAGO_FACTOR_MIN, cfg.PAGO_FACTOR_MAX)
        idx = pagos.index[(pagos["id_contribuyente"] == cid) & (pagos["periodo"] >= per[inicio])]
        afectados = idx[rng.random(len(idx)) < cfg.PAGO_PROB_PERIODO]
        for i in afectados:
            imp = impuesto.loc[(cid, pagos.at[i, "periodo"])]
            factor = float(np.clip(factor_base + rng.normal(0, 0.05), 0.1, 0.95))
            pagos.at[i, "monto_pagado"] = round(imp * factor, 2)
            pagos.at[i, "fecha_pago"] = pagos.at[i, "fecha_pago"] + pd.Timedelta(days=int(rng.integers(0, 15)))
        etiquetas.append({
            "id_contribuyente": int(cid),
            "periodo_desde": per[inicio],
            "periodo_hasta": per[-1],
            "tipo_anomalia": "PAGO_BAJO",
        })
    return pagos, pd.DataFrame(etiquetas)


def inyectar_crisis_liquidez(pagos: pd.DataFrame, decl: pd.DataFrame, excluir: set,
                             rng: np.random.Generator):
    """CASO AMBIGUO (no anomalía): varios meses seguidos de pago parcial y luego
    el contribuyente regulariza pagando el mes siguiente impuesto + lo adeudado.
    """
    candidatos = np.array(sorted(set(pagos["id_contribuyente"]) - excluir))
    n = int(round(cfg.PCT_CRISIS_LIQUIDEZ * pagos["id_contribuyente"].nunique()))
    elegidos = rng.choice(candidatos, size=n, replace=False)
    per = [str(p).replace("-", "") for p in periodos()]
    impuesto = decl.set_index(["id_contribuyente", "periodo"])["impuesto_determinado"]
    pagos = pagos.copy()
    etiquetas = []
    for cid in elegidos:
        dur = int(rng.integers(cfg.CRISIS_DURACION_MIN, cfg.CRISIS_DURACION_MAX + 1))
        inicio = int(rng.integers(cfg.CRISIS_MES_INICIO_MIN, cfg.N_MESES - dur))
        deficit = 0.0
        for k in range(dur):
            p = per[inicio + k]
            i = pagos.index[(pagos["id_contribuyente"] == cid) & (pagos["periodo"] == p)][0]
            imp = impuesto.loc[(cid, p)]
            nuevo = round(imp * rng.uniform(cfg.CRISIS_FACTOR_MIN, cfg.CRISIS_FACTOR_MAX), 2)
            deficit += imp - nuevo
            pagos.at[i, "monto_pagado"] = nuevo
        p_reg = per[inicio + dur]
        i = pagos.index[(pagos["id_contribuyente"] == cid) & (pagos["periodo"] == p_reg)][0]
        pagos.at[i, "monto_pagado"] = round(impuesto.loc[(cid, p_reg)] + deficit, 2)
        etiquetas.append({
            "id_contribuyente": int(cid),
            "periodo_desde": per[inicio],
            "periodo_hasta": per[inicio + dur - 1],
            "tipo_caso": "CRISIS_LIQUIDEZ_REGULARIZA",
        })
    return pagos, pd.DataFrame(etiquetas)


def _fila_rectificativa(fila: pd.Series, nro: int, dias: int, rng: np.random.Generator) -> dict:
    nueva = fila.to_dict()
    nueva["base_imponible"] = round(
        fila["base_imponible"] * (1 + rng.uniform(-cfg.RECT_VARIACION_BASE, cfg.RECT_VARIACION_BASE)), 2
    )
    nueva["impuesto_determinado"] = round(nueva["base_imponible"] * fila["alicuota_aplicada"], 2)
    nueva["es_rectificativa"] = True
    nueva["nro_rectificativa"] = nro
    nueva["fecha_presentacion"] = fila["fecha_presentacion"] + pd.Timedelta(days=dias)
    return nueva


def agregar_rectificativas(decl: pd.DataFrame, excluir: set, rng: np.random.Generator):
    """Agrega filas de rectificativas.

    Normales: ~3% de las declaraciones tiene UNA rectificativa.
    Anomalía: contribuyentes con 2-4 rectificativas en el mismo período, repetido.
    Devuelve (declaraciones completas, etiquetas de la anomalía).
    """
    decl = decl.copy()
    decl["fecha_presentacion"] = pd.to_datetime(decl["fecha_presentacion"])
    per = [str(p).replace("-", "") for p in periodos()]

    # contribuyentes con la anomalía
    candidatos = np.array(sorted(set(decl["id_contribuyente"]) - excluir))
    n_anom = int(round(cfg.PCT_CONTRIBUYENTES_RECT_REPETIDAS * decl["id_contribuyente"].nunique()))
    anomalos = rng.choice(candidatos, size=n_anom, replace=False)
    inicios = {int(c): int(rng.integers(cfg.RECT_MES_INICIO_MIN, cfg.RECT_MES_INICIO_MAX + 1))
               for c in anomalos}

    nuevas, etiquetas = [], []
    for _, fila in decl.iterrows():
        cid = int(fila["id_contribuyente"])
        if cid in inicios:
            if fila["periodo"] >= per[inicios[cid]] and rng.random() < cfg.RECT_PROB_PERIODO:
                k = int(rng.integers(cfg.RECT_N_MIN, cfg.RECT_N_MAX + 1))
                dias = 0
                for nro in range(1, k + 1):
                    dias += int(rng.integers(3, 15))
                    nuevas.append(_fila_rectificativa(fila, nro, dias, rng))
        elif rng.random() < cfg.PROB_RECTIFICATIVA_NORMAL:
            nuevas.append(_fila_rectificativa(fila, 1, int(rng.integers(5, 31)), rng))

    for cid, ini in inicios.items():
        etiquetas.append({
            "id_contribuyente": cid,
            "periodo_desde": per[ini],
            "periodo_hasta": per[-1],
            "tipo_anomalia": "RECTIFICATIVAS_REPETIDAS",
        })

    completo = pd.concat([decl, pd.DataFrame(nuevas)], ignore_index=True)
    completo["fecha_presentacion"] = completo["fecha_presentacion"].dt.date
    completo = completo.sort_values(["id_contribuyente", "periodo", "nro_rectificativa"],
                                    ignore_index=True)
    completo["id_declaracion"] = np.arange(1, len(completo) + 1)
    return completo, pd.DataFrame(etiquetas)


def _quitar_filas(decl: pd.DataFrame, pagos: pd.DataFrame, pares: set):
    """Elimina declaraciones (todas sus rectificativas) y pagos de los pares (id, periodo)."""
    k_decl = decl["id_contribuyente"].astype(str) + "_" + decl["periodo"]
    k_pago = pagos["id_contribuyente"].astype(str) + "_" + pagos["periodo"]
    claves = {f"{c}_{p}" for c, p in pares}
    decl = decl[~k_decl.isin(claves)].reset_index(drop=True)
    pagos = pagos[~k_pago.isin(claves)].reset_index(drop=True)
    decl["id_declaracion"] = np.arange(1, len(decl) + 1)
    pagos["id_pago"] = np.arange(1, len(pagos) + 1)
    return decl, pagos


def aplicar_omisiones(decl, pagos, excluir: set, rng: np.random.Generator):
    """Anomalía: el contribuyente sigue activo pero deja de presentar varios meses seguidos."""
    per = [str(p).replace("-", "") for p in periodos()]
    candidatos = np.array(sorted(set(decl["id_contribuyente"]) - excluir))
    n = int(round(cfg.PCT_CONTRIBUYENTES_OMISION * decl["id_contribuyente"].nunique()))
    elegidos = rng.choice(candidatos, size=n, replace=False)
    pares, etiquetas = set(), []
    for cid in elegidos:
        dur = int(rng.integers(cfg.OMISION_DURACION_MIN, cfg.OMISION_DURACION_MAX + 1))
        inicio = int(rng.integers(cfg.OMISION_MES_INICIO_MIN, cfg.N_MESES - dur))
        for p in per[inicio:inicio + dur]:
            pares.add((int(cid), p))
        etiquetas.append({
            "id_contribuyente": int(cid),
            "periodo_desde": per[inicio],
            "periodo_hasta": per[inicio + dur - 1],
            "tipo_anomalia": "OMISION_PRESENTACIONES",
        })
    decl, pagos = _quitar_filas(decl, pagos, pares)
    return decl, pagos, pd.DataFrame(etiquetas)


def aplicar_ceses(decl, pagos, contrib, excluir: set, rng: np.random.Generator):
    """CASO AMBIGUO (no anomalía): deja de presentar para siempre, pero tiene fecha_baja."""
    per = [str(p).replace("-", "") for p in periodos()]
    candidatos = np.array(sorted(set(decl["id_contribuyente"]) - excluir))
    n = int(round(cfg.PCT_CESE_CON_BAJA * decl["id_contribuyente"].nunique()))
    elegidos = rng.choice(candidatos, size=n, replace=False)
    contrib = contrib.copy()
    pares, etiquetas = set(), []
    for cid in elegidos:
        inicio = int(rng.integers(cfg.CESE_MES_INICIO_MIN, cfg.CESE_MES_INICIO_MAX + 1))
        for p in per[inicio:]:
            pares.add((int(cid), p))
        baja = pd.Period(per[inicio], freq="M").to_timestamp().date()
        contrib.loc[contrib["id_contribuyente"] == cid, "fecha_baja"] = baja
        etiquetas.append({
            "id_contribuyente": int(cid),
            "periodo_desde": per[inicio],
            "periodo_hasta": per[-1],
            "tipo_caso": "CESE_CON_BAJA",
        })
    decl, pagos = _quitar_filas(decl, pagos, pares)
    return decl, pagos, contrib, pd.DataFrame(etiquetas)


def generar() -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(cfg.SEED)
    contrib = generar_contribuyentes(rng)
    base_normal = generar_base_imponible(contrib, rng)
    base, etiq_caida = inyectar_caida_brusca(base_normal, rng)
    decl, etiq_alic = inyectar_alicuota_baja(
        generar_declaraciones(base, contrib, rng), set(etiq_caida["id_contribuyente"]), rng
    )
    pagos = generar_pagos(decl, rng)

    ya = set(etiq_caida["id_contribuyente"]) | set(etiq_alic["id_contribuyente"])
    pagos, etiq_pago = inyectar_pago_bajo(pagos, decl, ya, rng)
    ya |= set(etiq_pago["id_contribuyente"])

    decl, etiq_rect = agregar_rectificativas(decl, ya, rng)
    ya |= set(etiq_rect["id_contribuyente"])

    # casos ambiguos: contribuyentes legítimos, distintos de todos los anómalos
    pagos, crisis = inyectar_crisis_liquidez(pagos, decl[decl["nro_rectificativa"] == 0], ya, rng)
    ya_amb = set(crisis["id_contribuyente"])

    # omisiones (anomalía) y ceses con baja (ambiguo): se aplican al final porque borran filas
    decl, pagos, etiq_omision = aplicar_omisiones(decl, pagos, ya | ya_amb, rng)
    ya |= set(etiq_omision["id_contribuyente"])
    decl, pagos, contrib, ceses = aplicar_ceses(decl, pagos, contrib, ya | ya_amb, rng)

    etiquetas = pd.concat([etiq_caida, etiq_alic, etiq_pago, etiq_rect, etiq_omision],
                          ignore_index=True)
    ambiguos = pd.concat([crisis, ceses], ignore_index=True)
    return {
        "contribuyentes": contrib,
        "alicuotas_rubro": tabla_alicuotas(),
        "declaraciones": decl,
        "pagos": pagos,
        "etiquetas_anomalias": etiquetas,
        "etiquetas_casos_ambiguos": ambiguos,
    }
