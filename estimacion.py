"""Respuesta del riesgo corporativo argentino al riesgo país. Ejecutar después de analisis.py."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

base = Path(__file__).resolve().parent
panel = pd.read_csv(base / "semanas.csv", parse_dates=["viernes"]).set_index("viernes")
x = panel["cambio_EMBI"]
y = panel["cambio_General"]
X = pd.DataFrame({"suba": x.clip(lower=0), "baja": x.clip(upper=0)})
resultados = []


def estimar(nombre, respuesta, variables):
    modelo = sm.OLS(respuesta, sm.add_constant(variables), missing="drop").fit(
        cov_type="HAC", cov_kwds={"maxlags": 2, "use_correction": True}, use_t=True)
    # El contraste suma, cuando corresponde, la pendiente actual y la rezagada.
    suba = 100 * modelo.params.index.str.startswith("suba")
    baja = 100 * modelo.params.index.str.startswith("baja")
    for concepto, pesos in [("Suba", suba), ("Baja", -baja), ("Asimetría", suba - baja)]:
        prueba = modelo.t_test(pesos)
        inferior, superior = prueba.conf_int()[0]
        resultados.append([nombre, concepto, int(modelo.nobs), prueba.effect.item(), inferior, superior])
    return modelo


principal = estimar("General", y, X)
estimar("Acumulado con rezago", y, X.join(X.shift(1).add_suffix("_previa")))
comunes = panel.filter(like="cambio_").dropna()
modelos = {}
for sector in ["General", "Energia", "Bancos", "Otros"]:
    modelos[sector] = estimar(sector + " (fechas comunes)", comunes["cambio_" + sector], X.loc[comunes.index])

# Retirar solo esos cambios semanales, conservando los cierres para las semanas siguientes.
fechas_destacadas = {"2025-09-12": "12 sep. 2025", "2026-11-20": "20 nov. 2026"}
restantes = X.index.difference(pd.to_datetime(list(fechas_destacadas)))
robustez = estimar("Sin las dos semanas señaladas", y.loc[restantes], X.loc[restantes])

pd.DataFrame(resultados, columns=["modelo", "contraste", "semanas", "pb", "ic95_inf", "ic95_sup"]).to_csv(
    base / "estimaciones.csv", index=False, float_format="%.3f")

# Dos recortes de la muestra para observar cuánto cambian las pendientes.
for etiqueta, incluir in {
    "Sin septiembre-octubre de 2025": (X.index < "2025-09-01") | (X.index >= "2025-11-01"),
    "Movimientos menores a 100 pb": x.abs() < 100,
}.items():
    m = sm.OLS(y[incluir], sm.add_constant(X[incluir]), missing="drop").fit()
    print(f"{etiqueta}: n={int(m.nobs)}, suba={100*m.params.suba:.2f}, baja={-100*m.params.baja:.2f} pb")


plt.rcParams.update({"font.family": "STIXGeneral", "font.size": 11, "pdf.fonttype": 42,
                     "axes.linewidth": 0.7, "axes.spines.top": False, "axes.spines.right": False})
figuras = base / "figuras"
figuras.mkdir(exist_ok=True)


def graficar(ax, soberano, corporativo, modelo):
    ax.axhline(0, color="0.8", lw=0.6)
    ax.axvline(0, color="0.8", lw=0.6)
    ax.scatter(soberano, corporativo, facecolor="white", edgecolor="black", s=13, linewidth=0.6)
    for lado, extremo in [("baja", soberano.min()), ("suba", soberano.max())]:
        tramo = np.array([0, extremo])
        ax.plot(tramo, modelo.params.const + modelo.params[lado] * tramo, color="black", lw=1.25)
    ax.set(xlim=(-450, 350), xlabel="Cambio semanal del riesgo país (pb)")


def destacar(ax, x_noviembre=55):
    for (fecha, dia), posicion in zip(fechas_destacadas.items(), [(174, -67), (x_noviembre, 111)]):
        punto = (x.loc[fecha], y.loc[fecha])
        etiqueta = f"{dia}  ·  {punto[1]:+.0f} pb"
        ax.scatter(*punto, s=25, color="black", zorder=4)
        ax.annotate(etiqueta, punto, xytext=posicion, ha="center", va="center",
                    fontsize=11, fontweight="bold", bbox={"fc": "white", "ec": "none", "pad": 1},
                    arrowprops={"arrowstyle": "-", "lw": 0.8, "shrinkB": 4})


def rotular(ax, titulo, modelo):
    ax.set_title(titulo, weight="bold", fontsize=12, pad=7)
    for lado, shock, lugar, alineacion in [("baja", -100, 0, "left"), ("suba", 100, 1, "right")]:
        efecto = f"{shock:+d} pb → {shock * modelo.params[lado]:+.1f} pb".replace(".", ",").replace("-", "−")
        ax.text(lugar, 1.07, efecto, transform=ax.transAxes, ha=alineacion, fontsize=11)


fig, ax = plt.subplots(figsize=(8.1, 4.6))
graficar(ax, x, y, principal)
ax.set(ylim=(-110, 132), ylabel="Cambio del riesgo corporativo (pb)")
destacar(ax)
fig.tight_layout()
fig.savefig(base / "respuesta_semanal.png", dpi=220)

# Los tres sectores comparten semanas, ejes y escala. Las etiquetas usan las pendientes estimadas.
sectores = [("Energia", "Energía"), ("Bancos", "Bancos"), ("Otros", "Otros")]
for sector, titulo in sectores:
    modelo = modelos[sector]
    fig, ax = plt.subplots(figsize=(8, 2.8))
    graficar(ax, comunes["cambio_EMBI"], comunes["cambio_" + sector], modelo)
    ax.set(ylim=(-155, 155), yticks=[-100, 0, 100], ylabel="Cambio del riesgo\nsectorial (pb)")
    rotular(ax, titulo, modelo)
    fig.tight_layout()
    fig.savefig(base / f"riesgo_{sector.lower()}.png", dpi=220)

# La figura del trabajo usa la misma escala en los cuatro paneles.
fig, ejes = plt.subplots(4, 1, figsize=(7.45, 8.45), sharex=True, sharey=True)
for letra, ax, (serie, titulo) in zip("ABCD", ejes, [("General", "General"), *sectores]):
    muestra = panel if serie == "General" else comunes
    modelo = principal if serie == "General" else modelos[serie]
    referencia = ax.axline((0, 0), slope=1, color="0.47", lw=1.1, ls=":", zorder=0)
    graficar(ax, muestra["cambio_EMBI"], muestra["cambio_" + serie], modelo)
    ax.set(ylim=(-155, 155), yticks=[-100, 0, 100], xlabel="")
    rotular(ax, f"{letra}. {titulo}", modelo)
destacar(ejes[0], x_noviembre=-25)
ejes[0].legend([ejes[0].lines[-1], referencia], ["Respuesta estimada", "Cambio uno a uno"],
               loc="upper left", frameon=False, fontsize=10, handlelength=3)
ejes[-1].set_xlabel("Cambio semanal del riesgo país (pb)")
fig.supylabel("Cambio semanal del riesgo corporativo (pb)", fontsize=11, x=0.018)
fig.subplots_adjust(top=0.95, bottom=0.069, left=0.12, right=0.975, hspace=0.35)
fig.savefig(base / "respuesta_por_sector.png", dpi=260)
fig.savefig(figuras / "respuesta_por_sector.pdf")

# Se compara la regresión de 120 semanas con el ajuste original.
fig, ax = plt.subplots(figsize=(7.3, 4.0))
graficar(ax, x.loc[restantes], y.loc[restantes], robustez)
ax.set(ylim=(-110, 115), ylabel="Cambio del riesgo corporativo (pb)")
ax.lines[-1].set_label("Sin las dos semanas (120)")
for lado, extremo in [("baja", x.min()), ("suba", x.max())]:
    tramo = np.array([0, extremo])
    ax.plot(tramo, principal.params.const + principal.params[lado] * tramo,
            color="0.35", lw=1.3, ls="--", label="Muestra completa (122)" if lado == "baja" else None)
ax.legend(frameon=False, loc="upper left", fontsize=10, handlelength=3)
fig.tight_layout()
fig.savefig(base / "robustez.png", dpi=240)
fig.savefig(figuras / "robustez.pdf")
