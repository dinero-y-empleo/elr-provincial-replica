# -*- coding: utf-8 -*-
"""
Dibuja las seis figuras del artículo, en escala de grises, todas de 16 cm de ancho y con la
misma tipografía.

No corre el modelo: grafica los archivos de resultados/ y de pba/. Donde hay una fórmula de
reposo, dibuja la fórmula como línea y las corridas como marcas encima.

    figura_1.png   esquema del modelo: la provincia, los desocupados, los contribuyentes y la
                   Nación (sin datos)
    figura_2.png   resultados/casos/D2.csv, resultados/robustez_resumen.csv,
                   resultados/barridos/barridos.csv (barrido A) y resultados/circulacion/resumen.csv
    figura_3.png   resultados/barridos/barridos.csv (barrido C)
    figura_4.png   resultados/recesion/S12.csv, U12.csv, M12.csv y D12.csv
    figura_5.png   resultados/barridos/barridos.csv (barridos A y D), las dos trayectorias de
                   resultados/barridos/ y resultados/casos/D1.csv
    figura_6.png   pba/serie_trimestral.csv y pba/datos_2024.csv

Los títulos, las notas y las fuentes no van dentro de las imágenes: están en el artículo.

Uso, desde esta carpeta, después de correr replica.py:
    python -B -X utf8 figuras.py [carpeta de salida]
Sin argumento escribe en figuras/.

Necesita matplotlib, numpy, pandas y Pillow. La tipografía (STIX) viene con matplotlib. Cada
archivo sale de 6,3 pulgadas (16 cm) de ancho, a 400 puntos por pulgada y en escala de grises
de 8 bits. Las de la carpeta figuras/ son las del artículo; se dibujaron con matplotlib 3.11.2
y Pillow 13.0.0. Con matplotlib 3.11.2 salieron con los mismos píxeles en tres entornos: en
Linux con Python 3.13 y con Python 3.14, las dos veces con Pillow 13.0.0, y en Windows 11 con
Python 3.12 y Pillow 12.3.0; el archivo PNG puede no ser igual byte a byte. Con otras
versiones, o con un matplotlib que no sea el que se distribuye en PyPI, pueden cambiar algunos
píxeles, sobre todo en las letras.
"""
import csv
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib

if "matplotlib.pyplot" not in sys.modules:
    matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch, Polygon
from matplotlib.ticker import FuncFormatter, MultipleLocator

AQUI = Path(__file__).resolve().parent
CARPETA = AQUI                             # la carpeta del paquete

ANCHO = 6.3                                # pulgadas: 16 cm
GRANDE, CHICO = 9, 8                       # puntos: nombres y ejes; leyendas, anotaciones y marcas de los ejes
TINTA, GRIS, GRIS_OSCURO, GRIS_CLARO, GRIS_TEXTO = "0", "0.45", "0.25", "0.66", "0.3"
EJE, GRILLA, GRIS_BANDA, GRIS_RAYA, GRIS_FONDO = "0.25", "0.88", "0.81", "0.66", "0.90"
ESTILO = {
    "font.family": "STIXGeneral", "mathtext.fontset": "stix",
    "font.size": GRANDE, "axes.labelsize": GRANDE, "axes.titlesize": GRANDE,
    "legend.fontsize": CHICO, "legend.title_fontsize": GRANDE, "xtick.labelsize": CHICO, "ytick.labelsize": CHICO,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6, "axes.edgecolor": EJE,
    "xtick.direction": "out", "ytick.direction": "out", "xtick.color": EJE, "ytick.color": EJE,
    "xtick.labelcolor": TINTA, "ytick.labelcolor": TINTA,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 3, "ytick.major.size": 3,
    "xtick.minor.width": 0.5, "xtick.minor.size": 2,
    "lines.linewidth": 1.0, "lines.markersize": 4.5, "hatch.linewidth": 0.5, "legend.frameon": False,
    "figure.dpi": 100, "savefig.dpi": 400, "savefig.bbox": "standard",
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
}
coma = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))

# Los mismos nombres en todas las figuras, que son los del texto del artículo
POOL = r"$\mathit{pool}$"
VALOR = "Salario del programa / salario en pesos"
HORAS = "Horas pagadas en pesos"
N_FD = "Obligación fija, participación con descuento"
N_PR = "Obligación proporcional"
N_FL = "Obligación fija, salario en pesos flexible"
N_SIN_REPOSO = "Obligación fija, se ofrecen todos: sin valor de reposo"
N_CIRC = "Con 25% de la moneda circulando: a la par"
# Parámetros de las corridas que se grafican (los del artículo)
A_HORAS, THETA, T_REF, W_M, G_PARTIDA, THETA_P_MOTOR = 200.0, 0.2, 60.0, 1.0, 30.0, 0.4


def estilo():
    plt.rcdefaults()
    plt.rcParams.update(ESTILO)


def comprobado(carpeta, relativo):
    """Ruta de un archivo de datos del paquete."""
    ruta = Path(carpeta or CARPETA) / relativo
    if not ruta.is_file():
        raise SystemExit(f"Falta {relativo}: hay que correr replica.py antes de dibujar.")
    return ruta


def leer(carpeta, nombre):
    with open(comprobado(carpeta, "resultados/" + nombre), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def tabla(carpeta, relativo):
    return pd.read_csv(comprobado(carpeta, relativo))


def serie(filas, barrido, diseno, columna, solo=None):
    """(valores del parámetro, valores de la columna) de las corridas de un barrido y un diseño."""
    xs, ys = [], []
    for f in filas:
        if f["barrido"] == barrido and f["diseno"] == diseno and (solo is None or f["termina"] == solo):
            xs.append(float(f["valor"]))
            ys.append(float(f[columna]))
    return xs, ys


def ejes(ax, xlabel, ylabel, letra, grilla=False, dx=-0.02):
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.xaxis.set_major_formatter(coma)
    ax.yaxis.set_major_formatter(coma)
    if grilla:
        ax.grid(axis="y", color=GRILLA, linewidth=0.5, linestyle="-")
        ax.set_axisbelow(True)
    ax.text(dx, 1.06, letra, transform=ax.transAxes, fontsize=GRANDE, fontweight="bold", va="bottom", ha="right")


def nombre(ax, x, y, texto, ha="center", va="center", color=TINTA, chico=True, **kw):
    """Nombre de una serie escrito junto a ella."""
    return ax.text(x, y, texto, fontsize=CHICO if chico else GRANDE, color=color, ha=ha, va=va, linespacing=1.15, **kw)


def guardar(fig, ruta):
    """Guarda la figura en PNG, a 400 puntos por pulgada, y la deja en escala de grises de 8 bits."""
    from PIL import Image
    ruta = Path(ruta)
    fig.savefig(ruta)
    with Image.open(ruta) as imagen:
        gris = imagen.convert("L")
    gris.save(ruta, dpi=(400, 400))
    return ruta


# ---------------------------------------------------------------------------------------- figura 1
def figura_1(carpeta=None):
    """Esquema del modelo: quién emite cada moneda, quién la recibe y quién la necesita. No usa datos."""
    estilo()
    NEGRO, GRIS_EFECTO = "#1A1A1A", "#7A7A7A"
    LLENA, TRAZOS, PUNTOS = "-", (0, (5, 2.5)), (0, (1, 2.2))
    ALTO = 7.25
    fig = plt.figure(figsize=(ANCHO, ANCHO * ALTO / 10.0))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, ALTO)
    ax.axis("off")

    def caja(cx, cy, ancho, alto, titulo, texto, fondo="#EFEFEF"):
        ax.add_patch(FancyBboxPatch((cx - ancho / 2, cy - alto / 2), ancho, alto,
                                    boxstyle="round,pad=0,rounding_size=0.12", fc=fondo, ec=NEGRO, lw=1.0))
        ax.text(cx, cy + alto / 2 - 0.27, titulo, ha="center", va="center", fontsize=GRANDE, fontweight="bold", color=NEGRO)
        ax.text(cx, cy - 0.2, texto, ha="center", va="center", fontsize=CHICO, color=NEGRO, linespacing=1.25)

    def flecha(desde, hasta, trazo, color=NEGRO, grosor=1.2, punta=0.27, ancho=0.17):
        """La línea lleva el trazo; la punta se dibuja aparte, llena, para que no la deforme el trazo."""
        (x0, y0), (x1, y1) = desde, hasta
        largo = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / largo, (y1 - y0) / largo
        xb, yb = x1 - punta * ux, y1 - punta * uy
        ax.add_line(Line2D([x0, xb], [y0, yb], color=color, lw=grosor, ls=trazo, solid_capstyle="butt", dash_capstyle="butt", zorder=2))
        ax.add_patch(Polygon([(x1, y1), (xb - 0.5 * ancho * uy, yb + 0.5 * ancho * ux), (xb + 0.5 * ancho * uy, yb - 0.5 * ancho * ux)],
                             closed=True, fc=color, ec=color, lw=0.3, zorder=3))

    def rotulo(x, y, texto, ha, color=NEGRO):
        ax.text(x, y, texto, ha=ha, va="center", fontsize=CHICO, color=color, linespacing=1.25)

    # Las cuatro cajas: los dos emisores, quién recibe la moneda provincial y quién la necesita
    caja(5.0, 6.55, 3.4, 1.05, "Provincia", "paga el programa en su moneda\ny cobra la obligación sólo en ella")
    caja(1.75, 3.35, 3.2, 1.2, "Desocupados", "sus horas no tienen\ncomprador en pesos")
    caja(8.25, 3.35, 3.2, 1.2, "Contribuyentes", "deben la obligación y\ntienen ingresos en pesos")
    caja(5.0, 0.68, 3.4, 1.05, "Nación", "compra $g$ horas y grava\nel ingreso en pesos", fondo="#DCDCDC")

    # Provincia y desocupados: horas por salario del programa
    flecha((3.72, 6.02), (1.25, 3.97), LLENA)
    flecha((1.85, 3.97), (4.32, 6.02), PUNTOS)
    rotulo(2.02, 5.18, "programa: $H^U$ horas,\na $w_M$ por hora", "right")

    # Contribuyentes y provincia: la obligación, y el trabajo por la moneda que no consiguen comprar
    flecha((8.62, 3.97), (6.42, 6.02), LLENA)
    rotulo(7.95, 5.18, "obligación $\\bar{T}$", "left")
    flecha((7.42, 3.97), (5.22, 6.02), PUNTOS)
    flecha((5.82, 6.02), (8.02, 3.97), LLENA)
    rotulo(6.42, 4.52, "por la moneda que falta:" "\n$H^D$ horas, a $w_M$ por hora", "right")

    # Reventa: moneda provincial por pesos, al tipo de cambio
    flecha((3.4, 3.58), (6.6, 3.58), LLENA)
    rotulo(5.0, 3.77, "reventa de la moneda", "center")
    flecha((6.6, 3.12), (3.4, 3.12), TRAZOS)
    rotulo(5.0, 2.92, "pesos, al tipo de cambio $e$", "center")

    # La Nación: gasta y cobra en pesos. De ella dependen las dos condiciones de la paridad
    flecha((6.75, 0.98), (8.72, 2.73), TRAZOS)
    flecha((7.92, 2.73), (6.2, 1.22), TRAZOS)
    rotulo(8.05, 1.62, "gasto $g$ e impuesto $\\theta$,\nen pesos", "left")
    flecha((3.28, 0.75), (1.28, 2.73), LLENA, color=GRIS_EFECTO, grosor=2.6, punta=0.34, ancho=0.3)
    rotulo(2.0, 1.48, "1. si baja $g$, quedan más\nhoras sin comprador", "right", color="#4D4D4D")
    flecha((2.3, 2.73), (3.85, 1.22), TRAZOS, color=GRIS_EFECTO)
    rotulo(3.32, 2.3, "2. si grava también\nel ingreso del programa", "left", color="#4D4D4D")

    # Qué lleva cada flecha
    for y, trazo, texto, color, grosor in ((7.02, LLENA, "moneda provincial", NEGRO, 1.2), (6.74, TRAZOS, "pesos", NEGRO, 1.2),
                                          (6.46, PUNTOS, "horas de trabajo", NEGRO, 1.2), (6.18, LLENA, "efecto, no pago", GRIS_EFECTO, 2.6)):
        ax.add_line(Line2D([0.15, 0.8], [y, y], color=color, lw=grosor, ls=trazo))
        ax.text(0.92, y, texto, ha="left", va="center", fontsize=CHICO, color=NEGRO)
    return fig


# ---------------------------------------------------------------------------------------- figura 2
def circulando(carpeta):
    """Corridas con circulación que terminan a la par con una obligación menor que el pool."""
    C = tabla(carpeta, "resultados/circulacion/resumen.csv")
    C = C[(C["circ"] == 0.25) & (C["Tbar"] < C["U"] - 1e-6) & ((C["rho"] - 1).abs() < 1e-6) & (C["termina"] == "reposo")]
    puntos = sorted({(round(float(t / u), 6), round(float(r), 6)) for t, u, r in zip(C["Tbar"], C["U"], C["rho"])})
    assert [p[0] for p in puntos] == [0.8, 0.857143, 0.9], puntos
    return puntos


def barra_sin_reposo(ax, desde, hasta, y):
    ax.plot([desde, hasta], [y, y], color=TINTA, lw=3.2, solid_capstyle="butt", zorder=3)


def figura_2(carpeta=None):
    """El precio que fija la provincia (paneles a y b) y la obligación que lo sostiene (paneles c y d)."""
    estilo()
    filas = leer(carpeta, "barridos/barridos.csv")
    D2 = tabla(carpeta, "resultados/casos/D2.csv")
    ROB = tabla(carpeta, "resultados/robustez_resumen.csv")
    fig = plt.figure(figsize=(ANCHO, 6.3), layout="constrained")
    arriba, abajo = fig.subfigures(2, 1, height_ratios=[2.75, 3.55])     # cada fila se arma por separado
    p, q = arriba.subplots(1, 2)
    a, b = abajo.subplots(1, 2)

    # (a) el precio de la moneda en la reventa va al precio al que la provincia la entrega (una hora por unidad)
    d = D2[D2["t"] >= 51].copy()
    d["x"] = d["t"] - 50                                       # períodos desde que empieza a circular la moneda
    assert abs(float(d["rho"].iloc[0]) - 0.5) < 1e-9 and float(d["rho"].max()) <= 1.0 and abs(float(d["rho"].iloc[-1]) - 1.0) < 1e-6
    assert float((d["pfM"] - d["rho"]).abs().max()) < 1e-9     # la provincia entrega la unidad por una hora: el precio en horas es rho
    llega = int(d.loc[d["rho"] >= 0.99, "x"].iloc[0])          # primer período con 99% del precio de la provincia
    v = d[d["x"] <= 800]
    p.axhline(1.0, color=GRIS, lw=1.1, ls=(0, (5, 2.5)), zorder=2)
    p.plot(v["x"], v["pfM"], color=TINTA, lw=1.5, zorder=3)
    p.plot([llega], [float(d.loc[d["x"] == llega, "pfM"].iloc[0])], ls="none", marker="o", mfc="white", mec=TINTA, ms=5.0, zorder=5)
    nombre(p, 790, 1.03, "precio al que la provincia la entrega", ha="right", va="bottom")
    nombre(p, 150, 0.66, "precio en la reventa", ha="left", va="top")
    nombre(p, 22, 0.44, "arranca\na la mitad", ha="left", va="top")
    p.annotate("99%% a los %d períodos" % llega, xy=(llega, 0.985), xytext=(llega + 20, 0.80), fontsize=CHICO, ha="left", va="top",
               arrowprops=dict(arrowstyle="-", color=GRIS, lw=0.6, shrinkA=1, shrinkB=3))
    p.set_xlim(0, 800)
    p.set_ylim(0, 1.22)
    p.set_xticks(range(0, 801, 200))
    p.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ejes(p, "Períodos desde que circula la moneda", "Precio de la moneda\n(horas de trabajo por unidad)", "(a)", dx=-0.04)

    # (b) si la provincia la entrega a otro precio, la reventa termina en ese precio
    base = ROB[(ROB["caso"] == "D1") & (ROB["rho_inicial"] == 1) & (ROB["n"] == 0) & (ROB["termina"] == "reposo")]
    puntos = []
    for precio, bloque in ((0.25, "E-1"), (1.0, "referencia"), (2.0, "E-1")):
        f = base[(base["bloque"] == bloque) & ((base["pgM"] - precio).abs() < 1e-12)]
        assert len(f) == 1 and abs(float(f["rho"].iloc[0]) - 1.0) < 1e-9 and abs(float(f["E"].iloc[0]) - 150.0) < 1e-6 and abs(float(f["HU"].iloc[0]) - 50.0) < 1e-6
        puntos.append((precio, float(f["pfM"].iloc[0])))
    q.plot([0, 2.3], [0, 2.3], color=TINTA, lw=1.2, zorder=2)
    q.plot([x for x, _ in puntos], [y for _, y in puntos], ls="none", marker="o", ms=6.2, mfc=TINTA, mec="white", mew=0.9, zorder=4)
    nombre(q, 2.25, 0.62, "en reposo, la reventa paga\nlo que fijó la provincia", ha="right", va="center")
    q.set_xlim(0, 2.3)
    q.set_ylim(0, 2.3)
    q.set_xticks([0.25, 1, 2])
    q.set_yticks([0.25, 1, 2])
    ejes(q, "Precio al que la provincia la entrega\n(horas por unidad)", "Precio en la reventa, en reposo\n(horas por unidad)", "(b)", dx=-0.04)

    z = lambda xs: [x / 20.0 for x in xs]
    zs = np.linspace(0.2, 1.6, 281)
    x_fd, rho_fd = serie(filas, "A", "FD", "rho")
    x_pr, rho_pr = serie(filas, "A", "PR", "rho")
    x_col, _ = serie(filas, "A", "FT", "rho", solo="colapso")
    x_ft, rho_ft = serie(filas, "A", "FT", "rho", solo="reposo")
    assert max(z(x_col)) < 1.0 < min(z(x_ft)) and set(rho_ft) == {1.0}

    # (c) cuánto vale el salario del programa: la fórmula, min(1, obligación/pool), y las corridas encima
    a.plot(zs, np.minimum(1.0, zs), color=TINTA, lw=1.2, zorder=2)
    a.plot(z(x_fd), rho_fd, ls="none", marker="o", mfc="white", mec=TINTA, ms=5.4, zorder=4)
    a.plot(z(x_pr), rho_pr, ls="none", marker="s", mfc=GRIS, mec=GRIS, ms=2.3, zorder=5)
    c = circulando(carpeta)
    a.plot([p[0] for p in c], [p[1] for p in c], ls="none", marker="D", mfc="white", mec=GRIS_OSCURO, ms=4.6, mew=0.9, zorder=6)
    barra_sin_reposo(a, 0.2, 1.0, 0.03)
    a.axvline(1.0, color=GRIS, lw=0.7, ls=":", zorder=1)
    nombre(a, 1.33, 1.045, "a la par", va="bottom")
    nombre(a, 0.96, 0.30, "vale lo que la\nobligación cubre\ndel " + POOL, ha="right", va="center")
    nombre(a, 0.74, 1.0, "con 25% de la\nmoneda circulando", ha="right")
    a.set_ylim(0, 1.13)
    a.set_xlim(0.1, 1.7)
    a.set_xticks([0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6])
    ejes(a, "Obligación / " + POOL, VALOR, "(c)")

    # (d) cuántas horas del pool contrata el programa
    _, hu_fd = serie(filas, "A", "FD", "HU")
    _, hu_pr = serie(filas, "A", "PR", "HU")
    b.plot(zs, 50.0 * np.minimum(1.0, zs), color=TINTA, lw=1.2, zorder=2)
    b.plot([0.2, 1.6], [50.0, 50.0], color=GRIS, lw=1.2, ls=(0, (5, 2.5)), zorder=2)
    b.plot(z(x_fd), hu_fd, ls="none", marker="o", mfc="white", mec=TINTA, ms=5.4, zorder=4)
    b.plot(z(x_pr), hu_pr, ls="none", marker="s", mfc=GRIS, mec=GRIS, ms=2.3, zorder=5)
    b.axvline(1.0, color=GRIS, lw=0.7, ls=":", zorder=1)
    nombre(b, 0.96, 55.6, "proporcional: entran todas,\na un salario menor", ha="right", va="center")
    nombre(b, 0.97, 9.0, "fija, con descuento:" "\nentran menos horas", ha="right", va="center")
    b.set_ylim(0, 60)
    b.set_xlim(0.1, 1.7)
    b.set_xticks([0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6])
    ejes(b, "Obligación / " + POOL, "Horas del " + POOL + " que contrata el programa", "(d)")
    abajo.legend(handles=[Line2D([], [], ls="none", marker="o", mfc="white", mec=TINTA, ms=5.4, label=N_FD),
                        Line2D([], [], ls="none", marker="s", mfc=GRIS, mec=GRIS, ms=3.2, label=N_PR),
                        Line2D([], [], color=TINTA, lw=3.2, label=N_SIN_REPOSO),
                        Line2D([], [], ls="none", marker="D", mfc="white", mec=GRIS_OSCURO, ms=4.6, mew=0.9, label=N_CIRC)],
               loc="outside lower center", ncol=2, handlelength=2.0, columnspacing=1.6)
    return fig


# ---------------------------------------------------------------------------------------- figura 3
def figura_3(carpeta=None):
    """El gasto nacional: valor del salario del programa y tipo de cambio."""
    estilo()
    filas = leer(carpeta, "barridos/barridos.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(ANCHO, 3.6), layout="constrained")
    gs = np.linspace(22.0, 38.0, 801)
    pool = A_HORAS - gs / THETA                                             # horas sin comprador en pesos
    rho_fd = np.minimum(1.0, T_REF / (W_M * pool))                          # obligación fija, participación con descuento
    rho_pr = np.minimum(1.0, THETA_P_MOTOR * (gs / THETA) / pool)           # obligación proporcional
    flexible = 100.0 * (gs / (A_HORAS - gs)) / (G_PARTIDA / (A_HORAS - G_PARTIDA))   # el tipo de cambio sigue al salario
    g_fd, g_pr = THETA * (A_HORAS - T_REF / W_M), THETA * A_HORAS / (1.0 + THETA_P_MOTOR)   # 28 y 28,57: donde se pierde la paridad
    trazos = {"FD": dict(color=TINTA, ls="-"), "PR": dict(color=GRIS, ls=(0, (5, 2.5))), "FL": dict(color=GRIS_OSCURO, ls=(0, (6, 2, 1.2, 2)))}
    marcas = {"FD": dict(marker="o", mfc="white", mec=TINTA, ms=5.4), "PR": dict(marker="s", mfc=GRIS, mec=GRIS, ms=3.6),
              "FL": dict(marker="D", mfc="white", mec=GRIS_OSCURO, ms=4.0)}
    x_col, _ = serie(filas, "C", "FT", "rho", solo="colapso")
    x_ft, _ = serie(filas, "C", "FT", "rho", solo="reposo")
    assert max(x_col) < g_fd < min(x_ft)

    # (a) el valor del salario del programa, con salario en pesos rígido
    a.plot(gs, rho_fd, lw=1.2, zorder=2, **trazos["FD"])
    a.plot(gs, rho_pr, lw=1.2, zorder=2, **trazos["PR"])
    for dis in ("FD", "PR"):
        x, rho = serie(filas, "C", dis, "rho")
        a.plot(x, rho, ls="none", zorder=4, **marcas[dis])
    barra_sin_reposo(a, 22.0, g_fd, 0.03)
    nombre(a, 23.3, 0.80, "fija", ha="right", va="bottom")
    nombre(a, 25.6, 0.60, "proporcional", ha="left", va="top")
    a.set_ylim(0, 1.13)

    # (b) el tipo de cambio: con salario rígido sigue al valor del salario del programa; con salario flexible, al salario en pesos
    b.plot(gs, 100.0 * rho_fd, lw=1.2, zorder=2, **trazos["FD"])
    b.plot(gs, 100.0 * rho_pr, lw=1.2, zorder=2, **trazos["PR"])
    b.plot(gs, flexible, lw=1.2, zorder=2, **trazos["FL"])
    for dis in ("FD", "PR", "FL"):
        x, cambio = serie(filas, "C", dis, "cambio_e_pct")
        b.plot(x, [100.0 + c for c in cambio], ls="none", zorder=4, **marcas[dis])
    barra_sin_reposo(b, 22.0, g_fd, 3.6)
    nombre(b, 34.0, 93.0, "salario en pesos rígido", ha="center", va="top")
    b.set_ylim(0, 140)
    for ax in (a, b):
        ax.axvline(G_PARTIDA, color=GRIS, lw=0.7, ls=":", zorder=1)
        ax.set_xlim(21, 39)
        ax.set_xticks(range(22, 39, 2))
    nombre(a, 30.3, 0.30, "situación de partida", ha="left", va="bottom", color=GRIS_TEXTO, rotation=90)
    ejes(a, "Gasto nacional por período", VALOR, "(a)")
    ejes(b, "Gasto nacional por período", "Tipo de cambio (situación de partida = 100)", "(b)")
    fig.legend(handles=[Line2D([], [], lw=1.2, label=N_FD, **trazos["FD"], **marcas["FD"]),
                        Line2D([], [], lw=1.2, label=N_PR, **trazos["PR"], **marcas["PR"]),
                        Line2D([], [], lw=1.2, label=N_FL, **trazos["FL"], **marcas["FL"]),
                        Line2D([], [], color=TINTA, lw=3.2, label=N_SIN_REPOSO)],
               loc="outside lower center", ncol=2, handlelength=2.6, columnspacing=1.6)
    return fig


# ---------------------------------------------------------------------------------------- figura 4
def figura_4(carpeta=None):
    """La recesión que termina: horas sin empleo, horas trabajadas y valor de la moneda provincial en el tiempo."""
    estilo()
    S, U, M, D = (tabla(carpeta, "resultados/recesion/%s12.csv" % k) for k in "SUMD")
    for d in (S, U, M, D):
        d["x"] = d["t"] - 50                                   # períodos desde el reposo de partida; la recesión va del 1 al 12
        assert abs(float(d.loc[d.t == 50, "G"].iloc[0]) - float(d.loc[d.t == 63, "G"].iloc[0])) < 1e-9
    corte = lambda d, hasta: d[(d.x >= 0) & (d.x <= hasta)]
    fig = plt.figure(figsize=(ANCHO, 5.75), layout="constrained")
    rejilla = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.78])
    a, b, c = fig.add_subplot(rejilla[0, 0]), fig.add_subplot(rejilla[0, 1]), fig.add_subplot(rejilla[1, :])
    fig.get_layout_engine().set(h_pad=0.09)
    for ax in (a, c):                                           # la recesión: períodos 1 a 12
        ax.axvspan(0.5, 12.5, color=GRIS_FONDO, lw=0, zorder=0)
    b.axvspan(0.5, 12.5, color="0", alpha=0.10, lw=0, zorder=2.5)   # el mismo gris, por encima de las áreas
    for ax in (a, b, c):
        ax.text(0.5, 1.01, "recesión", transform=ax.get_xaxis_transform(), fontsize=CHICO, color=GRIS_TEXTO, ha="left", va="bottom")

    # (a) horas sin empleo
    s, u, m, d = (corte(t, 120) for t in (S, U, M, D))
    a.plot(s.x, s.U, color=GRIS, lw=1.3, zorder=3)
    a.plot(u.x, u.U, color=GRIS_OSCURO, lw=1.3, ls=(0, (5, 2.5)), zorder=3)
    a.plot(d.x, d.U - d.HU, color=TINTA, lw=1.1, ls=(0, (1, 1.6)), zorder=3)
    a.plot(m.x, m.U - m.HU, color=TINTA, lw=2.4, zorder=4, clip_on=False, solid_capstyle="butt")
    a.legend(handles=[Line2D([], [], color=GRIS, lw=1.3, label="sin programa"),
                      Line2D([], [], color=GRIS_OSCURO, lw=1.3, ls=(0, (5, 2.5)), label="programa en pesos, sin reserva"),
                      Line2D([], [], color=TINTA, lw=1.1, ls=(0, (1, 1.6)), label="moneda propia, con descuento"),
                      Line2D([], [], color=TINTA, lw=2.4, label="moneda propia, se ofrecen todos")],
             loc="center right", bbox_to_anchor=(1.0, 0.42), handlelength=2.2, labelspacing=0.35, borderaxespad=0.0)
    a.set_xlim(0, 120)
    a.set_ylim(0, 80)
    a.set_xticks(range(0, 121, 24))
    ejes(a, "Períodos", "Horas sin empleo", "(a)", dx=-0.04)

    # (b) quién paga las horas trabajadas, con moneda propia y todos ofreciéndose
    b.fill_between(m.x, 0, m.E, color="0.87", lw=0, zorder=1)
    b.fill_between(m.x, m.E, m.E + m.HU, color="0.42", lw=0, zorder=1)
    b.fill_between(m.x, m.E + m.HU, m.E + m.HU + m.HD, facecolor="white", edgecolor=TINTA, hatch="////", lw=0, zorder=1)
    for y in (m.E, m.E + m.HU, m.E + m.HU + m.HD):
        b.plot(m.x, y, color=TINTA, lw=0.8, zorder=2)
    nombre(b, 66, 75, "pagadas en pesos")
    nombre(b, 66, 174, "programa", color="white", fontweight="bold")
    nombre(b, 118, 222, "contribuyentes, para la provincia", ha="right", va="bottom")
    b.set_xlim(0, 120)
    b.set_ylim(0, 240)
    b.set_xticks(range(0, 121, 24))
    b.set_yticks(range(0, 201, 50))
    ejes(b, "Períodos", "Horas trabajadas, con moneda propia", "(b)", dx=-0.04)

    # (c) el valor de la moneda provincial: baja mientras sobra moneda y vuelve despacio
    m4, d4 = corte(M, 400), corte(D, 400)
    c.axhline(1.0, color=GRIS, lw=0.7, ls=":", zorder=1)
    c.plot(d4.x, d4.rho, color=TINTA, lw=1.3, ls=(0, (1, 1.6)), zorder=3)
    c.plot(m4.x, m4.rho, color=TINTA, lw=1.6, zorder=4)
    i_m, i_d = int(M.rho.idxmin()), int(D.rho.idxmin())
    ultimo = int(M.loc[M.rho < 0.99, "x"].max())                # último período por debajo de 99% de la paridad
    dos = lambda v: f"{v:.2f}".replace(".", ",")
    c.plot([ultimo], [float(M.loc[M.x == ultimo, "rho"].iloc[0])], ls="none", marker="o", mfc="white", mec=TINTA, ms=5.0, zorder=5)
    c.annotate(dos(float(M.rho.min())), xy=(float(M.x[i_m]), float(M.rho.min())), xytext=(0, -5), textcoords="offset points",
               fontsize=CHICO, ha="center", va="top")
    c.annotate(dos(float(D.rho.min())), xy=(float(D.x[i_d]), float(D.rho.min())), xytext=(9, -3), textcoords="offset points",
               fontsize=CHICO, ha="left", va="top")
    c.annotate("vuelve a 0,99 a los %d períodos" % ultimo, xy=(ultimo, 0.989), xytext=(ultimo + 40, 0.945), fontsize=CHICO, ha="right", va="top",
               arrowprops=dict(arrowstyle="-", color=GRIS, lw=0.6, shrinkA=1, shrinkB=3))
    c.legend(handles=[Line2D([], [], color=TINTA, lw=1.6, label="moneda propia, se ofrecen todos"),
                      Line2D([], [], color=TINTA, lw=1.3, ls=(0, (1, 1.6)), label="moneda propia, con descuento")],
             loc="lower right", bbox_to_anchor=(1.0, 0.05), handlelength=2.2, labelspacing=0.35, borderaxespad=0.0)
    nombre(c, 398, 1.006, "paridad", ha="right", va="bottom", color=GRIS_TEXTO)
    c.set_xlim(0, 400)
    c.set_ylim(0.74, 1.03)
    c.set_xticks(range(0, 401, 50))
    c.set_yticks([0.75, 0.8, 0.85, 0.9, 0.95, 1.0])
    ejes(c, "Períodos", "Valor de la moneda provincial\n(paridad = 1)", "(c)", dx=-0.02)
    return fig


# ---------------------------------------------------------------------------------------- figura 5
def reposos(filas):
    """Listas de (obligación, rho, E): sin gravamen nacional, con gravamen y obligación fija, y proporcional."""
    sin, fijo, prop = [], [], []
    for f in filas:
        if f["barrido"] == "A" and f["diseno"] == "FT" and f["termina"] == "reposo":
            j = float(f["valor"])
            assert f["parametro"] == "j" and abs(float(f["z"]) - j / 20.0) < 1e-12
            sin.append((2.5 * j, float(f["rho"]), float(f["E"])))
        if f["barrido"] == "D":
            assert f["termina"] == "reposo"
            if f["diseno"] == "NF":
                fijo.append((float(f["valor"]), float(f["rho"]), float(f["E"])))
            else:                                               # proporcional: se la ubica por lo que rinde en moneda provincial
                prop.append((float(f["HU"]), float(f["rho"]), float(f["E"])))
    assert len(sin) == 7 and len(fijo) == 8 and len(prop) == 6
    return sorted(sin), sorted(fijo), sorted(prop)


def desde_el_arranque(tray):
    """(períodos desde que empieza a circular la moneda, rho); la moneda se prende en el período 51."""
    return [(int(f["t"]) - 50, float(f["rho"])) for f in tray if int(f["t"]) >= 51]


def figura_5(carpeta=None):
    """Con y sin gravamen nacional sobre el ingreso del programa: reposos según la obligación y camino en el tiempo."""
    estilo()
    sin, fijo, prop = reposos(leer(carpeta, "barridos/barridos.csv"))
    lenta = desde_el_arranque(leer(carpeta, "barridos/trayectoria_phiM_0.01.csv"))
    rapida = desde_el_arranque(leer(carpeta, "barridos/trayectoria_phiM_0.03.csv"))
    principal = desde_el_arranque(leer(carpeta, "casos/D1.csv"))
    assert len(lenta) == len(rapida) == 1000 and min(r for _, r in principal) == 1.0
    OBLIGACION = "Obligación por período, en moneda provincial"
    SIN, CON = "la Nación no grava\nel ingreso del programa", "la Nación lo grava"

    def marcas(ax, xs, ys, color, forma, lado=5.6):
        ax.plot(xs, ys, linestyle="none", marker=forma, markersize=lado, markerfacecolor=color,
                markeredgecolor="white", markeredgewidth=0.9, zorder=4)

    fig = plt.figure(figsize=(ANCHO, 5.75), layout="constrained")
    rejilla = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.78])
    a, b, c = fig.add_subplot(rejilla[0, 0]), fig.add_subplot(rejilla[0, 1]), fig.add_subplot(rejilla[1, :])
    fig.get_layout_engine().set(h_pad=0.09)
    ts = np.linspace(50.5, 125.0, 300)

    # (a) cuánto vale el salario del programa, según la obligación
    a.plot([sin[0][0], 125], [1.0, 1.0], color=TINTA, lw=1.4, solid_capstyle="round", zorder=3)
    a.plot(ts, 1.0 - 50.0 / ts, color=GRIS, lw=1.4, solid_capstyle="round", zorder=3)
    marcas(a, [p[0] for p in sin], [p[1] for p in sin], TINTA, "o")
    marcas(a, [p[0] for p in fijo], [p[1] for p in fijo], GRIS, "s")
    marcas(a, [p[0] for p in prop], [p[1] for p in prop], GRIS, "D", lado=5.0)
    nombre(a, 100, 0.94, SIN, va="top")
    nombre(a, 104, 0.40, CON, va="top")
    a.annotate("0,17", xy=(60, 1.0 / 6.0), xytext=(6, -7), textcoords="offset points", fontsize=CHICO, color=TINTA, va="top", ha="left")
    a.set_ylim(0, 1.15)
    a.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ejes(a, OBLIGACION, VALOR, "(a)", dx=-0.04)

    # (b) cuántas horas se pagan en pesos, según la obligación
    b.plot([sin[0][0], 125], [150.0, 150.0], color=TINTA, lw=1.4, solid_capstyle="round", zorder=3)
    b.plot(ts, 200.0 - ts, color=GRIS, lw=1.4, solid_capstyle="round", zorder=3)
    marcas(b, [p[0] for p in sin], [p[2] for p in sin], TINTA, "o")
    marcas(b, [p[0] for p in fijo], [p[2] for p in fijo], GRIS, "s")
    marcas(b, [p[0] for p in prop], [p[2] for p in prop], GRIS, "D", lado=5.0)
    nombre(b, 100, 146.0, SIN, va="top")
    nombre(b, 56, 114, CON, ha="left", va="top")
    b.annotate("140", xy=(60, 140), xytext=(-5, -6), textcoords="offset points", fontsize=CHICO, color=TINTA, va="top", ha="right")
    b.set_ylim(60, 168)
    b.set_yticks([60, 80, 100, 120, 140, 160])
    ejes(b, OBLIGACION, HORAS, "(b)", dx=-0.04)
    for ax in (a, b):
        ax.set_xlim(50, 125)
        ax.set_xticks(range(50, 121, 10))
    b.legend(handles=[Line2D([], [], linestyle="none", marker="s", markersize=5.6, markerfacecolor=GRIS, markeredgecolor="white", label="obligación fija"),
                      Line2D([], [], linestyle="none", marker="D", markersize=5.0, markerfacecolor=GRIS, markeredgecolor="white",
                             label="obligación proporcional,\npor lo que rinde")],
             loc="lower left", frameon=False, fontsize=CHICO, handletextpad=0.3, borderaxespad=0.2, labelspacing=0.35)

    # (c) el valor de la moneda en el tiempo, con obligación de 60
    c.plot([p[0] for p in rapida], [p[1] for p in rapida], color=GRIS_CLARO, lw=0.8, zorder=2)
    c.plot([p[0] for p in lenta], [p[1] for p in lenta], color=GRIS_OSCURO, lw=1.4, solid_capstyle="round", zorder=3)
    c.plot([p[0] for p in principal], [p[1] for p in principal], color=TINTA, lw=1.4, solid_capstyle="round", zorder=3)
    marcas(c, [principal[-1][0]], [principal[-1][1]], TINTA, "o")
    nombre(c, principal[-1][0] + 22, 1.0, "la Nación no grava: a la par desde el primer período, en reposo a los 51", ha="left")
    c.annotate("0,17", xy=(1000, lenta[-1][1]), xytext=(4, 0), textcoords="offset points", fontsize=CHICO, color=TINTA, va="center", ha="left",
               annotation_clip=False)
    c.legend(handles=[Line2D([], [], color=GRIS_OSCURO, lw=1.4, label=r"ajuste lento ($\varphi_M$ = 0,01)"),
                      Line2D([], [], color=GRIS_CLARO, lw=0.8, label=r"ajuste rápido ($\varphi_M$ = 0,03)")],
             title="La Nación grava el ingreso del programa:", title_fontsize=CHICO, alignment="left",
             loc="center left", bbox_to_anchor=(0.30, 0.62), frameon=False, fontsize=CHICO, handlelength=2.0, labelspacing=0.3)
    c.set_xlim(0, 1000)
    c.set_xticks(range(0, 1001, 100))
    c.set_ylim(-0.03, 1.12)
    c.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ejes(c, "Períodos desde que empieza a circular la moneda", VALOR, "(c)", dx=-0.02)
    return fig


# ---------------------------------------------------------------------------------------- figura 6
def figura_6(carpeta=None):
    """La PBA: la obligación que iguala al pool, por trimestre, y los puestos que sostiene cada nivel."""
    estilo()
    S = tabla(carpeta, "pba/serie_trimestral.csv")
    P = tabla(carpeta, "pba/datos_2024.csv").set_index("clave")["valor"]
    # población potencialmente empleable: por nivel educativo, tasa de referencia por población, menos ocupados
    potencial = sum(max(0.0, float(P["tasa_de_actividad_de_referencia"]) * float(P["poblacion_" + nivel]) - float(P["ocupados_" + nivel]))
                    for nivel in ("secundario_incompleto", "secundario_completo", "universitario_incompleto", "universitario_completo"))
    HOGARES, JORNADA = 4.9e6, 40.0
    NEGRO, GRIS_LINEA = "#000000", "#6B6B6B"
    # todos los trimestres del período, para que la línea se corte donde no hay microdatos
    T = pd.DataFrame([(a, t) for a in range(2003, 2027) for t in (1, 2, 3, 4)], columns=["anio", "trim"])
    T["periodo"] = T["anio"].astype(str) + "T" + T["trim"].astype(str)
    T = T[(T["periodo"] >= S["periodo"].min()) & (T["periodo"] <= S["periodo"].max())]
    D = T.merge(S, on=["periodo", "anio", "trim"], how="left")
    x = (D["anio"] + (D["trim"] - 0.5) / 4).to_numpy()

    fig, (a, b) = plt.subplots(1, 2, figsize=(ANCHO, 3.5), layout="constrained", gridspec_kw=dict(width_ratios=[1.62, 1.0]))

    # (a) las horas por hogar que igualan la obligación al pool, con los hogares de cada trimestre
    for nivel in (4, 8, 12):
        a.axhline(nivel, color=GRIS_LINEA, lw=0.7, ls=(0, (4, 3)), zorder=1)
    a.fill_between(x, D["h18_inf"].to_numpy(), D["h18_sup"].to_numpy(), color="0.87", lw=0, zorder=2)
    a.fill_between(x, D["h25_inf"].to_numpy(), D["h25_sup"].to_numpy(), color="0.72", lw=0, zorder=2)
    a.plot(x, D["h18"].to_numpy(), color=GRIS_LINEA, lw=1.4, zorder=3, solid_joinstyle="round")
    a.plot(x, D["h25"].to_numpy(), color=NEGRO, lw=1.4, zorder=4, solid_joinstyle="round")
    falta = D["h25"].isna().to_numpy()
    ini = [i for i in range(len(D)) if falta[i] and (i == 0 or not falta[i - 1])]
    fin = [i for i in range(len(D)) if falta[i] and (i == len(D) - 1 or not falta[i + 1])]
    for i, j in zip(ini, fin):
        x0 = float(D["anio"].iloc[i] + (D["trim"].iloc[i] - 1) / 4)
        x1 = float(D["anio"].iloc[j] + D["trim"].iloc[j] / 4)
        a.axvspan(x0, x1, ymin=0, ymax=12.0 / 13.6, facecolor="white", edgecolor=GRIS_RAYA, hatch="////", lw=0, zorder=2.5)
    res = D[D["reserva_indec"] == True]                        # noqa: E712  (la columna tiene vacíos donde no hay microdatos)
    r0, r1 = float(res["anio"].iloc[0] + (res["trim"].iloc[0] - 1) / 4), 2016.0
    a.plot([r0, r1], [13.2, 13.2], color=GRIS_LINEA, lw=3, solid_capstyle="butt", zorder=1)
    nombre(a, (r0 + r1) / 2, 12.9, "series con reservas (INDEC)", va="top", color=GRIS_TEXTO)
    nombre(a, 2011.6, 6.7, "18 años y más")
    nombre(a, 2011.6, 1.75, "25 años y más")
    a.set_xlim(2003.3, 2026.75)
    a.set_ylim(0, 13.6)
    a.set_xticks(np.arange(2004, 2027, 4))
    a.xaxis.set_minor_locator(MultipleLocator(1))
    a.set_yticks([0, 2, 4, 6, 8, 10, 12])
    ejes(a, "Trimestre", "Obligación que iguala al " + POOL + "\n(horas por semana y por hogar)", "(a)", dx=-0.04)
    a.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v)}"))

    # (b) los puestos que sostiene cada nivel de la obligación, y los tres pools de 2024T2
    q = S[S["periodo"] == "2024T2"].iloc[0]
    assert float(P["hogares_del_diseno"]) == HOGARES and float(P["jornada"]) == JORNADA
    pools = (("25 y más", float(q["des25"])), ("18 y más", float(q["des18"])), ("potencialmente\nempleables", potencial))
    hs = np.array([0.0, 14.0])
    b.plot(hs, hs * HOGARES / JORNADA / 1e3, color=NEGRO, lw=1.5, zorder=3)
    for rotulo_pool, personas in pools:
        h = personas * JORNADA / HOGARES
        b.plot([0, h], [personas / 1e3, personas / 1e3], color=GRIS_LINEA, lw=1.0, zorder=2)
        b.plot([h, h], [0, personas / 1e3], color=GRIS_LINEA, lw=0.8, ls=":", zorder=2)
        b.plot([h], [personas / 1e3], ls="none", marker="o", mfc="white", mec=NEGRO, ms=5.2, zorder=4)
        nombre(b, 0.35, personas / 1e3 + 28, rotulo_pool, ha="left", va="bottom")
        nombre(b, h + (0.25 if h < 10 else -0.25), 40, f"{h:.1f}".replace(".", ","), ha="left" if h < 10 else "right", va="bottom", color=GRIS_TEXTO)
    nombre(b, 8.2, 760, "puestos que\nsostiene\ncada nivel", ha="left", va="top")
    b.set_xlim(0, 14)
    b.set_ylim(0, 1800)
    b.set_xticks(range(0, 15, 2))
    b.set_yticks(range(0, 1801, 300))
    ejes(b, "Obligación (horas por\nsemana y por hogar)", "Puestos de 40 horas (miles)", "(b)", dx=-0.08)
    b.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}".replace(",", ".")))
    return fig


FIGURAS = (("figura_1.png", figura_1), ("figura_2.png", figura_2), ("figura_3.png", figura_3),
           ("figura_4.png", figura_4), ("figura_5.png", figura_5), ("figura_6.png", figura_6))

if __name__ == "__main__":
    salida = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else AQUI / "figuras"
    salida.mkdir(parents=True, exist_ok=True)
    for archivo, dibujar in FIGURAS:
        figura = dibujar(None)
        guardar(figura, salida / archivo)
        plt.close(figura)
        print("escrita:", archivo)
