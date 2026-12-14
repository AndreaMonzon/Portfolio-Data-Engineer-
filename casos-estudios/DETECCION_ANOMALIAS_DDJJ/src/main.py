"""Genera el dataset sintético y lo guarda en data/sintetico/."""
import config as cfg
from generador import generar


def guardar(df, nombre):
    cfg.RUTA_SALIDA.mkdir(parents=True, exist_ok=True)
    try:
        df.to_parquet(cfg.RUTA_SALIDA / f"{nombre}.parquet", index=False)
    except ImportError:  # sin pyarrow: caer a CSV
        df.to_csv(cfg.RUTA_SALIDA / f"{nombre}.csv", index=False)


if __name__ == "__main__":
    tablas = generar()
    for nombre, df in tablas.items():
        guardar(df, nombre)
        print(f"{nombre:22s} {len(df):>8,d} filas")
    print(f"\nSalida en: {cfg.RUTA_SALIDA}")
