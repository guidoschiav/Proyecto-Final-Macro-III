"""Riesgo corporativo argentino y EMBI, en puntos básicos."""
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

base = Path(__file__).resolve().parent
datos = base / "datos"
indices = pd.read_csv(datos / "indices_51144.csv", parse_dates=["Date"])
embi = pd.read_csv(datos / "embi_5293.csv", parse_dates=["Date"])
ruedas = pd.read_csv(datos / "operaciones_41886.csv.gz", usecols=["Date", "volume"],
                     parse_dates=["Date"])

# Conservar el período original y tomar la última rueda de cada semana completa.
fechas = ruedas.loc[ruedas.volume > 0, "Date"].drop_duplicates().sort_values()
cierres = fechas.set_axis(fechas).resample("W-FRI").max()
fin = min(fechas.max(), indices.Date.max(), embi.Date.max())
cierres = cierres.loc["2024-08-02":fin].rename("cierre")

# Usamos la referencia de mercado publicada por Alphacast, sin reponderar los bonos.
niveles = indices.pivot(index="Date", columns="Sector", values="z_mvtrue_bps")
riesgo = embi.loc[embi.country == "Argentina"].set_index("Date")
niveles["EMBI"] = 100 * riesgo["EMBI Global Diversified Subindices"]
niveles = niveles.reindex(cierres).set_axis(cierres.index)
niveles = niveles[["EMBI", "General", "Energia", "Bancos", "Otros"]]
cambios = niveles.diff()
comunes = cambios.dropna()

panel = pd.concat([cierres, niveles, cambios.add_prefix("cambio_")], axis=1)
panel.to_csv(base / "semanas.csv", index_label="viernes", float_format="%.3f")
detalle = indices.loc[indices.Date.isin(cierres), [
    "Date", "Sector", "z_mvtrue_bps", "n", "n_issuers", "dur_mod_yrs", "quality_flag"]]
detalle.to_csv(base / "semanas_sector.csv", index=False)


def por_tramo(muestra):
    # Cada fila es una semana. Los promedios se toman a través del tiempo.
    x = muestra["EMBI"]
    tramo = pd.cut(x.abs(), [0, 25, 50, 100, float("inf")], right=False,
                   labels=["<25", "25 a <50", "50 a <100", "100 o más"]).rename("tramo_pb")
    sentido = x.gt(0).map({True: "Sube", False: "Baja"}).rename("sentido")
    grupo = muestra.loc[x != 0].groupby([tramo, sentido], observed=True)
    return pd.concat([grupo.size().rename("semanas"), grupo.mean()], axis=1)


por_tramo(cambios[["EMBI", "General"]].dropna()).to_csv(base / "resumen.csv", float_format="%.3f")
por_tramo(comunes).to_csv(base / "resumen_sector.csv", float_format="%.3f")

plt.rcParams.update({"font.family": "STIXGeneral", "font.size": 11, "pdf.fonttype": 42,
                     "axes.linewidth": 0.7, "axes.spines.top": False, "axes.spines.right": False})
figuras = base / "figuras"
figuras.mkdir(exist_ok=True)
fig, ax = plt.subplots(figsize=(7.3, 3.7))
ax.plot(cierres, niveles.EMBI, label="Riesgo país (EMBI)", color="black", lw=1.2)
ax.plot(cierres, niveles.General, label="Riesgo corporativo argentino", color="0.28", lw=1.4, ls="--")
ax.set_ylabel("Spread en puntos básicos")
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 5, 9]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
ax.set_xlim(cierres.iloc[0], cierres.iloc[-1])
ax.set_ylim(0, 1700)
ax.legend(frameon=False, loc="upper right", fontsize=10, handlelength=3)
fig.tight_layout()
fig.savefig(base / "niveles.png", dpi=240)
fig.savefig(figuras / "niveles.pdf")
