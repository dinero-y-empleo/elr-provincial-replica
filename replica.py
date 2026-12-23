"""
Réplica de las simulaciones del artículo.

Rehace desde cero, con el motor.py que está en esta carpeta, todos los resultados y las
tablas de apoyo. Se corre desde la carpeta del paquete:

    python -B -X utf8 replica.py [pasos]

Sin argumentos hace los once pasos, uno después del otro. Con argumentos hace los que se
piden, siempre en esta secuencia. Cada paso se puede pedir solo: calcula los estados de
partida que necesita.

  casos         28 corridas completas, una por caso, en resultados/casos/: una fila por
                período, con las 33 columnas y el formato de motor.guardar_csv.
  robustez      168 corridas; queda sólo el resumen, resultados/robustez_resumen.csv.
  estabilidad   16 corridas; queda sólo el resumen, resultados/estabilidad_resumen.csv.
  emision       la provincia entrega moneda también por fuera del programa: 6 corridas
                completas, en resultados/emision/.
  barridos      133 corridas que recorren los valores de un parámetro, una fila por corrida
                en resultados/barridos/barridos.csv, y dos trayectorias completas.
  reacciones    la obligación que sigue al pool, el tope de horas del programa y el programa
                como piso del salario en pesos: 23 corridas en el resumen y 19 completas, en
                resultados/reacciones/.
  recesion      recesiones de 4, 8, 12 y 20 períodos: 26 filas en el resumen y 20 corridas
                completas, en resultados/recesion/.
  circulacion   una parte de la moneda ofrecida en reventa contrata horas del pool: 13 filas
                en el resumen y 9 corridas completas, en resultados/circulacion/.
  igualdad      la obligación es igual a lo que cuesta contratar a todo el pool: 2 corridas;
                queda sólo el resumen, resultados/igualdad/resumen.csv.
  parametros    no corre nada: escribe la receta de cada corrida en
                resultados/parametros_de_los_casos.csv.
  tablas        las ocho tablas de apoyo, en CSV y en Markdown, en tablas_de_apoyo/, armadas
                con los archivos que dejan casos, robustez y estabilidad.

Al terminar escribe MANIFIESTO.json y registro/replica_salida.txt.

Usa sólo la biblioteca estándar y el motor.py de esta carpeta. No lee ni escribe nada fuera
de esta carpeta y no deja __pycache__, aunque se corra sin -B.
"""

import sys
sys.dont_write_bytecode = True   # que no quede ningún __pycache__, aunque se corra sin -B
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")   # la consola no se traba con los acentos

import csv
import hashlib
import json
import math
import platform
import time
from datetime import datetime
from fractions import Fraction
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import motor  # noqa: E402  (el motor.py de esta carpeta)

if Path(motor.__file__).resolve().parent != AQUI:
    sys.exit("replica.py: no se encontró el motor.py de la carpeta del paquete.")

RESULTADOS = AQUI / "resultados"
CASOS_DIR = RESULTADOS / "casos"
TABLAS_DIR = AQUI / "tablas_de_apoyo"
REGISTRO_DIR = AQUI / "registro"
ROBUSTEZ_CSV = RESULTADOS / "robustez_resumen.csv"
ESTABILIDAD_CSV = RESULTADOS / "estabilidad_resumen.csv"
BARRIDOS_CSV = RESULTADOS / "barridos" / "barridos.csv"
PARAMETROS_CSV = RESULTADOS / "parametros_de_los_casos.csv"
MANIFIESTO = AQUI / "MANIFIESTO.json"
REGISTRO = REGISTRO_DIR / "replica_salida.txt"
PASOS = ("casos", "robustez", "estabilidad", "emision", "barridos", "reacciones", "recesion",
         "circulacion", "igualdad", "parametros", "tablas")

# Las 32 variables de cada período: las doce del bloque en pesos, sus cinco derivadas, las
# tres de la provincia usuaria y las doce de la provincia emisora.
VARS32 = (motor.VARIABLES_ESTADO + motor.VARIABLES_DERIVADAS + motor.VARIABLES_USUARIA
          + motor.VARIABLES_EMISORA)
PRECIOS_M = ("pfM", "rho", "e")   # los tres precios de la moneda provincial

T_CAMBIO = 51       # los parámetros nuevos rigen desde el período 51 inclusive
T_VUELTA = 351      # reversión: gl vuelve a su valor desde el período 351
TOPE = 200000       # tope de períodos de cada corrida
TOL_REPOSO = 1e-11  # criterio de reposo
ULTIMOS = 5000      # sin reposo en el tope: estadísticas de los últimos 5000 períodos
RHO_099 = 0.99      # los resúmenes cuentan los períodos con rho por debajo de 0.99


# =======================================================================================
# Utilidades
# =======================================================================================

def sin_nan(x):
    """Un nan cuenta como diferencia infinita."""
    return math.inf if x != x else x


def numero(x):
    """Número con precisión completa y el formato de motor.guardar_csv: la representación
    más corta que devuelve el mismo valor, con al menos seis decimales; los muy chicos o muy
    grandes, en notación científica."""
    s = repr(float(x))
    if "e" in s or "n" in s:
        return s
    entero, _, decimales = s.partition(".")
    return entero + "." + decimales.ljust(6, "0")


def celda(x):
    """Celda de un CSV: vacía, sí/no, entero, número con precisión completa o texto."""
    if x is None:
        return ""
    if isinstance(x, bool):
        return "sí" if x else "no"
    if isinstance(x, int):
        return str(x)
    if isinstance(x, float):
        return numero(x)
    return str(x)


def cifra(x):
    """Cifra para el registro: seis decimales; las distintas de cero menores que 0.001, en
    notación científica."""
    x = x + 0.0
    return f"{x:.6e}" if x != 0.0 and abs(x) < 1e-3 else f"{x:.6f}"


def sha256_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as archivo:
        for bloque in iter(lambda: archivo.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def relativa(ruta):
    """Ruta relativa a la carpeta del paquete, con barras /."""
    return Path(ruta).resolve().relative_to(AQUI).as_posix()


def sin_rutas(texto):
    """Un mensaje de error sin la ruta de la carpeta del paquete en esta computadora."""
    for forma in (str(AQUI), AQUI.as_posix(), repr(str(AQUI))[1:-1]):
        texto = texto.replace(forma, ".")
    return texto


def texto_valor(x):
    """Un parámetro como texto corto: 60 en lugar de 60.0; las fracciones largas, como 4/15."""
    if isinstance(x, int):
        return str(x)
    if float(x).is_integer():
        return str(int(x))
    r = repr(float(x))
    if len(r) <= 8:
        return r
    fr = Fraction(x).limit_denominator(1000)
    if float(fr) == x:
        return f"{fr.numerator}/{fr.denominator}"
    return f"{x:.6g}"


def escribir_filas(ruta, columnas, filas):
    """Escribe un CSV; crea la carpeta si no está. Las filas ya vienen como texto."""
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo, lineterminator="\n")
        escritor.writerow(columnas)
        for fila in filas:
            escritor.writerow(fila)


# Los datos de un período que no son una columna de las trayectorias.
THETA = motor.parametros_levey()["theta"]
CALCULADOS = {
    "U_menos_HU": lambda x: x["U"] - x["HU"],           # horas del pool que no contrata el programa
    "p_DP": lambda x: x["p"] * x["DP"],                 # horas que contrata la provincia usuaria
    "pool": lambda x: x["U"] + x["p"] * x["DP"],        # pool antes de que contrate la usuaria
    "e_neto": lambda x: (1.0 - THETA) * x["e"],         # con n = 0; con n = 1 sería e
}


def dato(estado, v):
    """Una de las 32 variables del período, o uno de los datos de CALCULADOS."""
    return CALCULADOS[v](estado) if v in CALCULADOS else estado[v]


def minimo(tray, v, desde=0):
    """Menor valor de v en los períodos desde..N, y el primer período en que ocurre. Un nan
    cuenta como −infinito, para que no pase inadvertido."""
    peor = (math.inf, None)
    for t in range(desde, len(tray)):
        x = dato(tray[t], v)
        if x != x:
            x = -math.inf
        if x < peor[0]:
            peor = (x, t)
    return peor


def maximo(tray, v, desde=0):
    """Mayor valor de v en los períodos desde..N, y el primer período en que ocurre. Un nan
    cuenta como infinito."""
    peor = (-math.inf, None)
    for t in range(desde, len(tray)):
        x = sin_nan(dato(tray[t], v))
        if x > peor[0]:
            peor = (x, t)
    return peor


# =======================================================================================
# Reposo
# =======================================================================================

def cambio_escalado(v, x0, x1):
    """Cambio de un período al otro, como lo mide el criterio de reposo: relativo en los tres
    precios de la moneda provincial, relativo a max(|x|, 1) en las demás variables. Dos
    valores iguales cuentan como quietos."""
    if v in PRECIOS_M:
        if x1 == x0:
            return 0.0
        return sin_nan(abs(x1 - x0) / abs(x0)) if x0 != 0.0 else math.inf
    return sin_nan(abs(x1 - x0) / max(abs(x0), 1.0))


def en_reposo(previo, actual):
    """Reposo: en las 32 variables, el cambio escalado es menor que 1e-11."""
    for v in VARS32:
        if not cambio_escalado(v, previo[v], actual[v]) < TOL_REPOSO:
            return False
    return True


def reposo_desde(t0):
    """El reposo se busca desde el período t0."""
    return lambda t, previo, actual: t >= t0 and en_reposo(previo, actual)


def cambio_maximo(previo, actual):
    """El mayor cambio escalado de las 32 variables, y en cuál."""
    return max((cambio_escalado(v, previo[v], actual[v]), v) for v in VARS32)


def llego_al_reposo(tray, desde):
    n = len(tray) - 1
    return tray.colapso is None and n >= desde and en_reposo(tray[-2], tray[-1])


def como_termina(tray, desde):
    """Cómo terminó una corrida en el motor, para el registro. `desde` es el período desde el
    que se buscó el reposo; None, si la corrida tiene un largo fijo."""
    n = len(tray) - 1
    if tray.colapso is not None:
        return f"marca de colapso de la moneda en el período {n}"
    if desde is None:
        return f"{n} períodos, sin regla de corte"
    if llego_al_reposo(tray, desde):
        return f"reposo en el período {n}"
    return f"sin reposo en el tope ({n} períodos)"


def termina(tray, desde):
    """Cómo terminó una corrida, en una palabra: colapso, reposo o tope."""
    if tray.colapso is not None:
        return "colapso"
    return "reposo" if llego_al_reposo(tray, desde) else "tope"


# =======================================================================================
# Las recetas: de dónde arranca cada corrida y con qué parámetros
# =======================================================================================
#
# Una corrida arranca del último período de otra, con todas sus variables; el estado base
# arranca del estado inicial del motor. Los períodos 1 a 50 llevan los parámetros con que
# terminó esa otra corrida, salvo los que la receta cambie desde el 1. Los nuevos rigen
# desde el 51.
# De estas recetas salen las corridas y también la tabla del paso «parametros». No están acá
# las de robustez y estabilidad, que se arman con su propia lista, ni las 133 de los barridos.

INICIAL = "estado inicial"
RECETAS = {}        # «paso/corrida» → receta, en el orden en que se corren


def parametros_finales(receta):
    """Los parámetros que rigen al final de una corrida."""
    par = dict(receta["par0"])
    for t in sorted(receta["cambios"]):
        par.update(receta["cambios"][t])
    return par


def armar_receta(paso, corrida, parte_de, cambios=None, desde1=None, archivo=None,
                 busca=T_CAMBIO, hasta=None, divide_pf=None, ademas=None):
    """
    La receta de una corrida.
    parte_de  : la corrida de cuyo último período arranca, «paso/corrida», o INICIAL.
    cambios   : {período: {parámetro: valor}}, los que rigen desde ese período.
    desde1    : lo que ya cambia desde el período 1.
    archivo   : dónde queda: «csv» (su trayectoria), «resumen» (una fila del resumen del paso)
                o None (no se guarda).
    busca     : el período desde el que se busca el reposo.
    hasta     : None si corre hasta el reposo, el colapso o el tope; si no, el período en que
                termina, sin regla de corte.
    divide_pf : en el período 51 se parte del 50 con pf dividido por este factor (sólo G5).
    ademas    : {período: texto}, lo que cambia y no es un parámetro.
    """
    par0 = (motor.parametros_levey() if parte_de == INICIAL
            else parametros_finales(RECETAS[parte_de]))
    par0.update(desde1 or {})
    nombre = {"csv": f"{corrida}.csv", "resumen": "resumen.csv", None: None}[archivo]
    return dict(paso=paso, corrida=corrida, parte_de=parte_de, par0=par0,
                cambios={t: dict(c) for t, c in (cambios or {}).items()},
                archivo=RESULTADOS / paso / nombre if nombre is not None else None,
                con_csv=archivo == "csv", busca=busca if hasta is None else None, hasta=hasta,
                divide_pf=divide_pf, ademas=dict(ademas or {}))


def anotar(paso, corrida, parte_de, cambios=None, **otros):
    """Arma una receta y la guarda en RECETAS."""
    RECETAS[f"{paso}/{corrida}"] = armar_receta(paso, corrida, parte_de, cambios, **otros)


# --- casos -------------------------------------------------------------------------------

# Estado base: parámetros de referencia con gl = 50, desde el estado inicial del motor.
anotar("casos", "base", INICIAL, desde1={"gl": 50.0}, archivo="csv", busca=1)
# Línea de base: desde el estado base, gl = 30 desde el período 51.
CAMBIOS_B = {
    "B1": {"gl": 30.0, "phi_mas": 0.0},                  # salario rígido
    "B2": {"gl": 30.0},                                  # salario flexible
    "B3": {"gl": 30.0, "phi_mas": 0.0001},               # salario poco flexible
    "B4": {"gl": 30.0, "pg": 8.0, "phi_mas": 0.0},
    "B5": {"gl": 30.0, "pg": 6.0, "phi_mas": 0.0},
}
# Provincia usuaria: desde el reposo de B1; la provincia, desde el 51.
CAMBIOS_C = {
    "C1": {"provincia_usuaria": True, "tau": 0.05, "x": 0},
    "C2": {"provincia_usuaria": True, "tau": 0.05, "x": 1},
    "C3": {"provincia_usuaria": True, "tau": 0.10, "x": 0},
    "C4": {"provincia_usuaria": True, "tau": 0.10, "x": 1},
}
# Provincia emisora: desde el reposo de B1; la emisora, desde el 51. Lo que el caso no dice
# queda como en parametros_levey(): participacion "todos", n = 0, rho_inicial = 1.
EMISORA = {"provincia_emisora": True, "pgM": 1.0, "kM": 0.7, "phiM": 0.001}
CAMBIOS_D = {
    "D1": dict(EMISORA, Tbar=60.0, n=0),
    "D2": dict(EMISORA, Tbar=60.0, n=0, rho_inicial=0.5),
    "D3": dict(EMISORA, Tbar=40.0, n=0),
    "D4": dict(EMISORA, Tbar=40.0, n=0, participacion="descuento"),
    "D5": dict(EMISORA, thetaP=4 / 15, n=0),
    "D6": dict(EMISORA, Tbar=60.0, n=1),
    "D7": dict(EMISORA, Tbar=100.0, n=1),
    "D8": dict(EMISORA, thetaP=0.4, n=1),
    "D9": dict(EMISORA, thetaP=0.4, n=0),
}
# Dos estados de partida que no son un caso; no se guardan.
CAMBIOS_P = {
    "P3": ("B1", dict(EMISORA, Tbar=60.0, n=0, participacion="descuento")),
    "P4": ("B2", dict(EMISORA, Tbar=60.0, n=0)),
}
# Choques: desde el último período del estado de partida; el choque, desde el 51.
FACTOR_G5 = 1.2     # G5: los dos salarios en pesos suben 20%
CHOQUES = {
    "G1": ("D1", {"gl": 26.0}),
    "G2": ("D9", {"gl": 26.0}),
    "G3": ("P3", {"gl": 26.0}),
    "G4": ("P4", {"gl": 26.0}),
    "G5": ("D1", {"pg": 7.0 / FACTOR_G5}),
    "G6": ("D1", {"gl": 34.0}),
    "G7": ("D6", {"gl": 26.0}),
    "G8": ("D8", {"gl": 26.0}),
}
for _c, _cambio in CAMBIOS_B.items():
    anotar("casos", _c, "casos/base", {T_CAMBIO: _cambio}, archivo="csv")
for _c, _cambio in {**CAMBIOS_C, **CAMBIOS_D}.items():
    anotar("casos", _c, "casos/B1", {T_CAMBIO: _cambio}, archivo="csv")
for _c, (_origen, _cambio) in CAMBIOS_P.items():
    anotar("casos", _c, f"casos/{_origen}", {T_CAMBIO: _cambio})
for _c, (_origen, _cambio) in CHOQUES.items():
    if _c == "G5":
        anotar("casos", _c, f"casos/{_origen}", {T_CAMBIO: _cambio}, archivo="csv",
               divide_pf=FACTOR_G5,
               ademas={T_CAMBIO: f"el período {T_CAMBIO} parte del {T_CAMBIO - 1} con pf dividido "
                                 f"por {FACTOR_G5} y nada más cambiado"})
    else:
        anotar("casos", _c, f"casos/{_origen}", {T_CAMBIO: _cambio}, archivo="csv")
# Reversión: desde el último período de D1; gl = 26 desde el 51 y gl = 30 otra vez desde el
# 351.
anotar("casos", "reversion", "casos/D1", {T_CAMBIO: {"gl": 26.0}, T_VUELTA: {"gl": 30.0}},
       archivo="csv", busca=T_VUELTA)

CLAVES_B = tuple(CAMBIOS_B)
CLAVES_C = tuple(CAMBIOS_C)
CLAVES_D = tuple(CAMBIOS_D)
CLAVES_G = tuple(CHOQUES)

# --- Los estados de partida que nombran los resúmenes -------------------------------------

PARTIDA = {
    "P0": "casos/B1",       # sin provincia, salario rígido
    "P1": "casos/D1",       # emisora con obligación fija de 60
    "P2": "casos/D9",       # emisora con obligación proporcional, thetaP = 0.4
    "P3": "casos/P3",       # como P1, con participación «descuento»
    "P4": "casos/P4",       # como P1, con salario flexible (desde B2)
    "PU": "recesion/PU",    # usuaria que contrata a todo el pool
    "P1a": "recesion/P1a",  # como P1, con obligación de 55
    "P1b": "recesion/P1b",  # como P1, con obligación de 70
    "P1c": "recesion/P1c",  # como P1, con phiM = 0.0003
    "P1d": "recesion/P1d",  # como P1, con phiM = 0.003
}

# --- emision: la emisora entrega además GX por período sin contratar horas ----------------

EMISION = (("X1", "P1", 5.0), ("X2", "P1", 15.0), ("X3", "P3", 15.0),
           ("X4", "P2", 5.0), ("X5", "P2", 15.0), ("X6", "P3", 65.0))
for _c, _origen, _gx in EMISION:
    anotar("emision", _c, PARTIDA[_origen], {T_CAMBIO: {"GX": _gx}}, archivo="csv")

# --- barridos: las dos trayectorias completas ---------------------------------------------

# Desde el reposo de B1, con otro phiM desde el período 1; la emisora con n = 1, desde el 51.
PHIM_TRAYECTORIAS = (0.01, 0.03)
N_TRAYECTORIAS = 1050
for _phiM in PHIM_TRAYECTORIAS:
    anotar("barridos", f"trayectoria_phiM_{_phiM}", "casos/B1",
           {T_CAMBIO: {"provincia_emisora": True, "pgM": 1.0, "kM": 0.7, "Tbar": 60.0, "n": 1}},
           desde1={"phiM": _phiM}, archivo="csv", hasta=N_TRAYECTORIAS)

# --- reacciones: regla_m, cupo y piso -----------------------------------------------------

PISO_FLEXIBLE = {"piso": 1, "phi_mas": 0.001}
# Corrida, estado de partida, lo que rige desde el período 1, los cambios, y los dos textos
# del resumen. Las cuatro últimas son B2 con otras velocidades de ajuste; no llevan CSV.
REACCIONES = (
    ("R1a", "P1", {}, {51: {"gl": 26.0, "regla_m": 0.2}}, "—", "gl=26 y regla_m=0.2"),
    ("R1b", "P1", {}, {51: {"gl": 26.0}, 61: {"regla_m": 0.2}}, "—",
     "gl=26; regla_m=0.2 recién desde el 61"),
    ("R1c", "P1", {}, {51: {"gl": 26.0}, 76: {"regla_m": 0.2}}, "—",
     "gl=26; regla_m=0.2 recién desde el 76"),
    ("R1d", "P1", {}, {51: {"gl": 26.0}, 101: {"regla_m": 0.2}}, "—",
     "gl=26; regla_m=0.2 recién desde el 101"),
    ("R2a", "P1", {}, {51: {"gl": 26.0, "cupo": 50.0}}, "—", "gl=26 y cupo=50"),
    ("R2b", "P1", {}, {51: {"gl": 26.0, "cupo": 55.0}}, "—", "gl=26 y cupo=55"),
    ("R3a", "P2", {}, {51: {"gl": 26.0, "regla_m": 0.2}}, "—", "gl=26 y regla_m=0.2"),
    ("R3b", "P2", {}, {51: {"gl": 26.0}, 101: {"regla_m": 0.2}}, "—",
     "gl=26; regla_m=0.2 recién desde el 101"),
    ("B1", "P4", {"piso": 1}, {51: {"gl": 26.0}}, "piso=1", "gl=26"),
    ("B2", "P1", PISO_FLEXIBLE, {51: {"gl": 26.0}}, "piso=1 y phi_mas=0.001", "gl=26"),
    ("B3", "P3", PISO_FLEXIBLE, {51: {"gl": 26.0}}, "piso=1 y phi_mas=0.001", "gl=26"),
    ("B4", "P2", PISO_FLEXIBLE, {51: {"gl": 26.0}}, "piso=1 y phi_mas=0.001", "gl=26"),
    ("B5", "P1", PISO_FLEXIBLE, {51: {"gl": 29.0}}, "piso=1 y phi_mas=0.001", "gl=29"),
    ("B6", "P1", PISO_FLEXIBLE, {51: {"gl": 26.0, "regla_m": 0.2}}, "piso=1 y phi_mas=0.001",
     "gl=26 y regla_m=0.2"),
    ("B7", "P1", PISO_FLEXIBLE, {51: {"gl": 26.0, "cupo": 50.0}}, "piso=1 y phi_mas=0.001",
     "gl=26 y cupo=50"),
    ("B8", "P1", {"phi_mas": 0.001}, {}, "phi_mas=0.001 (con piso=0)", "nada"),
    ("N1", "P0", {}, {51: dict(EMISORA, Tbar=60.0, n=1, cupo=10.0)}, "—",
     "emisora con Tbar=60; n=1 y cupo=10"),
    ("N2", "P0", {}, {51: dict(EMISORA, Tbar=60.0, n=1, cupo=30.0)}, "—",
     "emisora con Tbar=60; n=1 y cupo=30"),
    ("N3", "P0", {}, {51: dict(EMISORA, Tbar=60.0, n=1, cupo=50.0)}, "—",
     "emisora con Tbar=60; n=1 y cupo=50"),
) + tuple(
    (f"B2{_letra}", "P1", {"piso": 1, "phi_mas": _phi_mas, "phiM": _phiM}, {51: {"gl": 26.0}},
     f"piso=1; phi_mas={_phi_mas:g} y phiM={_phiM:g}", "gl=26")
    for _letra, _phi_mas, _phiM in (("a", 0.0003, 0.001), ("b", 0.003, 0.001),
                                    ("c", 0.001, 0.0003), ("d", 0.001, 0.003)))
REACCIONES_SIN_CSV = ("B2a", "B2b", "B2c", "B2d")
for _c, _origen, _desde1, _cambios, _, _ in REACCIONES:
    anotar("reacciones", _c, PARTIDA[_origen], _cambios, desde1=_desde1,
           archivo="resumen" if _c in REACCIONES_SIN_CSV else "csv")

# --- recesion: gl = 26 durante n períodos, desde el 51, y otra vez gl = 30 ----------------

GL_NORMAL, GL_RECESION = 30.0, 26.0
for _c, _cambio in (
        ("PU", {"provincia_usuaria": True, "tau": 0.25, "x": 1}),
        ("P1a", dict(EMISORA, Tbar=55.0)),
        ("P1b", dict(EMISORA, Tbar=70.0)),
        ("P1c", dict(EMISORA, Tbar=60.0, phiM=0.0003)),
        ("P1d", dict(EMISORA, Tbar=60.0, phiM=0.003))):
    anotar("recesion", _c, "casos/B1", {T_CAMBIO: _cambio})


def cambios_recesion(n, **desde51):
    """gl = 26 desde el 51 (con lo que diga desde51) y gl = 30 otra vez desde el 51 + n."""
    return {T_CAMBIO: dict(desde51, gl=GL_RECESION), T_CAMBIO + n: {"gl": GL_NORMAL}}


# Corrida, estado de partida, n y lo demás que cambia en el 51. El reposo se busca desde el
# 51 + n.
RECESION = tuple((f"{_letra}{_n}", _origen, _n, {})
                 for _letra, _origen in (("S", "P0"), ("U", "PU"), ("M", "P1"), ("D", "P3"))
                 for _n in (4, 8, 12, 20)) + (
    ("V55-12", "P1a", 12, {}), ("V55-20", "P1a", 20, {}),
    ("V70-12", "P1b", 12, {}), ("V70-20", "P1b", 20, {}),
    ("L12", "P1c", 12, {}), ("R12", "P1d", 12, {}),
    ("G12", "P1", 12, {"regla_m": 0.2}), ("G20", "P1", 20, {"regla_m": 0.2}))
RECESION_SIN_CSV = ("V55-12", "V55-20", "L12", "R12")
for _c, _origen, _n, _otros in RECESION:
    anotar("recesion", _c, PARTIDA[_origen], cambios_recesion(_n, **_otros),
           archivo="resumen" if _c in RECESION_SIN_CSV else "csv", busca=T_CAMBIO + _n)
# F12 y F20 son U12 y U20 con más pesos en la caja del estado de partida: el menor fondo con
# el que U queda en cero. El fondo no está en la receta: sale de una búsqueda y lo suma
# buscar_fondo(), que hace estas dos corridas.
FONDOS = (("F12", 12), ("F20", 20))
N_FONDO = 450       # períodos de cada corrida de la búsqueda, sin regla de corte
TOL_FONDO = 1e-6    # la mayor U de los períodos 51 a 450 tiene que quedar por debajo de esto
PASOS_FONDO = 50    # pasos de bisección
MAX_FONDO = 4.0     # el fondo se busca entre 0 y esta cantidad de períodos de recaudación
for _c, _n in FONDOS:
    anotar("recesion", _c, PARTIDA["PU"], cambios_recesion(_n), archivo="resumen", hasta=N_FONDO,
           ademas={1: "a la caja B del estado de partida se le suma un fondo, que sale de una "
                      "búsqueda: el menor con el que U queda por debajo de 1e-6 en los períodos "
                      f"{T_CAMBIO} a {N_FONDO} (columna fondo_en_pesos del resumen)"})

# --- circulacion: una parte de la moneda ofrecida en reventa contrata horas del pool ------

T_VUELTA_12 = T_CAMBIO + 12     # lo que dura del 51 al 62 vuelve en el 63
OBL60, OBL45 = dict(EMISORA, Tbar=60.0), dict(EMISORA, Tbar=45.0)
OBL40 = dict(EMISORA, Tbar=40.0, participacion="descuento")
C2_CON_45 = "C2 con Tbar=45"    # el estado de partida de C8 y C9; no se guarda
PRENDE = "se prende la emisora"
# Corrida, de dónde parte, los cambios, los dos textos del resumen y con qué caso sin
# circulación se compara.
CIRCULACION = (
    ("C1", "casos/B1", {51: dict(OBL60, circ=0.10)}, "P0", PRENDE, "D1"),
    ("C2", "casos/B1", {51: dict(OBL60, circ=0.25)}, "P0", PRENDE, "D1"),
    ("C3", "casos/B1", {51: dict(OBL40, circ=0.10)}, "P0", PRENDE, "D4"),
    ("C4", "casos/B1", {51: dict(OBL40, circ=0.25)}, "P0", PRENDE, "D4"),
    (C2_CON_45, "casos/B1", {51: dict(OBL45, circ=0.25)}, None, None, None),
    ("C5", "circulacion/C1", {51: {"gl": 26.0}}, "reposo de C1", "gl = 26", "G1"),
    ("C6", "circulacion/C2", {51: {"gl": 26.0}}, "reposo de C2", "gl = 26", "G1"),
    ("C7", "circulacion/C2", {51: {"gl": 26.0}, T_VUELTA_12: {"gl": 30.0}}, "reposo de C2",
     "gl = 26 del 51 al 62", "M12"),
    ("C8", f"circulacion/{C2_CON_45}", {51: {"circ": 0.0}, T_VUELTA_12: {"circ": 0.25}},
     f"reposo de {C2_CON_45}", "circ = 0 del 51 al 62", "M12"),
    ("C9", f"circulacion/{C2_CON_45}",
     {51: {"gl": 26.0, "circ": 0.0}, T_VUELTA_12: {"gl": 30.0, "circ": 0.25}},
     f"reposo de {C2_CON_45}", "gl = 26 y circ = 0 del 51 al 62", "M12"),
)
for _c, _origen, _cambios, _, _, _compara in CIRCULACION:
    anotar("circulacion", _c, _origen, _cambios, archivo="csv" if _compara is not None else None,
           busca=max(_cambios))
# Las cuatro filas sin circulación del resumen son corridas de otros pasos.
COMPARACION = (
    ("D1", "casos/D1", "P0", PRENDE),
    ("D4", "casos/D4", "P0", PRENDE),
    ("G1", "casos/G1", "reposo de D1", "gl = 26"),
    ("M12", "recesion/M12", "reposo de D1", "gl = 26 del 51 al 62"),
)

# --- igualdad: la obligación es igual a lo que cuesta contratar a todo el pool ------------

IGUALDAD = (("I1", 1.0), ("I2", 0.5))           # corrida y rho_inicial
N_IGUALDAD = 20050
PERIODOS_IGUALDAD = (50, 51, 100, 1050, 5050, 10050, 15050, 20050)
for _c, _rho in IGUALDAD:
    anotar("igualdad", _c, "casos/B1",
           {T_CAMBIO: dict(EMISORA, Tbar=50.0, n=0, participacion="todos", rho_inicial=_rho)},
           archivo="resumen", hasta=N_IGUALDAD)


# =======================================================================================
# Hacer una corrida
# =======================================================================================

_finales = {}       # el último período de cada corrida de RECETAS ya hecha


def estado_final(clave):
    """El último período de una corrida de RECETAS, con todas sus variables. Si todavía no se
    hizo, la hace."""
    if clave not in _finales:
        correr(clave)
    return dict(_finales[clave])


def estado_de_partida(receta):
    """El período 0 de una corrida; None si arranca del estado inicial del motor."""
    return None if receta["parte_de"] == INICIAL else estado_final(receta["parte_de"])


def correr_receta(receta, estado0=None):
    """Hace una corrida y devuelve la trayectoria. `estado0`, si se da, reemplaza al estado de
    partida de la receta."""
    if estado0 is None:
        estado0 = estado_de_partida(receta)
    if receta["divide_pf"] is not None:
        return correr_dividiendo_pf(receta, estado0)
    if receta["hasta"] is not None:
        return motor.simular(receta["par0"], receta["hasta"], cambios=receta["cambios"],
                             estado0=estado0)
    return motor.simular(receta["par0"], TOPE, cambios=receta["cambios"], estado0=estado0,
                         parar=reposo_desde(receta["busca"]))


def correr_dividiendo_pf(receta, estado0):
    """
    Una corrida en dos tramos (G5). El primero son los períodos 1 a 50. El segundo arranca
    del estado completo del período 50 con pf dividido por el factor de la receta y nada más
    cambiado; los parámetros nuevos rigen desde el 51. En la trayectoria queda el período 50
    tal como salió del primer tramo.
    """
    ultimo = T_CAMBIO - 1
    tramo1 = motor.simular(receta["par0"], ultimo, estado0=estado0)
    if len(tramo1) != ultimo + 1:
        raise RuntimeError(f"{receta['corrida']}: el primer tramo terminó antes del período 50.")
    estado50 = dict(tramo1[ultimo])
    estado50["pf"] = tramo1[ultimo]["pf"] / receta["divide_pf"]

    def parar2(s, previo, actual):
        # s = t − 50. El reposo se busca desde el 51; en el 51 se compara con el período 50
        # tal como queda en la trayectoria (sin dividir).
        return en_reposo(tramo1[ultimo] if s == 1 else previo, actual)

    tramo2 = motor.simular(receta["par0"], TOPE - ultimo,
                           cambios={t - ultimo: c for t, c in receta["cambios"].items()},
                           estado0=estado50, parar=parar2)
    tray = motor.Trayectoria(list(tramo1) + list(tramo2[1:]))
    if tramo2.colapso is not None:
        c = dict(tramo2.colapso)
        primer1 = next((t for t in range(1, ultimo + 1) if tramo1[t]["en_piso"]), None)
        for clave_c in ("periodo_corte", "inicio_racha"):
            c[clave_c] += ultimo
        c["primer_periodo_piso"] = (primer1 if primer1 is not None
                                    else c["primer_periodo_piso"] + ultimo)
        tray.colapso = c
    return tray


def correr(clave):
    """Hace la corrida de RECETAS[clave], anota su último período y devuelve la trayectoria."""
    tray = correr_receta(RECETAS[clave])
    _finales[clave] = dict(tray[-1])
    return tray


def correr_y_guardar(clave, linea):
    """Como correr(); además, si la corrida tiene CSV propio, lo escribe. Lo anota en el
    registro."""
    receta = RECETAS[clave]
    tray = correr(clave)
    if receta["con_csv"]:
        receta["archivo"].parent.mkdir(parents=True, exist_ok=True)
        motor.guardar_csv(tray, receta["archivo"])
        queda = f"→ {relativa(receta['archivo'])}"
    elif receta["archivo"] is not None:
        queda = "(va al resumen)"
    else:
        queda = "(estado de partida; no se guarda)"
    linea(f"- {receta['corrida']}: {como_termina(tray, receta['busca'])} {queda}")
    return tray


def claves_del_paso(paso):
    return [clave for clave, receta in RECETAS.items() if receta["paso"] == paso]


# =======================================================================================
# Pasos «casos» y «emision»: corridas completas, sin resumen
# =======================================================================================

def paso_casos(linea):
    """Las 28 corridas, cada una con su trayectoria completa en resultados/casos/, y los dos
    estados de partida que no son un caso."""
    for clave in claves_del_paso("casos"):
        correr_y_guardar(clave, linea)


def paso_emision(linea):
    """Las 6 corridas con emisión por fuera del programa, en resultados/emision/."""
    for clave in claves_del_paso("emision"):
        correr_y_guardar(clave, linea)


# =======================================================================================
# Pasos «robustez» y «estabilidad»: corridas de las que queda sólo el resumen
# =======================================================================================

# Errores del motor que se atrapan: se anota el período que no se pudo calcular y se sigue.
ERRORES_MOTOR = (motor.ErrorDelMotor, OverflowError, ZeroDivisionError, ValueError)

NOMBRES_JUEGO = ("theta", "pg", "a", "k", "phi", "gl_base", "gl", "kM", "phiM", "pgM")
JUEGO_REF = dict(theta=0.2, pg=7.0, a=200.0, k=0.7, phi=0.001, gl_base=50.0, gl=30.0,
                 kM=0.7, phiM=0.001, pgM=1.0)
JUEGO_OTRO = dict(theta=0.25, pg=5.0, a=120.0, k=0.5, phi=0.001, gl_base=36.0, gl=18.0,
                  kM=0.5, phiM=0.001, pgM=1.0)

EMISORA_DEF = {"Tbar": None, "thetaP": None, "participacion": "todos", "n": 0,
               "rho_inicial": 1.0}
CASOS_ROB = {
    "B1": ("B1", {}),
    "B2": ("B2", {}),
    "C1": ("usuaria", {"tau": 0.05, "x": 0}),
    "C2": ("usuaria", {"tau": 0.05, "x": 1}),
    "D1": ("emisora", {"Tbar": 60.0}),
    "D2": ("emisora", {"Tbar": 60.0, "rho_inicial": 0.5}),
    "D3": ("emisora", {"Tbar": 40.0}),
    "D4": ("emisora", {"Tbar": 40.0, "participacion": "descuento"}),
    "D5": ("emisora", {"thetaP": 4 / 15}),
    "D6": ("emisora", {"Tbar": 60.0, "n": 1}),
    "D7": ("emisora", {"Tbar": 100.0, "n": 1}),
    "D8": ("emisora", {"thetaP": 0.4, "n": 1}),
}
ONCE = ("B1", "B2", "C1", "C2", "D1", "D2", "D3", "D4", "D5", "D6", "D8")
DIEZ = ("B1", "B2", "C1", "C2", "D1", "D3", "D4", "D5", "D6", "D8")
SEIS = ("D1", "D3", "D4", "D5", "D6", "D8")
CINCO = ("D2", "D4", "D5", "D6", "D8")

# Parte E-2: (caso, tipo, parámetros propios).
CORRIDAS_E_2 = (
    ("B1", "B1", {}),
    ("B2", "B2", {}),
    ("usuaria tau=0.10 x=0", "usuaria", {"tau": 0.10, "x": 0}),
    ("usuaria tau=0.10 x=1", "usuaria", {"tau": 0.10, "x": 1}),
    ("emisora Tbar=55", "emisora", {"Tbar": 55.0}),
    ("emisora Tbar=36", "emisora", {"Tbar": 36.0}),
    ("emisora Tbar=36 descuento", "emisora", {"Tbar": 36.0, "participacion": "descuento"}),
    ("emisora thetaP=0.5", "emisora", {"thetaP": 0.5}),
    ("emisora thetaP=0.5 n=1", "emisora", {"thetaP": 0.5, "n": 1}),
    ("emisora Tbar=55 n=1", "emisora", {"Tbar": 55.0, "n": 1}),
)
DECIMA_E_2 = "emisora Tbar=55 n=1"
FUERA = "fuera del dominio"

# Columnas de los resúmenes.
COLUMNAS_PROPIOS = ("salario", "provincia", "tau", "x", "Tbar", "thetaP", "participacion",
                    "n", "rho_inicial")
COLUMNAS = (("bloque", "variante", "caso", "m") + NOMBRES_JUEGO + COLUMNAS_PROPIOS
            + ("termina", "ultimo_periodo", "contados") + VARS32
            + ("error_formula", "variable_error", "periodos_piso", "racha_piso", "rho_min",
               "rho_max", "V_min", "t_V_min", "detalle"))
TRAMOS = ((51, 40000), (40001, 80000), (80001, 120000), (120001, 160000), (160001, 200000))
COLUMNAS_EXTRA = (("rho_medio_5000", "amplitud_rho_5000", "amplitud_E_5000")
                  + tuple(f"amplitud_rho_tramo_{i}" for i in range(1, len(TRAMOS) + 1))
                  + ("periodos_por_vuelta",))


def etiqueta(espec):
    return f"{espec['bloque']} | {espec['variante']} | {espec['caso']}"


def valor_de(final, v):
    """Valor de una variable del último período; «pf·DP» son las horas provinciales."""
    return final["pf"] * final["DP"] if v == "pf·DP" else final[v]


def corrida(bloque, variante, caso, juego, tipo, propios, m=1, ref=None, esperado=None):
    """Una corrida: dónde va (bloque, variante, caso), su juego de parámetros, qué es (B1,
    B2, usuaria, emisora o reversión), sus parámetros propios, m y el caso de referencia."""
    if tipo in ("emisora", "reversion"):
        propios = dict(EMISORA_DEF, **propios)
    else:
        propios = dict(propios)
    return dict(bloque=bloque, variante=variante, caso=caso, juego=dict(juego), tipo=tipo,
                propios=propios, m=m, ref=ref, esperado=esperado)


def lista_robustez():
    """Las 168 corridas de la robustez (11 de referencia y 157 de los bloques), en la
    secuencia del CSV."""
    L = []
    # Los once casos con los parámetros de referencia.
    for c in ONCE:
        tipo, propios = CASOS_ROB[c]
        L.append(corrida("referencia", "referencia", c, JUEGO_REF, tipo, propios, ref=c))
    # Bloque A: velocidades, de a una (64).
    for nombre, valores, casos in (("k", ("0.35", "0.95"), DIEZ),
                                   ("phi", ("0.0005", "0.002"), DIEZ),
                                   ("kM", ("0.35", "0.95"), SEIS),
                                   ("phiM", ("0.0005", "0.002"), SEIS)):
        for txt in valores:
            juego = dict(JUEGO_REF, **{nombre: float(txt)})
            for c in casos:
                tipo, propios = CASOS_ROB[c]
                L.append(corrida("A", f"{nombre}={txt}", c, juego, tipo, propios, ref=c))
    # Bloque B: B-1 (20), B-2 (10) y B-3 (10).
    for txt in ("0.0001", "0.0003", "0.003", "0.01"):
        for c in CINCO:
            tipo, propios = CASOS_ROB[c]
            L.append(corrida("B-1", f"phiM={txt}", c, dict(JUEGO_REF, phiM=float(txt)), tipo,
                             propios, ref=c))
    for nombre, txt in (("phi", "0.0001"), ("phi", "0.01"), ("phi", "0.1"), ("k", "0.1"),
                        ("k", "1")):
        for c in ("B1", "B2"):
            tipo, propios = CASOS_ROB[c]
            L.append(corrida("B-2", f"{nombre}={txt}", c,
                             dict(JUEGO_REF, **{nombre: float(txt)}), tipo, propios, ref=c))
    for txt in ("0.03", "0.1"):
        for c in CINCO:
            tipo, propios = CASOS_ROB[c]
            L.append(corrida("B-3", f"phiM={txt}", c, dict(JUEGO_REF, phiM=float(txt)), tipo,
                             propios, ref=c))
    # Bloque C: largo del período (20). Se dividen por m a, gl_base, gl, todo Tbar, k y kM.
    for m in (2, 4):
        juego = dict(JUEGO_REF)
        for v in ("a", "gl_base", "gl", "k", "kM"):
            juego[v] = JUEGO_REF[v] / m
        for c in DIEZ:
            tipo, propios = CASOS_ROB[c]
            propios = dict(propios)
            if propios.get("Tbar") is not None:
                propios["Tbar"] = propios["Tbar"] / m
            L.append(corrida("C", f"m={m}", c, juego, tipo, propios, m=m, ref=c))
    # Bloque D: D-1 (10) y D-2, la reversión (1).
    for c, valores in (("D1", ("0.2", "1e-6")), ("D4", ("0.5", "0.2")), ("D5", ("0.5", "0.2")),
                       ("D6", ("0.5", "0.2")), ("D8", ("0.5", "0.2"))):
        for txt in valores:
            tipo, propios = CASOS_ROB[c]
            L.append(corrida("D-1", f"rho_inicial={txt}", c, JUEGO_REF, tipo,
                             dict(propios, rho_inicial=float(txt)), ref=c))
    L.append(corrida("D-2", "reversión: gl=26 desde el 51, gl=30 desde el 351", "D1",
                     JUEGO_REF, "reversion", CASOS_ROB["D1"][1], ref="D1"))
    # Bloque E: E-1 (12) y E-2 (10).
    for txt in ("2", "0.25"):
        pgM = float(txt)
        for c in SEIS:
            tipo, propios = CASOS_ROB[c]
            propios = dict(propios)
            if propios.get("Tbar") is not None:
                propios["Tbar"] = propios["Tbar"] / pgM
            L.append(corrida("E-1", f"pgM={txt}", c, dict(JUEGO_REF, pgM=pgM), tipo, propios,
                             ref=c))
    for caso, tipo, propios in CORRIDAS_E_2:
        L.append(corrida("E-2", "otro juego de parámetros", caso, JUEGO_OTRO, tipo, propios,
                         esperado=FUERA if caso == DECIMA_E_2 else None))
    return L


def juego_estabilidad(phiM, m):
    """Parámetros de referencia con el phiM de la corrida; con m = 4, los flujos (a,
    gl_base y gl) y las fracciones k y kM divididos por m. phiM no se divide."""
    j = dict(JUEGO_REF, phiM=phiM)
    if m != 1:
        for v in ("a", "gl_base", "gl", "k", "kM"):
            j[v] = JUEGO_REF[v] / m
    return j


def propios_estabilidad(caso, m, **otros):
    """Los parámetros propios del caso; con m = 4, Tbar dividido por m."""
    propios = dict(CASOS_ROB[caso][1], **otros)
    if m != 1 and propios.get("Tbar") is not None:
        propios["Tbar"] = propios["Tbar"] / m
    return propios


def lista_estabilidad():
    """Las 16 corridas de la estabilidad, en la secuencia del CSV."""
    L = []
    for m in (1, 4):                                                    # S-1 (8)
        for txt in ("0.01", "0.015", "0.02", "0.03"):
            L.append(corrida("S-1", f"phiM={txt}, m={m}", "D6", juego_estabilidad(float(txt), m),
                             "emisora", propios_estabilidad("D6", m), m=m))
    for txt in ("0.03", "0.1"):                                         # S-2 (6)
        for caso in ("D2", "D5", "D8"):
            L.append(corrida("S-2", f"phiM={txt}, m=4", caso, juego_estabilidad(float(txt), 4),
                             "emisora", propios_estabilidad(caso, 4), m=4))
    L.append(corrida("S-3", "phiM=0.03, rho_inicial=0.17", "D6", juego_estabilidad(0.03, 1),
                     "emisora", propios_estabilidad("D6", 1, rho_inicial=0.17), m=1))
    L.append(corrida("S-4", "phiM=0.03", "D7", juego_estabilidad(0.03, 1), "emisora",
                     propios_estabilidad("D7", 1), m=1))
    return L


# --- Parámetros del motor de cada fase de la receta --------------------------------------

def par_base(j):
    """Estado base: gl = gl_base y phi_menos = phi_mas = phi (la emisora y la usuaria,
    apagadas; pgM, kM y phiM no entran)."""
    return motor.parametros_levey(theta=j["theta"], pg=j["pg"], a=j["a"], k=j["k"],
                                  gl=j["gl_base"], phi_menos=j["phi"], phi_mas=j["phi"],
                                  pgM=j["pgM"], kM=j["kM"], phiM=j["phiM"])


def cambio_b(j, flexible):
    """Cambio del período 51 de B1 (salario rígido: phi_mas = 0) o de B2 (flexible)."""
    return {"gl": j["gl"]} if flexible else {"gl": j["gl"], "phi_mas": 0.0}


def par_b1(j):
    """Parámetros de una fase con salario rígido: gl de la corrida, phi_menos = phi y
    phi_mas = 0."""
    return dict(par_base(j), **cambio_b(j, False))


def cambio_provincia(espec):
    """Cambio del período 51 de una corrida con provincia."""
    j, p = espec["juego"], espec["propios"]
    if espec["tipo"] == "usuaria":
        return {"provincia_usuaria": True, "tau": p["tau"], "x": p["x"]}
    return {"provincia_emisora": True, "pgM": j["pgM"], "kM": j["kM"], "phiM": j["phiM"],
            "Tbar": p["Tbar"], "thetaP": p["thetaP"], "participacion": p["participacion"],
            "n": p["n"], "rho_inicial": p["rho_inicial"]}


def clave_base(j):
    return tuple(j[v] for v in ("theta", "pg", "a", "k", "phi", "gl_base"))


# --- Una fase: una llamada a simular ------------------------------------------------------

def correr_fase(par0, cambios, estado0, desde):
    """
    Una llamada a simular, hasta el reposo (buscado desde `desde`), el colapso o el tope. Si
    el motor da uno de los errores de ERRORES_MOTOR, lo atrapa: devuelve la trayectoria hasta
    el último período calculado y (período del error, mensaje). El período del error es el
    primero que no se pudo calcular.
    """
    vistos = []

    def parar(t, previo, actual):
        vistos.append(actual)
        return t >= desde and en_reposo(previo, actual)

    try:
        return motor.simular(par0, TOPE, cambios=cambios, estado0=estado0, parar=parar), None
    except ERRORES_MOTOR as err:
        inicial = dict(motor.estado_inicial() if estado0 is None else estado0)
        for v in motor.VARIABLES_USUARIA + motor.VARIABLES_EMISORA:
            inicial.setdefault(v, 0.0)
        motor.agregar_derivadas(inicial, dict(par0))
        tray = motor.Trayectoria([inicial] + vistos)
        return tray, (len(vistos) + 1, f"{type(err).__name__}: {err}")


# --- Lo esperado: las fórmulas del reposo, con los parámetros de cada corrida -------------

def formula_robustez(espec):
    """
    Lo esperado en una corrida de la robustez, en precisión completa, con los parámetros de
    la corrida. Devuelve (tipo, chequeos): tipo «reposo», «colapso» o «fuera del dominio»;
    chequeos, lista de (variable, «igual» o «menor», valor). En las fases con salario
    rígido, pf = pg; en toda corrida con emisora, e = rho·pgM/pf.
    """
    if espec["esperado"] is not None:
        return espec["esperado"], []
    j, p, tipo = espec["juego"], espec["propios"], espec["tipo"]
    th, pg, a, k, gl, pgM, kM = (j[v] for v in ("theta", "pg", "a", "k", "gl", "pgM", "kM"))
    E0 = gl / th                    # E0 = gl/theta
    U0 = a - E0                     # U0 = a − E0
    I = "igual"
    if tipo == "B1":
        return "reposo", [("E", I, E0), ("U", I, U0), ("pf", I, pg),
                          ("V", I, (gl / pg) * (1 - th) / (th * k))]
    if tipo == "B2":
        return "reposo", [("E", I, a), ("U", "menor", 1e-4),
                          ("pf", I, pg * th / (1 - th) * (a - gl) / gl)]
    if tipo == "usuaria":
        tau = p["tau"]
        E = E0 if p["x"] == 0 else E0 / (1 - tau)
        return "reposo", [("E", I, E), ("U", I, a - E), ("pf", I, pg), ("pf·DP", I, tau * E)]
    Tbar, thP, n, part = p["Tbar"], p["thetaP"], p["n"], p["participacion"]
    if n == 0:
        if Tbar is not None and Tbar * pgM >= U0:          # la obligación alcanza
            v = dict(E=E0, U=U0, rho=1.0, HU=U0, HD=Tbar * pgM - U0, VM=U0 / (pgM * kM))
        elif Tbar is not None and part == "todos":         # no alcanza: colapso
            return "colapso", [("crecimiento_VM", I, U0 / pgM - Tbar)]
        elif Tbar is not None:                             # no alcanza, con descuento
            v = dict(E=E0, U=U0, rho=Tbar * pgM / U0, HU=Tbar * pgM, HD=0.0, VM=Tbar / kM)
        else:                                              # proporcional
            v = dict(E=E0, U=U0, rho=thP * E0 / U0, HU=U0, HD=0.0, VM=U0 / (pgM * kM))
    else:
        if part != "todos" or (Tbar is not None and not Tbar * pgM > U0):
            raise ValueError(f"No hay fórmula para esta corrida: {espec}")
        if Tbar is not None:                               # n = 1, obligación fija
            U = Tbar * pgM
            v = dict(E=a - U, U=U, rho=1.0 - U0 / (Tbar * pgM), HU=U, HD=0.0, VM=Tbar / kM)
        else:                                              # n = 1, proporcional
            E = E0 / (1.0 + thP)
            U = a - E
            v = dict(E=E, U=U, rho=thP * E / U, HU=U, HD=0.0, VM=U / (pgM * kM))
    v["pf"] = pg
    v["e"] = v["rho"] * pgM / pg
    return "reposo", [(x, I, v[x]) for x in ("E", "U", "pf", "rho", "e", "HU", "HD", "VM")]


def formula_emisora(par, flexible=False):
    """
    Lo esperado en una corrida con la provincia emisora, con los parámetros que rigen al
    final (par, en el formato de motor.parametros_levey). Devuelve (tipo, chequeos), como
    formula_robustez. Con salario rígido, pf = pg; con n = 0 y salario rígido, además,
    V = (gl/pg)·(1−theta)/(theta·k); en toda corrida, e = rho·pgM/pf, con el rho y el pf de
    la fórmula. En el colapso: E = E0, U = U0 y VM creciendo U0/pgM − Tbar por período.
    """
    th, pg, a, k, gl = (par[v] for v in ("theta", "pg", "a", "k", "gl"))
    pgM, kM, Tbar, thP = (par[v] for v in ("pgM", "kM", "Tbar", "thetaP"))
    n, part = par["n"], par["participacion"]
    E0 = gl / th
    U0 = a - E0
    I, M = "igual", "menor"
    colapso = ("colapso", [("E", I, E0), ("U", I, U0),
                           ("crecimiento_VM", I, None if Tbar is None else U0 / pgM - Tbar)])
    if flexible:                                           # salario flexible: U → 0
        pf = pg * th / (1 - th) * (a - gl) / gl
        return "reposo", [("E", I, a), ("U", M, 1e-4), ("pf", I, pf), ("rho", I, 1.0),
                          ("e", I, 1.0 * pgM / pf), ("HU", M, 1e-4), ("HD", I, Tbar * pgM)]
    if n == 0:
        if Tbar is not None and Tbar * pgM >= U0:          # la obligación alcanza
            v = dict(E=E0, U=U0, rho=1.0, HU=U0, HD=Tbar * pgM - U0, VM=U0 / (pgM * kM))
        elif Tbar is not None and part == "todos":         # no alcanza: colapso
            return colapso
        elif Tbar is not None:                             # no alcanza, con descuento
            v = dict(E=E0, U=U0, rho=Tbar * pgM / U0, HU=Tbar * pgM, HD=0.0, VM=Tbar / kM)
        elif thP * E0 < U0:                                # proporcional, no alcanza
            v = dict(E=E0, U=U0, rho=thP * E0 / U0, HU=U0, HD=0.0, VM=U0 / (pgM * kM))
        else:                                              # proporcional, alcanza
            v = dict(E=E0, U=U0, rho=1.0, HU=U0, HD=thP * E0 - U0, VM=U0 / (pgM * kM))
        v["V"] = (gl / pg) * (1 - th) / (th * k)
    else:
        if part != "todos":
            raise ValueError("No hay fórmula para n = 1 con participación con descuento.")
        if Tbar is not None and Tbar * pgM > U0:           # n = 1, obligación fija
            U = Tbar * pgM
            v = dict(E=a - U, U=U, rho=1.0 - U0 / (Tbar * pgM), HU=U, HD=0.0, VM=Tbar / kM)
        elif Tbar is not None:                             # n = 1, no alcanza: colapso
            return colapso
        else:                                              # n = 1, proporcional
            E = E0 / (1.0 + thP)
            U = a - E
            v = dict(E=E, U=U, rho=thP * E / U, HU=U, HD=0.0, VM=U / (pgM * kM))
    v["pf"] = pg
    v["e"] = v["rho"] * pgM / pg
    return "reposo", [(x, I, v[x]) for x in ("E", "U", "pf", "rho", "e", "HU", "HD", "VM", "V")
                      if x in v]


def formula_estabilidad(espec):
    """Lo esperado en una corrida de la estabilidad: la fórmula de la emisora con los
    parámetros de la corrida (con m = 4, los divididos)."""
    return formula_emisora(dict(par_b1(espec["juego"]), **cambio_provincia(espec)))


def comparar(obtenido, tipo, valor):
    """(error o valor medido, cumple). «igual»: error relativo (absoluto si el valor es
    cero); «menor»: el obtenido tiene que ser menor que el valor."""
    if tipo == "menor":
        return obtenido, sin_nan(obtenido) < valor
    if valor == 0.0:
        err = sin_nan(abs(obtenido))
        return err, err < 1e-6
    err = sin_nan(abs(obtenido - valor) / abs(valor))
    return err, err < 1e-6


# --- Resumen de una corrida ---------------------------------------------------------------

def piso(tray):
    """Períodos con rho en el piso en 1..N y la racha más larga."""
    total = racha = mejor = 0
    for t in range(1, len(tray)):
        if tray[t].get("en_piso"):
            total += 1
            racha += 1
            mejor = max(mejor, racha)
        else:
            racha = 0
    return total, mejor


def resumir(espec, tray, error, desde, ultimo_cambio, previos=(), formula=formula_robustez):
    """
    Lo que queda de una corrida, para descartar después la trayectoria: cómo termina, el
    último período, las 32 variables del último período, la comparación con la fórmula, el
    dominio de la variante con impuesto nacional (n = 1), el piso, rho y V desde el 51 y,
    si llegó al tope sin reposo, los últimos 5000 períodos.
    """
    N = len(tray) - 1
    u = tray[-1]
    emisora = espec["tipo"] in ("emisora", "reversion")
    n_imp = espec["propios"].get("n", 0) if emisora else 0
    r = dict(espec=espec, N=N, contados=N - (ultimo_cambio - 1), ultimo_cambio=ultimo_cambio,
             final={v: u[v] for v in VARS32}, error=error, colapso=None, previos=list(previos),
             ultimos=None)
    r["cambio_ultimo"] = cambio_maximo(tray[-2], u) if N >= 1 else (0.0, None)
    # 1. Cómo termina en el motor: error, colapso (la marca del motor y VM creciendo en
    #    todos los períodos de la racha en el piso; si VM no crece, «sobrante en
    #    absorción»), reposo o sin reposo en el tope.
    if error is not None:
        fin = "error"
    elif tray.colapso is not None:
        c = tray.colapso
        dvm = [tray[t]["VM"] - tray[t - 1]["VM"]
               for t in range(c["inicio_racha"], c["periodo_corte"] + 1)]
        crece = all(d > 0.0 for d in dvm)
        fin = "colapso" if crece else "sobrante en absorción"
        r["colapso"] = dict(c, crece=crece, dVM_min=min(dvm), dVM_ultimo=dvm[-1])
    elif llego_al_reposo(tray, desde):
        fin = "reposo"
    else:
        fin = "sin reposo"
    r["fin_motor"] = fin
    # 2. Dominio de la variante con n = 1: V ≥ 0 y Df + Dg > 0 en todos los períodos.
    r["dominio"] = None
    if n_imp == 1:
        t_V = next((t for t, e in enumerate(tray) if e["V"] < 0.0), None)
        t_D = next((t for t, e in enumerate(tray) if not e["Df"] + e["Dg"] > 0.0), None)
        r["dominio"] = dict(t_V=t_V, t_D=t_D, V_min=minimo(tray, "V"),
                            DfDg_min=min((e["Df"] + e["Dg"], t) for t, e in enumerate(tray)))
    fuera = r["dominio"] is not None and (r["dominio"]["t_V"] is not None
                                          or r["dominio"]["t_D"] is not None)
    r["termina"] = FUERA if fuera else fin
    # 3. Desde el período 51: menor V; mínimo y máximo de rho (con emisora); piso.
    r["V_min"] = minimo(tray, "V", T_CAMBIO) if N >= T_CAMBIO else (None, None)
    r["rho_min"] = minimo(tray, "rho", T_CAMBIO) if emisora and N >= T_CAMBIO else (None, None)
    r["rho_max"] = maximo(tray, "rho", T_CAMBIO) if emisora and N >= T_CAMBIO else (None, None)
    r["piso"], r["racha"] = piso(tray)
    # 4. Sin reposo en el tope: los últimos 5000 períodos.
    if fin == "sin reposo":
        ini = max(N - ULTIMOS + 1, 0)
        rhos = [tray[t]["rho"] for t in range(ini, N + 1)]
        Es = [tray[t]["E"] for t in range(ini, N + 1)]
        r["ultimos"] = dict(desde=ini, rho_medio=math.fsum(rhos) / len(rhos),
                            rho_amplitud=max(rhos) - min(rhos), E_amplitud=max(Es) - min(Es))
    # 5. La fórmula.
    tipo_esp, chequeos = formula(espec)
    r["esperado"] = tipo_esp
    r["formula"] = chequeos
    r["chequeos"] = []
    if not fuera and fin == tipo_esp == "reposo":
        for v, tipo, valor in chequeos:
            obt = valor_de(u, v)
            med, ok = comparar(obt, tipo, valor)
            r["chequeos"].append((v, tipo, valor, obt, med, ok))
    elif not fuera and fin == tipo_esp == "colapso":
        for v, tipo, valor in chequeos:
            obt = r["colapso"]["dVM_ultimo"] if v == "crecimiento_VM" else valor_de(u, v)
            med, ok = comparar(obt, tipo, valor)
            r["chequeos"].append((v, tipo, valor, obt, med, ok))
    iguales = [(c[4], c[0]) for c in r["chequeos"] if c[1] == "igual"]
    r["error_formula"], r["variable_error"] = max(iguales) if iguales else (None, None)
    r["detalle"] = texto_detalle(r)
    return r


def texto_detalle(r):
    """Texto de la columna «detalle»: lo que no entra en las otras columnas."""
    partes = list(r["previos"])
    fin = r["fin_motor"]
    if fin == "error":
        t_e, msg = r["error"]
        partes.append(f"error del motor al calcular el período {t_e}: «{msg}»")
    elif fin in ("colapso", "sobrante en absorción"):
        c = r["colapso"]
        partes.append(
            f"marca de colapso del motor en el período {c['periodo_corte']} (racha en el piso "
            f"desde el {c['inicio_racha']}; primer período en el piso "
            f"{c['primer_periodo_piso']}); VM cambia {c['dVM_ultimo']!r} en el último período; "
            + ("VM crece en todos los períodos de la racha" if c["crece"] else
               f"VM no crece en toda la racha (menor cambio {c['dVM_min']!r})"))
    elif fin == "sin reposo":
        cm, ul = r["cambio_ultimo"], r["ultimos"]
        partes.append(
            f"sin reposo en el tope de {TOPE} períodos; mayor cambio del último período "
            f"{cm[0]!r}, en {cm[1]}; últimos {ULTIMOS} períodos: rho medio "
            f"{ul['rho_medio']!r}, amplitud de rho {ul['rho_amplitud']!r}, amplitud de E "
            f"{ul['E_amplitud']!r}")
    d = r["dominio"]
    if d is not None and (d["t_V"] is not None or d["t_D"] is not None):
        if d["t_V"] is not None:
            partes.append(f"V < 0 desde el período {d['t_V']}")
        if d["t_D"] is not None:
            partes.append(f"Df + Dg = 0 desde el período {d['t_D']}")
        if fin == "reposo":
            partes.append(f"el motor llega al reposo en el período {r['N']}")
    return "; ".join(partes)


# --- La receta de cada corrida ------------------------------------------------------------

class PrevioConError(Exception):
    """El estado base o el reposo de B1 dieron error: la corrida no se puede hacer."""


def estado_base(j, cache):
    """Estado base del juego j (se calcula una vez por juego)."""
    clave = clave_base(j)
    if clave not in cache["base"]:
        par = par_base(j)
        tray, err = correr_fase(par, None, None, 1)
        llego = err is None and llego_al_reposo(tray, 1)
        cache["base"][clave] = dict(juego=dict(j), N=len(tray) - 1, error=err, reposo=llego,
                                    final=dict(tray[-1]) if err is None else None)
    b = cache["base"][clave]
    if b["error"] is not None:
        raise PrevioConError(f"el estado base dio error en el período {b['error'][0]}: "
                             f"{b['error'][1]}")
    previos = [] if b["reposo"] else [f"el estado base no llegó al reposo (tope {TOPE})"]
    return b, previos


def reposo_b1(j, cache):
    """Reposo de B1 del juego j (se calcula una vez por juego). Devuelve (resumen de la
    corrida B1, último período completo, avisos de las fases previas)."""
    clave = clave_base(j) + (j["gl"],)
    if clave not in cache["b1"]:
        b, previos = estado_base(j, cache)
        espec = corrida(None, None, "B1", j, "B1", {})
        tray, err = correr_fase(par_base(j), {T_CAMBIO: cambio_b(j, False)}, dict(b["final"]),
                                T_CAMBIO)
        res = resumir(espec, tray, err, T_CAMBIO, T_CAMBIO, previos)
        cache["b1"][clave] = (res, dict(tray[-1]) if err is None else None, previos)
    res, final, previos = cache["b1"][clave]
    if final is None:
        raise PrevioConError(f"el reposo de B1 dio error: {res['detalle']}")
    if res["fin_motor"] != "reposo":
        previos = previos + [f"B1 no llegó al reposo ({res['fin_motor']})"]
    return res, final, previos


def correr_corrida(espec, cache, ref):
    """Una corrida de la robustez, con su receta: el estado base desde el estado inicial
    oficial; el reposo de B1 o de B2 desde el estado base; la provincia desde el reposo de
    B1. `ref` trae lo de las corridas de referencia."""
    j, tipo = espec["juego"], espec["tipo"]
    if tipo == "B1":
        res, _, _ = reposo_b1(j, cache)
        return dict(res, espec=espec)
    if tipo == "B2":
        b, previos = estado_base(j, cache)
        tray, err = correr_fase(par_base(j), {T_CAMBIO: cambio_b(j, True)}, dict(b["final"]),
                                T_CAMBIO)
        return resumir(espec, tray, err, T_CAMBIO, T_CAMBIO, previos)
    if tipo in ("usuaria", "emisora"):
        _, final_b1, previos = reposo_b1(j, cache)
        tray, err = correr_fase(par_b1(j), {T_CAMBIO: cambio_provincia(espec)}, dict(final_b1),
                                T_CAMBIO)
        res = resumir(espec, tray, err, T_CAMBIO, T_CAMBIO, previos)
        if espec["bloque"] == "referencia" and espec["caso"] == "D1" and err is None:
            res["final_completo"] = dict(tray[-1])     # punto de partida de la reversión
        return res
    if tipo == "reversion":
        # Desde el último período de la corrida D1 de referencia, con todas sus variables y
        # los parámetros de D1; gl = 26 desde el 51 y gl = 30 desde el 351. Una sola llamada.
        par0 = dict(par_b1(j), **cambio_provincia(espec))
        cambios = {T_CAMBIO: {"gl": 26.0}, T_VUELTA: {"gl": 30.0}}
        inicial = ref["D1"].get("final_completo")
        if inicial is None:
            raise PrevioConError("la corrida D1 de referencia no terminó bien")
        tray, err = correr_fase(par0, cambios, dict(inicial), T_VUELTA)
        return resumir(espec, tray, err, T_VUELTA, T_VUELTA)
    raise ValueError(tipo)


def resumen_fallido(espec, mensaje, formula=formula_robustez):
    """Una corrida que no se pudo hacer porque una fase previa dio error."""
    tipo_esp, chequeos = formula(espec)
    r = dict(espec=espec, N=None, contados=None, ultimo_cambio=None,
             final={v: None for v in VARS32}, error=(None, mensaje), colapso=None,
             previos=[mensaje], ultimos=None, cambio_ultimo=(0.0, None),
             fin_motor="error", dominio=None, termina="error", V_min=(None, None),
             rho_min=(None, None), rho_max=(None, None), piso=None, racha=None,
             esperado=tipo_esp, formula=chequeos, chequeos=[], error_formula=None,
             variable_error=None)
    r["detalle"] = mensaje
    return r


def fila_csv(r):
    e = r["espec"]
    j, p, tipo = e["juego"], e["propios"], e["tipo"]
    emisora = tipo in ("emisora", "reversion")
    valores = {"bloque": e["bloque"], "variante": e["variante"], "caso": e["caso"], "m": e["m"]}
    valores.update({v: j[v] for v in NOMBRES_JUEGO})
    valores["salario"] = "flexible" if tipo == "B2" else "rígido"
    valores["provincia"] = ("emisora" if emisora else "usuaria" if tipo == "usuaria"
                            else "ninguna")
    for v in ("tau", "x"):
        valores[v] = p[v] if tipo == "usuaria" else None
    for v in ("Tbar", "thetaP", "participacion", "n", "rho_inicial"):
        valores[v] = p[v] if emisora else None
    valores.update(termina=r["termina"], ultimo_periodo=r["N"], contados=r["contados"])
    valores.update(r["final"])
    valores.update(error_formula=r["error_formula"], variable_error=r["variable_error"],
                   periodos_piso=r["piso"], racha_piso=r["racha"], rho_min=r["rho_min"][0],
                   rho_max=r["rho_max"][0], V_min=r["V_min"][0], t_V_min=r["V_min"][1],
                   detalle=r["detalle"])
    return [celda(valores[c]) for c in COLUMNAS]


def texto_fin(r):
    """Cómo termina una corrida de la robustez o de la estabilidad, para el registro."""
    if r["N"] is None:
        return f"error en una fase previa ({r['detalle']})"
    if r["fin_motor"] == "error":
        txt = f"error del motor al calcular el período {r['error'][0]}"
    else:
        txt = f"{r['fin_motor']} en el período {r['N']}"
    if r["termina"] == FUERA:
        txt = f"fuera del dominio (el motor: {txt})"
    if r["error_formula"] is not None:
        txt += f"; mayor error contra la fórmula {r['error_formula']:.3e} ({r['variable_error']})"
    return txt


def paso_robustez(linea):
    """Las 168 corridas de la robustez; queda el resumen, una fila por corrida."""
    cache = {"base": {}, "b1": {}}
    ref = {}
    filas = []
    for espec in lista_robustez():
        try:
            r = correr_corrida(espec, cache, ref)
        except PrevioConError as err:
            r = resumen_fallido(espec, str(err))
        if espec["bloque"] == "referencia":
            ref[espec["caso"]] = r
        filas.append(r)
        linea(f"- {etiqueta(espec)}: {texto_fin(r)}")
    escribir_filas(ROBUSTEZ_CSV, COLUMNAS, [fila_csv(r) for r in filas])
    linea(f"Resumen: {relativa(ROBUSTEZ_CSV)} ({len(filas)} filas, {len(COLUMNAS)} columnas).")


def estadisticas_oscilacion(tray, r):
    """
    Las nueve columnas de las corridas que llegan al tope sin reposo: la media de rho y el
    máximo menos el mínimo de rho y de E en los últimos 5000 períodos; el máximo menos el
    mínimo de rho en cinco tramos seguidos (51 a 40000, 40001 a 80000, 80001 a 120000,
    120001 a 160000 y 160001 a 200000); y los períodos por vuelta: en los últimos 5000
    períodos, un máximo es un período t con rho_(t−1) < rho_t ≥ rho_(t+1) (t + 1 tiene que
    existir), y el dato es (último máximo − primer máximo) / (cantidad de máximos − 1).
    """
    extra = dict.fromkeys(COLUMNAS_EXTRA)
    if r["fin_motor"] != "sin reposo":
        return extra
    N = len(tray) - 1
    ul = r["ultimos"]
    extra["rho_medio_5000"] = ul["rho_medio"]
    extra["amplitud_rho_5000"] = ul["rho_amplitud"]
    extra["amplitud_E_5000"] = ul["E_amplitud"]
    for i, (desde, hasta) in enumerate(TRAMOS, start=1):
        if hasta <= N:
            rhos = [tray[t]["rho"] for t in range(desde, hasta + 1)]
            extra[f"amplitud_rho_tramo_{i}"] = max(rhos) - min(rhos)
    maximos = [t for t in range(max(N - ULTIMOS + 1, 1), N)
               if tray[t - 1]["rho"] < tray[t]["rho"] >= tray[t + 1]["rho"]]
    if len(maximos) >= 2:
        extra["periodos_por_vuelta"] = (maximos[-1] - maximos[0]) / (len(maximos) - 1)
    return extra


def paso_estabilidad(linea):
    """Las 16 corridas de la estabilidad, con la receta de la provincia emisora: reposo de
    B1 con los parámetros de la corrida, 50 períodos sin provincia y la emisora desde el 51.
    Queda el resumen, con las columnas de la robustez y nueve más."""
    cache = {"base": {}, "b1": {}}
    filas = []
    for espec in lista_estabilidad():
        try:
            _, final_b1, previos = reposo_b1(espec["juego"], cache)
            tray, err = correr_fase(par_b1(espec["juego"]), {T_CAMBIO: cambio_provincia(espec)},
                                    dict(final_b1), T_CAMBIO)
            r = resumir(espec, tray, err, T_CAMBIO, T_CAMBIO, previos, formula_estabilidad)
            r["extra"] = estadisticas_oscilacion(tray, r)
            del tray
        except PrevioConError as err:
            r = resumen_fallido(espec, str(err), formula_estabilidad)
            r["extra"] = dict.fromkeys(COLUMNAS_EXTRA)
        filas.append(r)
        txt = f"- {etiqueta(espec)}: {texto_fin(r)}"
        x = r["extra"]
        if x["amplitud_rho_5000"] is not None:
            txt += (f"; últimos {ULTIMOS} períodos: rho medio {cifra(x['rho_medio_5000'])}, "
                    f"amplitud de rho {cifra(x['amplitud_rho_5000'])}, amplitud de E "
                    f"{cifra(x['amplitud_E_5000'])}; amplitud de rho por tramo: "
                    + ", ".join(cifra(x[f"amplitud_rho_tramo_{i}"])
                                if x[f"amplitud_rho_tramo_{i}"] is not None else "—"
                                for i in range(1, len(TRAMOS) + 1))
                    + "; períodos por vuelta "
                    + (cifra(x["periodos_por_vuelta"]) if x["periodos_por_vuelta"] is not None
                       else "—"))
        linea(txt)
    escribir_filas(ESTABILIDAD_CSV, COLUMNAS + COLUMNAS_EXTRA,
                   [fila_csv(r) + [celda(r["extra"][c]) for c in COLUMNAS_EXTRA] for r in filas])
    linea(f"Resumen: {relativa(ESTABILIDAD_CSV)} ({len(filas)} filas, "
          f"{len(COLUMNAS) + len(COLUMNAS_EXTRA)} columnas).")


# =======================================================================================
# Paso «barridos»: 133 corridas que recorren los valores de un parámetro
# =======================================================================================

# Los diseños: FT, obligación fija y se ofrecen todos; FD, obligación fija y participación
# «descuento»; PR, obligación proporcional; FL, como FT con salario flexible; NF, como FT con
# impuesto nacional (n = 1); NP, como PR con impuesto nacional.
# Barrido A: la obligación, desde el reposo de B1. La de un punto j es j/20 de lo que cuesta
# contratar a todo el pool: Tbar = 2.5·j o thetaP = j/60.
GRILLA_J = (4, 6, 8, 10, 12, 14, 16, 18, 19, 21, 22, 24, 26, 28, 30, 32)
# Barridos B y C: la emisión por fuera del programa y el gasto nacional, desde el reposo de
# cada diseño.
GRILLA_GX = (2.5, 5.0, 7.5, 9.0, 11.0, 12.5, 15.0, 17.5, 20.0)
GRILLA_GL = (22.0, 24.0, 26.0, 27.0, 29.0, 30.0, 31.0, 32.0, 34.0, 36.0, 38.0)
PARTIDA_DISENO = {"FT": "P1", "FD": "P3", "PR": "P2", "FL": "P4"}
# Barrido D: la obligación con impuesto nacional, desde el reposo de B1.
GRILLA_TBAR_D = (55.0, 60.0, 70.0, 80.0, 90.0, 100.0, 110.0, 120.0)
GRILLA_THETAP_D = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)
# No están los puntos en que la obligación es exactamente igual a lo que entrega la provincia
# (j = 20, GX = 10 y gl = 28). De la igualdad se ocupa el paso «igualdad».

COLUMNAS_BARRIDOS = (("barrido", "diseno", "parametro", "valor", "z", "termina",
                      "ultimo_periodo", "contados") + VARS32
                     + ("primer_periodo_piso", "crecimiento_VM", "periodos_en_piso", "rho_min",
                        "V_min", "DfDg_min", "e_50", "cambio_e_pct", "error_formula",
                        "variable_error"))
PRECIOS_Y_COCIENTES = ("pf", "pfM", "rho", "e", "wf", "wg")


def lista_barridos():
    """Las 133 corridas, en la secuencia del CSV: (barrido, diseño, parámetro que cambia, su
    valor, receta)."""
    L = []

    def agregar(barrido, diseno, parametro, valor, origen, cambio):
        L.append((barrido, diseno, parametro, valor,
                  armar_receta("barridos", f"{barrido}, {diseno}, {parametro}={valor:g}",
                               PARTIDA[origen], {T_CAMBIO: cambio})))

    for diseno in ("FT", "FD", "PR"):
        for j in GRILLA_J:
            if diseno == "FT":
                cambio = dict(EMISORA, Tbar=2.5 * j)
            elif diseno == "FD":
                cambio = dict(EMISORA, Tbar=2.5 * j, participacion="descuento")
            else:
                cambio = dict(EMISORA, thetaP=j / 60)
            agregar("A", diseno, "j", j, "P0", cambio)
    for diseno in ("FT", "FD", "PR"):
        for gx in GRILLA_GX:
            agregar("B", diseno, "GX", gx, PARTIDA_DISENO[diseno], {"GX": gx})
    for diseno in ("FT", "FD", "PR", "FL"):
        for gl in GRILLA_GL:
            agregar("C", diseno, "gl", gl, PARTIDA_DISENO[diseno], {"gl": gl})
    for tbar in GRILLA_TBAR_D:
        agregar("D", "NF", "Tbar", tbar, "P0", dict(EMISORA, Tbar=tbar, n=1))
    for thp in GRILLA_THETAP_D:
        agregar("D", "NP", "thetaP", thp, "P0", dict(EMISORA, thetaP=thp, n=1))
    return L


def formula_barridos(par):
    """
    El reposo que da la fórmula en una corrida de los barridos, con los parámetros que rigen
    al final: {variable: valor}. None si la fórmula dice que no hay reposo (colapso).
    E0 = gl/theta y U0 = a − E0. Con salario rígido, pf = pg.
    """
    th, a, gl, pg = (par[v] for v in ("theta", "a", "gl", "pg"))
    pgM, kM, Tbar, thP, GX, n = (par[v] for v in ("pgM", "kM", "Tbar", "thetaP", "GX", "n"))
    fija = Tbar is not None
    todos = par["participacion"] == "todos"
    E0 = gl / th
    U0 = a - E0
    if par["phi_mas"] != 0.0:                       # FL: salario flexible
        pf = pg * th / (1 - th) * (a - gl) / gl
        return dict(E=a, pf=pf, rho=1.0, e=pgM / pf, HD=Tbar * pgM)
    pf = pg
    if n == 1:                                      # con impuesto nacional
        if fija:                                    # NF
            U = Tbar * pgM
            E = a - U
            rho = 1 - U0 / (Tbar * pgM)
            VM = Tbar / kM
        else:                                       # NP
            E = E0 / (1 + thP)
            U = a - E
            rho = thP * E / U
            VM = U / (pgM * kM)
        return dict(E=E, U=U, pf=pf, rho=rho, e=rho * pgM / pf, HU=U, HD=0.0, VM=VM)
    S = Tbar * pgM if fija else thP * E0            # lo que absorbe la obligación, en horas
    Q = U0 + GX * pgM                               # lo que entrega la provincia, en horas
    if S == Q:
        raise ValueError("La obligación es igual a lo que entrega la provincia: ese punto no es "
                         "de los barridos.")
    if S > Q:                                       # la obligación alcanza: rho = 1
        return dict(E=E0, U=U0, pf=pf, rho=1.0, e=pgM / pf, HU=U0, HD=S - Q,
                    VM=(U0 / pgM + GX) / kM)
    if fija and todos:                              # FT: no alcanza, colapso
        return None
    if fija:                                        # FD: no alcanza, con descuento
        rho = (Tbar - GX) * pgM / U0
        return dict(E=E0, U=U0, pf=pf, rho=rho, e=rho * pgM / pf, HU=(Tbar - GX) * pgM, HD=0.0,
                    VM=Tbar / kM)
    rho = S / Q                                     # PR: no alcanza
    return dict(E=E0, U=U0, pf=pf, rho=rho, e=rho * pgM / pf, HU=U0, HD=0.0,
                VM=(U0 / pgM + GX) / kM)


def error_barridos(v, x, f):
    """Error contra la fórmula en los barridos: relativo en los precios y los cocientes;
    |x − f| / max(|f|, 1) en las horas, los saldos y los flujos."""
    if v in PRECIOS_Y_COCIENTES:
        return sin_nan(abs(x - f) / abs(f))
    return sin_nan(abs(x - f) / max(abs(f), 1.0))


def fila_barridos(barrido, diseno, parametro, valor, receta, tray):
    n = len(tray) - 1
    u, colapso = tray[-1], tray.colapso
    fila = [barrido, diseno, parametro, valor, valor / 20 if barrido == "A" else None,
            termina(tray, T_CAMBIO), n, n - (T_CAMBIO - 1)]
    fila += [u[v] for v in VARS32]
    fila += ([colapso["primer_periodo_piso"], colapso["crecimiento_VM"]] if colapso is not None
             else [None, None])
    fila += [sum(1 for t in range(T_CAMBIO, n + 1) if tray[t]["en_piso"]),
             minimo(tray, "rho", T_CAMBIO)[0], minimo(tray, "V")[0],
             min(tray[t]["Df"] + tray[t]["Dg"] for t in range(1, n + 1))]
    e_50 = tray[T_CAMBIO - 1]["e"]
    fila += [e_50, 100.0 * (u["e"] / e_50 - 1.0)] if barrido in ("B", "C") else [None, None]
    formula = formula_barridos(parametros_finales(receta))
    if formula is not None and colapso is None:
        errores = {v: error_barridos(v, u[v], f) for v, f in formula.items()}
        peor = max(errores, key=lambda v: errores[v])
        fila += [errores[peor], peor]
    else:
        fila += [None, None]
    return fila


def paso_barridos(linea):
    """Las 133 corridas, una fila por corrida, y las dos trayectorias completas."""
    filas = []
    for barrido, diseno, parametro, valor, receta in lista_barridos():
        tray = correr_receta(receta)
        filas.append(fila_barridos(barrido, diseno, parametro, valor, receta, tray))
        linea(f"- {receta['corrida']}: {como_termina(tray, receta['busca'])}")
        del tray
    escribir_filas(BARRIDOS_CSV, COLUMNAS_BARRIDOS, [[celda(x) for x in fila] for fila in filas])
    linea(f"Resumen: {relativa(BARRIDOS_CSV)} ({len(filas)} filas, "
          f"{len(COLUMNAS_BARRIDOS)} columnas).")
    for clave in claves_del_paso("barridos"):
        correr_y_guardar(clave, linea)


# =======================================================================================
# Paso «reacciones»: 19 corridas completas y un resumen de 23 filas
# =======================================================================================

VARS_REACCIONES = ("E", "U", "HU", "U_menos_HU", "HD", "rho", "e", "pf", "DM", "VM")
COLUMNAS_REACCIONES = (("caso", "parte_de", "desde_el_periodo_1", "desde_el_periodo_51",
                        "termina", "ultimo_periodo", "contados_desde_51")
                       + tuple(f"{v}_{s}" for v in VARS_REACCIONES for s in ("50", "ultimo"))
                       + ("cambio_pf_pct", "cambio_e_pct", "rho_min_desde_51",
                          "periodo_rho_min", "periodos_rho_menor_0.99",
                          "ultimo_periodo_rho_menor_0.99"))


def periodos_rho_bajo(tray):
    """Los períodos desde el 51 con rho por debajo de 0.99."""
    return [t for t in range(T_CAMBIO, len(tray)) if tray[t]["rho"] < RHO_099]


def fila_reacciones(caso, origen, texto1, texto51, tray):
    n = len(tray) - 1
    a, u = tray[T_CAMBIO - 1], tray[n]
    fila = [caso, origen, texto1, texto51, termina(tray, T_CAMBIO), n, n - (T_CAMBIO - 1)]
    for v in VARS_REACCIONES:
        fila += [dato(a, v), dato(u, v)]
    bajos = periodos_rho_bajo(tray)
    fila += [100.0 * (u["pf"] / a["pf"] - 1.0),
             100.0 * (u["e"] / a["e"] - 1.0) if a["e"] != 0.0 else None,
             *minimo(tray, "rho", T_CAMBIO), len(bajos), bajos[-1] if bajos else None]
    return fila


def escribir_resumen(paso, columnas, filas, linea):
    """El resumen de un paso, resultados/<paso>/resumen.csv."""
    ruta = RESULTADOS / paso / "resumen.csv"
    escribir_filas(ruta, columnas, [[celda(x) for x in fila] for fila in filas])
    linea(f"Resumen: {relativa(ruta)} ({len(filas)} filas, {len(columnas)} columnas).")


def paso_reacciones(linea):
    """Las 23 corridas con la obligación que sigue al pool (regla_m), con tope de horas
    (cupo) o con el programa como piso del salario en pesos (piso)."""
    filas = []
    for caso, origen, _, _, texto1, texto51 in REACCIONES:
        tray = correr_y_guardar(f"reacciones/{caso}", linea)
        filas.append(fila_reacciones(caso, origen, texto1, texto51, tray))
    escribir_resumen("reacciones", COLUMNAS_REACCIONES, filas, linea)


# =======================================================================================
# Paso «recesion»: 20 corridas completas y un resumen de 26 filas
# =======================================================================================

VARS_RECESION = ("E", "U", "HU", "U_menos_HU", "HD", "rho", "e", "e_neto", "pf", "DM", "VM",
                 "p_DP", "TP", "B")
COLUMNAS_DESDE_51 = ("pool_max", "periodo_pool_max", "sin_empleo_max", "periodo_sin_empleo_max",
                     "exceso_sin_empleo", "HU_max", "p_DP_max", "VM_max", "periodo_VM_max",
                     "DM_max", "HD_max", "rho_min", "periodo_rho_min", "e_neto_min",
                     "periodos_rho_menor_0.99", "ultimo_rho_menor_0.99_contado",
                     "periodos_SuM_mayor_1e-7")
COLUMNAS_FONDO = ("fondo_en_periodos_de_recaudacion", "fondo_en_pesos", "TP_de_PU",
                  "B_periodo_450", "B_min_51_a_450")
COLUMNAS_RECESION = (("caso", "parte_de", "n", "termina", "ultimo_periodo", "periodos_contados")
                     + tuple(f"{v}_{s}" for v in VARS_RECESION for s in ("50", "ultimo"))
                     + COLUMNAS_DESDE_51 + COLUMNAS_FONDO)
SUM_MIN = 1e-7      # el resumen cuenta los períodos con SuM por encima de esto


def fila_recesion(caso, origen, n, receta, tray):
    """Una fila del resumen. Los períodos de los máximos y de los mínimos son los primeros en
    que ocurren. Con la emisora apagada, las columnas de rho, e_neto y SuM van vacías."""
    ultimo = len(tray) - 1
    a, u = tray[T_CAMBIO - 1], tray[ultimo]
    fila = [caso, origen, n, termina(tray, receta["busca"]), ultimo, ultimo - (T_CAMBIO - 1)]
    for v in VARS_RECESION:
        fila += [dato(a, v), dato(u, v)]
    fila += [*maximo(tray, "pool", T_CAMBIO), *maximo(tray, "U_menos_HU", T_CAMBIO)]
    antes = dato(a, "U_menos_HU")
    fila.append(math.fsum(dato(tray[t], "U_menos_HU") - antes
                          for t in range(T_CAMBIO, ultimo + 1)))
    fila += [maximo(tray, "HU", T_CAMBIO)[0], maximo(tray, "p_DP", T_CAMBIO)[0],
             *maximo(tray, "VM", T_CAMBIO), maximo(tray, "DM", T_CAMBIO)[0],
             maximo(tray, "HD", T_CAMBIO)[0]]
    if receta["par0"]["provincia_emisora"]:
        bajos = periodos_rho_bajo(tray)
        fila += [*minimo(tray, "rho", T_CAMBIO), minimo(tray, "e_neto", T_CAMBIO)[0], len(bajos),
                 bajos[-1] - (T_CAMBIO - 1) if bajos else 0,
                 sum(1 for t in range(T_CAMBIO, ultimo + 1) if tray[t]["SuM"] > SUM_MIN)]
    else:
        fila += [None] * 6
    return fila + [None] * len(COLUMNAS_FONDO)


def buscar_fondo(receta):
    """
    El menor fondo que hay que sumarle a la caja B del estado de partida para que U quede por
    debajo de 1e-6 en los períodos 51 a 450: cincuenta pasos de bisección entre 0 y cuatro
    períodos de recaudación. Devuelve el extremo de arriba y su corrida.
    """
    partida = estado_de_partida(receta)

    def con_fondo(fondo):
        estado = dict(partida)
        estado["B"] = estado["B"] + fondo
        return correr_receta(receta, estado)

    def alcanza(fondo):
        return maximo(con_fondo(fondo), "U", T_CAMBIO)[0] < TOL_FONDO

    abajo, arriba = 0.0, MAX_FONDO * partida["TP"]
    if alcanza(abajo) or not alcanza(arriba):
        raise RuntimeError(f"{receta['corrida']}: el fondo no está entre los extremos de la "
                           f"búsqueda.")
    for _ in range(PASOS_FONDO):
        medio = abajo + 0.5 * (arriba - abajo)
        if alcanza(medio):
            arriba = medio
        else:
            abajo = medio
    return arriba, con_fondo(arriba)


def fila_fondo(caso, n, fondo, TP, tray):
    """La fila de una búsqueda: sólo van el fondo, la recaudación del estado de partida y la
    caja."""
    ultimo = len(tray) - 1
    return ([caso, "PU", n, f"{N_FONDO} períodos sin corte", ultimo, ultimo - (T_CAMBIO - 1)]
            + [None] * (2 * len(VARS_RECESION) + len(COLUMNAS_DESDE_51))
            + [fondo / TP, fondo, TP, tray[N_FONDO]["B"], minimo(tray, "B", T_CAMBIO)[0]])


def paso_recesion(linea):
    """Los estados de partida propios del paso, las 24 corridas y las dos búsquedas."""
    for origen in ("PU", "P1a", "P1b", "P1c", "P1d"):
        correr_y_guardar(f"recesion/{origen}", linea)
    filas = []
    for caso, origen, n, _ in RECESION:
        tray = correr_y_guardar(f"recesion/{caso}", linea)
        filas.append(fila_recesion(caso, origen, n, RECETAS[f"recesion/{caso}"], tray))
    for caso, n in FONDOS:
        receta = RECETAS[f"recesion/{caso}"]
        fondo, tray = buscar_fondo(receta)
        TP = estado_de_partida(receta)["TP"]
        filas.append(fila_fondo(caso, n, fondo, TP, tray))
        linea(f"- {caso}: el menor fondo son {cifra(fondo)} pesos, {cifra(fondo / TP)} períodos "
              f"de recaudación (va al resumen)")
    escribir_resumen("recesion", COLUMNAS_RECESION, filas, linea)


# =======================================================================================
# Paso «circulacion»: 9 corridas completas y un resumen de 13 filas
# =======================================================================================

COLUMNAS_CIRCULACION = ("caso", "se_compara_con", "parte_de", "desde_el_51", "Tbar",
                        "participacion", "circ", "termina", "ultimo_periodo",
                        "periodos_contados", "U", "HU", "HC", "sin_empleo", "HD", "rho", "e",
                        "e_neto", "VM", "rho_min", "periodo_rho_min", "periodos_rho_menor_0.99",
                        "sin_empleo_max", "VM_max")


def termina_circulacion(tray, desde):
    """Cómo termina una corrida, con dos distinciones más: el reposo con rho en el piso, y la
    marca de colapso cuando VM no crece durante la racha en el piso (no es un colapso)."""
    if tray.colapso is not None:
        racha = tray[tray.colapso["inicio_racha"]]
        crece = tray.colapso["crecimiento_VM"] > 0 and tray[-1]["VM"] > racha["VM"]
        return f"colapso: {motor.MENSAJE_COLAPSO}" if crece else "sobrante en absorción"
    if llego_al_reposo(tray, desde):
        return "reposo con la moneda en el piso" if tray[-1]["en_piso"] else "reposo"
    return "NO llegó al reposo (tope)"


def fila_circulacion(caso, compara, parte_de, texto, receta, tray):
    par = parametros_finales(receta)
    todos = par["participacion"] == "todos"

    def horas_circ(x):
        # HC: las horas del pool que contratan los dueños de la moneda provincial. Son las que
        # se ofrecen por ella, F(rho)·U, menos las que toma el programa.
        return (1.0 if todos else min(1.0, x["rho"])) * x["U"] - x["HU"]

    def sin_empleo(x):
        return x["U"] - x["HU"] - horas_circ(x)

    n = len(tray) - 1
    u = tray[n]
    rho_min, t_rho_min = minimo(tray, "rho", T_CAMBIO)
    return [caso, compara, parte_de, texto, par["Tbar"], par["participacion"], par["circ"],
            termina_circulacion(tray, receta["busca"]), n, n - (T_CAMBIO - 1), u["U"], u["HU"],
            horas_circ(u), sin_empleo(u), u["HD"], u["rho"], u["e"], dato(u, "e_neto"), u["VM"],
            rho_min, t_rho_min, len(periodos_rho_bajo(tray)),
            max(sin_empleo(tray[t]) for t in range(T_CAMBIO, n + 1)),
            maximo(tray, "VM", T_CAMBIO)[0]]


def paso_circulacion(linea):
    """C1 a C9, el estado de partida de C8 y C9 y las cuatro corridas sin circulación con que
    se comparan. Esas cuatro son de otros pasos: acá sólo dan su fila del resumen."""
    filas = []
    for caso, _, _, parte_de, texto, compara in CIRCULACION:
        clave = f"circulacion/{caso}"
        tray = correr_y_guardar(clave, linea)
        if compara is not None:
            filas.append(fila_circulacion(caso, compara, parte_de, texto, RECETAS[clave], tray))
    for caso, clave, parte_de, texto in COMPARACION:
        tray = correr(clave)
        filas.append(fila_circulacion(caso, None, parte_de, texto, RECETAS[clave], tray))
        linea(f"- {caso}, sin circulación (la corrida {clave}): "
              f"{como_termina(tray, RECETAS[clave]['busca'])} (va al resumen)")
    escribir_resumen("circulacion", COLUMNAS_CIRCULACION, filas, linea)


# =======================================================================================
# Paso «igualdad»: dos corridas; queda sólo el resumen
# =======================================================================================

VARS_IGUALDAD = ("rho", "e", "U", "HU", "HD", "DM", "VM", "SuM")


def paso_igualdad(linea):
    """La obligación (50) es igual a lo que cuesta contratar a todo el pool. Las dos corridas
    son iguales salvo el rho con que empieza la provincia."""
    filas = []
    for corrida_i, rho_inicial in IGUALDAD:
        tray = correr_y_guardar(f"igualdad/{corrida_i}", linea)
        for t in PERIODOS_IGUALDAD:
            if t < len(tray):
                filas.append([corrida_i, rho_inicial, t] + [tray[t][v] for v in VARS_IGUALDAD])
        del tray
    escribir_resumen("igualdad", ("corrida", "rho_inicial", "periodo") + VARS_IGUALDAD, filas,
                     linea)


# =======================================================================================
# Paso «parametros»: la receta de cada corrida; no corre nada
# =======================================================================================

COLUMNAS_PARAMETROS = (("paso", "corrida", "archivo", "parte_de", "hasta", "desde_el_periodo")
                       + motor.NOMBRES_PARAMETROS + ("ademas",))


def texto_parametro(x):
    """El valor que recibe el motor: None, True, False, un entero, un número con precisión
    completa o un texto."""
    return numero(x) if isinstance(x, float) else str(x)


def filas_parametros(receta):
    """Una fila por tramo. Un tramo empieza en el período desde el que rige un juego de
    parámetros; el primero, en el 1."""
    archivo = relativa(receta["archivo"]) if receta["archivo"] is not None else ""
    hasta = "corte" if receta["hasta"] is None else str(receta["hasta"])
    par = dict(receta["par0"])
    filas = []
    for t in sorted({1} | set(receta["cambios"]) | set(receta["ademas"])):
        par.update(receta["cambios"].get(t, {}))
        filas.append([receta["paso"], receta["corrida"], archivo, receta["parte_de"], hasta,
                      str(t)] + [texto_parametro(par[v]) for v in motor.NOMBRES_PARAMETROS]
                     + [receta["ademas"].get(t, "")])
    return filas


def paso_parametros(linea):
    """Escribe las recetas de las que salen las corridas de los demás pasos."""
    filas = [fila for receta in RECETAS.values() for fila in filas_parametros(receta)]
    escribir_filas(PARAMETROS_CSV, COLUMNAS_PARAMETROS, filas)
    linea(f"- {len(RECETAS)} corridas, {len(filas)} filas (una por tramo) y "
          f"{len(COLUMNAS_PARAMETROS)} columnas → {relativa(PARAMETROS_CSV)}")


# =======================================================================================
# Paso «tablas»: las ocho tablas de apoyo, a partir de los archivos de resultados/
# =======================================================================================

class Falta(Exception):
    """Falta un archivo de resultados/ para armar una tabla."""


class Datos:
    """Lo que se lee de resultados/, una sola vez."""

    def __init__(self):
        self._casos = {}
        self._resumenes = {}
        self._comparaciones = {}

    def caso(self, nombre):
        """Las filas de resultados/casos/<nombre>.csv: la fila t es el período t."""
        if nombre not in self._casos:
            ruta = CASOS_DIR / f"{nombre}.csv"
            if not ruta.is_file():
                raise Falta(f"falta {relativa(ruta)}")
            with open(ruta, encoding="utf-8", newline="") as archivo:
                lector = csv.reader(archivo)
                cabecera = next(lector)
                self._casos[nombre] = [dict(zip(cabecera, map(float, fila))) for fila in lector]
        return self._casos[nombre]

    def resumen(self, ruta):
        """Las filas de un resumen (robustez o estabilidad), como texto."""
        if ruta not in self._resumenes:
            if not ruta.is_file():
                raise Falta(f"falta {relativa(ruta)}")
            with open(ruta, encoding="utf-8", newline="") as archivo:
                self._resumenes[ruta] = list(csv.DictReader(archivo))
        return self._resumenes[ruta]

    def comparacion(self, clave):
        """Un caso contra su fórmula: el último período, cómo termina y cada comparación."""
        if clave not in self._comparaciones:
            filas = self.caso(clave)
            u, ant = filas[-1], filas[-2]
            par = parametros_del_caso(clave)
            tipo, chequeos = formula_caso(clave, u)
            comps = []
            for v, modo, valor in chequeos:
                if v == "horas_provinciales":
                    obt = u["pf"] * u["DP"]
                elif v == "crecimiento_VM":
                    obt = u["VM"] - ant["VM"]
                else:
                    obt = u[v]
                if modo == "menor":
                    comps.append((v, modo, 0.0, obt, sin_nan(abs(obt))))
                elif valor == 0.0:
                    comps.append((v, modo, valor, obt, sin_nan(abs(obt))))
                else:
                    comps.append((v, modo, valor, obt, sin_nan(abs(obt - valor) / abs(valor))))
            error = None
            if tipo == "reposo":
                error = max(c[4] for c in comps if c[1] == "igual")
            self._comparaciones[clave] = dict(filas=filas, u=u, ant=ant, N=len(filas) - 1,
                                              par=par, tipo=tipo, comps=comps, error=error,
                                              termina=termina_csv(filas, par))
        return self._comparaciones[clave]


# Qué fórmula corresponde a cada caso.
CLASE_CASO = dict({"base": "base", "B1": "B con pf = pg", "B4": "B", "B5": "B",
                   "B2": "B flexible", "B3": "B flexible", "G4": "emisora flexible"},
                  **{c: "usuaria" for c in CLAVES_C},
                  **{c: "emisora" for c in CLAVES_D + CLAVES_G if c != "G4"})


def parametros_del_caso(caso):
    """Los parámetros que rigen al final de la corrida del caso."""
    return parametros_finales(RECETAS[f"casos/{caso}"])


def formula_caso(clave, u):
    """
    Lo esperado en el reposo de un caso, con los parámetros que rigen al final de la
    corrida. Devuelve (tipo, chequeos), como formula_robustez. E0 = gl/theta; U0 = a − E0.
    En los casos con salario rígido, salvo B4 y B5, pf = pg. En B1, B4 y B5,
    E = gl·[1 + (pf/pg)·(1−theta)/theta], con el pf del último período (u).
    """
    par = parametros_del_caso(clave)
    clase = CLASE_CASO[clave]
    if clase in ("emisora", "emisora flexible"):
        return formula_emisora(par, flexible=clase == "emisora flexible")
    th, pg, a, k, gl = (par[v] for v in ("theta", "pg", "a", "k", "gl"))
    I, M = "igual", "menor"
    if clase == "base":
        return "reposo", [("E", I, a), ("U", M, 1e-4), ("pf", I, pg),
                          ("V", I, (a / pg) * (1 - th) / k)]
    if clase in ("B con pf = pg", "B"):
        E = gl * (1 + (u["pf"] / pg) * (1 - th) / th)
        chequeos = [("E", I, E), ("U", I, a - E)]
        if clase == "B con pf = pg":
            chequeos.append(("pf", I, pg))
        chequeos.append(("V", I, (gl / pg) * (1 - th) / (th * k)))
        return "reposo", chequeos
    if clase == "B flexible":
        return "reposo", [("E", I, a), ("U", M, 1e-4),
                          ("pf", I, pg * th / (1 - th) * (a - gl) / gl)]
    if clase == "usuaria":
        E0 = gl / th
        tau = par["tau"]
        E = E0 if par["x"] == 0 else E0 / (1 - tau)
        return "reposo", [("E", I, E), ("U", I, a - E), ("pf", I, pg),
                          ("horas_provinciales", I, tau * E)]
    raise ValueError(clave)


def termina_csv(filas, par):
    """Cómo termina un caso, a partir de su CSV: colapso si las últimas 1000 filas tienen
    rho en el piso (pfM = 1e-12·pgM) y VM crece en cada una («sobrante en absorción» si no
    crece); reposo si las dos últimas filas cumplen el criterio de reposo; si no, sin
    reposo."""
    N = len(filas) - 1
    racha = 0
    if par["provincia_emisora"]:
        piso_M = motor.PISO_RHO * par["pgM"]
        for t in range(N, 0, -1):
            if filas[t]["pfM"] != piso_M:
                break
            racha += 1
    if racha >= motor.PERIODOS_COLAPSO:
        crece = all(filas[t]["VM"] - filas[t - 1]["VM"] > 0.0 for t in range(N - racha + 1, N + 1))
        return "colapso" if crece else "sobrante en absorción"
    if N >= 1 and en_reposo(filas[N - 1], filas[N]):
        return "reposo"
    return "sin reposo"


# De dónde parte cada choque, como lo dice la tabla 5.
TEXTO_PARTIDA = {
    "D1": "reposo de D1",
    "D9": "reposo de D9",
    "P3": "reposo de D1 con descuento",
    "P4": f"reposo de B2 con emisora (Tbar={texto_valor(CAMBIOS_P['P4'][1]['Tbar'])})",
    "D6": "reposo de D6",
    "D8": "reposo de D8",
}


def obligacion(par):
    if par["Tbar"] is not None:
        return f"Tbar={texto_valor(par['Tbar'])}"
    return f"thetaP={texto_valor(par['thetaP'])}"


def texto_choque(clave):
    _, choque = CHOQUES[clave]
    if clave == "G5":
        return f"pg y pf divididos por {texto_valor(FACTOR_G5)}"
    return ", ".join(f"{v}={texto_valor(x)}" for v, x in choque.items())


def tabla_1(datos):
    columnas = ("caso", "gl", "pg", "phi_mas", "ultimo_periodo", "E", "U", "pf", "wf", "V",
                "error")
    filas = []
    for c in ("base",) + CLAVES_B:
        k = datos.comparacion(c)
        u, par = k["u"], k["par"]
        filas.append([c, par["gl"], par["pg"], par["phi_mas"], k["N"], u["E"], u["U"], u["pf"],
                      u["wf"], u["V"], k["error"]])
    return columnas, filas


def tabla_2(datos):
    columnas = ("caso", "tau", "x", "ultimo_periodo", "E", "U", "horas_provinciales",
                "horas_privadas", "horas_nacion", "B", "error")
    filas = []
    for c in CLAVES_C:
        k = datos.comparacion(c)
        u, par = k["u"], k["par"]
        filas.append([c, par["tau"], par["x"], k["N"], u["E"], u["U"], u["pf"] * u["DP"],
                      u["pf"] * u["Df"], par["pg"] * u["Dg"], u["B"], k["error"]])
    return columnas, filas


def tabla_3(datos):
    columnas = ("caso", "obligacion", "participacion", "rho_inicial", "termina",
                "ultimo_periodo", "E", "U", "HU", "HD", "rho", "e", "VM", "crecimiento_VM",
                "error")
    filas = []
    for c in ("D1", "D2", "D3", "D4", "D5", "D9"):
        k = datos.comparacion(c)
        u, par = k["u"], k["par"]
        crec = u["VM"] - k["ant"]["VM"] if k["tipo"] == "colapso" else None
        filas.append([c, obligacion(par), par["participacion"], par["rho_inicial"],
                      k["termina"], k["N"], u["E"], u["U"], u["HU"], u["HD"], u["rho"], u["e"],
                      u["VM"], crec, k["error"]])
    return columnas, filas


def tabla_4(datos):
    columnas = ("caso", "obligacion", "n", "ultimo_periodo", "E", "U", "HU", "rho", "e", "VM",
                "V", "E_mas_rho_U", "V_min", "error")
    filas = []
    for c in ("D1", "D6", "D7", "D9", "D8"):
        k = datos.comparacion(c)
        u, par = k["u"], k["par"]
        V_min = min(f["V"] for f in k["filas"][T_CAMBIO:])
        filas.append([c, obligacion(par), par["n"], k["N"], u["E"], u["U"], u["HU"], u["rho"],
                      u["e"], u["VM"], u["V"], u["E"] + u["rho"] * u["U"], V_min, k["error"]])
    return columnas, filas


VARS_TABLA_5 = ("E", "U", "pf", "rho", "e", "HU", "HD")


def tabla_5(datos):
    columnas = (("caso", "parte_de", "choque", "termina", "ultimo_periodo", "contados")
                + tuple(f"{v}_{s}" for v in VARS_TABLA_5 for s in ("50", "fin"))
                + ("cambio_e_pct", "error"))
    filas = []
    for c in CLAVES_G:
        k = datos.comparacion(c)
        u = k["u"]
        f50 = k["filas"][T_CAMBIO - 1]
        fila = [c, TEXTO_PARTIDA[CHOQUES[c][0]], texto_choque(c), k["termina"], k["N"],
                k["N"] - (T_CAMBIO - 1)]
        for v in VARS_TABLA_5:
            fila += [f50[v], u[v]]
        fila += [100.0 * (u["e"] / f50["e"] - 1.0), k["error"]]
        filas.append(fila)
    return columnas, filas


def tabla_6(datos):
    filas_r = datos.resumen(ROBUSTEZ_CSV)
    partes = []
    for f in filas_r:
        if f["bloque"] not in partes:
            partes.append(f["bloque"])
    columnas = ("parte", "corridas", "reposo", "colapso", "sin_reposo", "error_del_motor",
                "fuera_del_dominio", "mayor_error_formula")

    def fila(nombre, sub):
        def cuenta(termina):
            return sum(1 for f in sub if f["termina"] == termina)
        errores = [float(f["error_formula"]) for f in sub if f["error_formula"] != ""]
        return [nombre, len(sub), cuenta("reposo"), cuenta("colapso"), cuenta("sin reposo"),
                cuenta("error"), cuenta(FUERA), max(errores) if errores else None]

    filas = [fila(p, [f for f in filas_r if f["bloque"] == p]) for p in partes]
    filas.append(fila("Total", filas_r))
    return columnas, filas


def tabla_7(datos):
    columnas = ("parte", "caso", "phiM", "m", "rho_inicial", "termina", "contados", "rho",
                "E_por_m", "error_formula", "rho_medio_5000", "amplitud_rho_5000",
                "amplitud_E_por_m_5000", "amplitud_rho_tramo_4", "amplitud_rho_tramo_5",
                "vuelta_por_m", "rho_max", "V_min")
    filas = []
    for f in datos.resumen(ESTABILIDAD_CSV):
        def num(clave):
            return float(f[clave]) if f[clave] != "" else None
        m = int(f["m"])
        reposo = f["termina"] == "reposo"
        amp_E = num("amplitud_E_5000")
        vuelta = num("periodos_por_vuelta")
        filas.append([f["bloque"], f["caso"], num("phiM"), m, num("rho_inicial"), f["termina"],
                      int(f["contados"]) if f["contados"] != "" else None,
                      num("rho") if reposo else None,
                      num("E") * m if reposo else None,
                      num("error_formula") if reposo else None,
                      num("rho_medio_5000"), num("amplitud_rho_5000"),
                      amp_E * m if amp_E is not None else None,
                      num("amplitud_rho_tramo_4"), num("amplitud_rho_tramo_5"),
                      vuelta / m if vuelta is not None else None,
                      num("rho_max"), num("V_min")])
    return columnas, filas


CASOS_POR_TABLA = ((1, ("base",) + CLAVES_B), (2, CLAVES_C),
                    (3, ("D1", "D2", "D3", "D4", "D5", "D9")),
                    (4, ("D1", "D6", "D7", "D9", "D8")), (5, CLAVES_G))


def tabla_8(datos):
    """Una fila por caso y variable: todas las comparaciones contra fórmulas de las tablas 1
    a 5. Un caso que está en dos tablas (D1 y D9) va una sola vez, con la primera."""
    columnas = ("tabla", "caso", "variable", "valor_formula", "simulacion", "error")
    filas = []
    vistos = []
    for numero_tabla, casos in CASOS_POR_TABLA:
        for c in casos:
            if c in vistos:
                continue
            vistos.append(c)
            for v, modo, valor, obt, err in datos.comparacion(c)["comps"]:
                filas.append([numero_tabla, c, v, valor, obt, err])
    return columnas, filas


TABLAS = (
    ("tabla_1_linea_de_base", "Tabla de apoyo 1. Línea de base",
     "Último período de cada corrida. `error`: el mayor error contra la fórmula del reposo "
     "(relativo; absoluto donde la fórmula da cero).", tabla_1),
    ("tabla_2_provincia_usuaria", "Tabla de apoyo 2. Provincia usuaria",
     "Último período de cada corrida. Horas provinciales pf·DP, privadas pf·Df y de la Nación "
     "pg·Dg. `error`: el mayor error contra la fórmula del reposo.", tabla_2),
    ("tabla_3_provincia_emisora", "Tabla de apoyo 3. Provincia emisora",
     "Último período de cada corrida. `crecimiento_VM`: VM del último período menos el del "
     "anterior, en la corrida que colapsa. `error`: el mayor error contra la fórmula del "
     "reposo; vacío donde la fórmula dice que no hay reposo.", tabla_3),
    ("tabla_4_impuesto_nacional", "Tabla de apoyo 4. Impuesto nacional",
     "Último período de cada corrida. `E_mas_rho_U` = E + rho·U; `V_min`: el menor V desde el "
     "período 51. `error`: el mayor error contra la fórmula del reposo.", tabla_4),
    ("tabla_5_choques", "Tabla de apoyo 5. Choques",
     "`_50`: período 50, el último antes del choque; `_fin`: último período. "
     "`cambio_e_pct` = 100·(e_fin/e_50 − 1). `error`: el mayor error contra la fórmula del "
     "reposo; vacío donde la fórmula dice que no hay reposo.", tabla_5),
    ("tabla_6_robustez", "Tabla de apoyo 6. Robustez",
     "Cuántas corridas de cada parte terminan de cada forma. `mayor_error_formula`: el mayor "
     "error contra la fórmula entre las corridas de la parte.", tabla_6),
    ("tabla_7_estabilidad", "Tabla de apoyo 7. Estabilidad",
     "En las corridas sin reposo, `rho`, `E_por_m` y `error_formula` van vacíos; las amplitudes "
     "son el máximo menos el mínimo en los últimos 5000 períodos y en los tramos 4 (períodos "
     "120001 a 160000) y 5 (160001 a 200000). `vuelta_por_m`: períodos por vuelta divididos "
     "por m. `rho_max` y `V_min`: desde el período 51.", tabla_7),
    ("tabla_8_formulas", "Tabla de apoyo 8. Fórmulas contra simulación",
     "Todas las comparaciones contra fórmulas de las tablas de apoyo 1 a 5, una por caso y "
     "variable (D1 y D9 van una vez, con la tabla de apoyo 3). Donde la fórmula pide «menor "
     "que 1e-4», `valor_formula` es 0 y `error` es el valor absoluto.", tabla_8),
)
COLUMNAS_ERROR = ("error", "mayor_error_formula", "error_formula")


def texto_md(x, es_error):
    """Número para el Markdown: punto decimal; seis decimales; los enteros, sin decimales; en
    notación científica con tres decimales, las columnas de error y todo número distinto de
    cero menor que 1e-4 en valor absoluto."""
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if isinstance(x, int) and not isinstance(x, bool):
        return str(x)
    x = float(x) + 0.0
    if es_error or (x != 0.0 and abs(x) < 1e-4):
        return f"{x:.3e}"
    return f"{x:.6f}"


def escribir_tabla(nombre, titulo, nota, columnas, filas):
    escribir_filas(TABLAS_DIR / f"{nombre}.csv", columnas,
                   [[celda(x) for x in fila] for fila in filas])
    numericas = []
    for i in range(len(columnas)):
        valores = [fila[i] for fila in filas if fila[i] is not None]
        numericas.append(bool(valores) and all(isinstance(x, (int, float)) for x in valores))
    lineas = [f"# {titulo}", "", nota, "",
              "| " + " | ".join(columnas) + " |",
              "|" + "|".join("---:" if num else ":---" for num in numericas) + "|"]
    for fila in filas:
        lineas.append("| " + " | ".join(texto_md(x, columnas[i] in COLUMNAS_ERROR)
                                        for i, x in enumerate(fila)) + " |")
    with open(TABLAS_DIR / f"{nombre}.md", "w", encoding="utf-8", newline="\n") as archivo:
        archivo.write("\n".join(lineas) + "\n")


def paso_tablas(linea):
    """Arma las ocho tablas con lo que dejaron los otros pasos. Si falta algo, lo dice y no
    arma esa tabla. Devuelve True si armó las ocho."""
    datos = Datos()
    todos = True
    for nombre, titulo, nota, armar in TABLAS:
        try:
            columnas, filas = armar(datos)
        except Falta as falta:
            linea(f"- {nombre}: NO se armó ({falta}).")
            todos = False
            continue
        escribir_tabla(nombre, titulo, nota, columnas, filas)
        linea(f"- {nombre}: {len(filas)} filas y {len(columnas)} columnas → "
              f"tablas_de_apoyo/{nombre}.csv y tablas_de_apoyo/{nombre}.md")
    return todos


# =======================================================================================
# Manifiesto, registro y programa principal
# =======================================================================================

def escribir_manifiesto():
    """MANIFIESTO.json: las huellas SHA-256 de motor.py y de replica.py, la versión de
    Python, el sistema operativo y, de cada archivo de resultados/ y de tablas_de_apoyo/, la
    ruta, el tamaño y la huella SHA-256. Sin fechas ni tiempos."""
    archivos = []
    for carpeta in (RESULTADOS, TABLAS_DIR):
        if carpeta.is_dir():
            for ruta in carpeta.rglob("*"):
                if ruta.is_file():
                    archivos.append({"ruta": relativa(ruta), "tamaño_bytes": ruta.stat().st_size,
                                     "sha256": sha256_archivo(ruta)})
    archivos.sort(key=lambda a: a["ruta"])
    datos = {"motor_sha256": sha256_archivo(AQUI / "motor.py"),
             "replica_sha256": sha256_archivo(AQUI / "replica.py"),
             "python": platform.python_version(),
             "sistema_operativo": platform.platform(),
             "archivos": archivos}
    with open(MANIFIESTO, "w", encoding="utf-8", newline="\n") as archivo:
        archivo.write(json.dumps(datos, ensure_ascii=False, indent=2) + "\n")
    return len(archivos)


FUNCIONES = {"casos": paso_casos, "robustez": paso_robustez, "estabilidad": paso_estabilidad,
             "emision": paso_emision, "barridos": paso_barridos, "reacciones": paso_reacciones,
             "recesion": paso_recesion, "circulacion": paso_circulacion,
             "igualdad": paso_igualdad, "parametros": paso_parametros, "tablas": paso_tablas}


def main(argumentos):
    pedidos = argumentos or list(PASOS)
    desconocidos = [p for p in pedidos if p not in PASOS]
    if desconocidos:
        print(f"Pasos desconocidos: {', '.join(desconocidos)}. Los pasos son: "
              f"{', '.join(PASOS)}.")
        return 2
    pasos = [p for p in PASOS if p in pedidos]

    inicio = time.time()
    L = []

    def linea(texto=""):
        L.append(texto)
        print(texto, flush=True)

    linea("Réplica de las simulaciones del artículo — registro de replica.py")
    linea(f"Comienzo: {datetime.now():%Y-%m-%d %H:%M:%S}")
    linea(f"Python {platform.python_version()}; sistema operativo {platform.platform()}")
    linea(f"motor.py, SHA-256 {sha256_archivo(AQUI / 'motor.py')}")
    linea(f"replica.py, SHA-256 {sha256_archivo(AQUI / 'replica.py')}")
    linea(f"Pasos: {', '.join(pasos)}")
    linea()

    bien = True
    tiempos = []
    for paso in pasos:
        linea(f"== Paso {paso} ==")
        t0 = time.time()
        try:
            if FUNCIONES[paso](linea) is False:
                bien = False
        except Exception as err:      # se anota y se sigue con los demás pasos
            bien = False
            linea(f"El paso {paso} no terminó. {type(err).__name__}: {sin_rutas(str(err))}")
        segundos = time.time() - t0
        tiempos.append((paso, segundos))
        linea(f"Tiempo del paso {paso}: {segundos:.1f} segundos.")
        linea()

    n_archivos = escribir_manifiesto()
    linea("== Fin ==")
    linea(f"{relativa(MANIFIESTO)}: {n_archivos} archivos de resultados/ y de tablas_de_apoyo/, "
          f"con su tamaño y su huella SHA-256.")
    linea("Tiempo por paso: " + ", ".join(f"{p} {s:.1f} s" for p, s in tiempos) + ".")
    linea(f"Fin: {datetime.now():%Y-%m-%d %H:%M:%S}; tiempo total {time.time() - inicio:.1f} "
          f"segundos.")
    REGISTRO_DIR.mkdir(parents=True, exist_ok=True)
    with open(REGISTRO, "w", encoding="utf-8", newline="\n") as archivo:
        archivo.write("\n".join(L) + "\n")
    return 0 if bien else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
