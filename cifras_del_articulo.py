# -*- coding: utf-8 -*-
"""
Saca de resultados/ cada cifra que el artículo da de las simulaciones, y el cuadro 1.

Para cada cifra imprime qué dice el artículo, el valor que sale del paquete y de qué archivo
sale, y si coinciden con los decimales con que el artículo la escribe. Donde el artículo lo
dice en palabras («la moneda sigue a la par») o con menos decimales, compara con el número que
eso significa y lo avisa.

Uso, desde esta carpeta, después de correr replica.py:
    python -B -X utf8 cifras_del_articulo.py

No corre nada del modelo y no escribe nada. Termina con la cuenta de las cifras que coinciden.
Las cifras de la sección 4 del artículo (los órdenes de magnitud para la provincia) y el
cuadro 2 no salen de las simulaciones: están en la carpeta pba/.

Los apartados son los del artículo: 3.1 a 3.6 son los resultados.
Sólo usa la biblioteca estándar.
"""

import csv
import pathlib
import sys

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent
RES = AQUI / "resultados"

_cache = {}


def filas(relativa):
    """Las filas de un CSV de resultados/, como diccionarios de texto."""
    if relativa not in _cache:
        with open(RES / relativa, newline="", encoding="utf-8") as f:
            _cache[relativa] = list(csv.DictReader(f))
    return _cache[relativa]


def tray(corrida):
    """La trayectoria de una corrida, por ejemplo «casos/D1»: una fila por período."""
    return filas(corrida + ".csv")


def ult(corrida, variable):
    """El valor de una variable en el último período de una corrida."""
    return float(tray(corrida)[-1][variable])


def en(corrida, periodo, variable):
    return float(tray(corrida)[periodo][variable])


def res(paso, caso, columna):
    """Una celda del resumen de un paso: la fila del caso y la columna."""
    for fila in filas(paso + "/resumen.csv"):
        if fila["caso"] == caso:
            return float(fila[columna])
    raise KeyError((paso, caso))


def barrido(letra, diseno):
    return [f for f in filas("barridos/barridos.csv") if f["barrido"] == letra and f["diseno"] == diseno]


def del_barrido(letra, diseno, valor, columna):
    for f in barrido(letra, diseno):
        if float(f["valor"]) == valor:
            return float(f[columna])
    raise KeyError((letra, diseno, valor))


def parametro(corrida, nombre, periodo=10 ** 9):
    """El valor de un parámetro en una corrida, según parametros_de_los_casos.csv: el que rige
    en el período dado (por defecto, al final)."""
    paso, caso = corrida.split("/")
    valor = None
    for f in filas("parametros_de_los_casos.csv"):
        if f["paso"] == paso and f["corrida"] == caso and int(f["desde_el_periodo"]) <= periodo:
            valor = f[nombre]
    return None if valor in (None, "None") else float(valor)


def crece_VM(corrida):
    t = tray(corrida)
    return float(t[-1]["VM"]) - float(t[-2]["VM"])


def horas_privadas(corrida):
    """Horas que compra el sector privado en el último período: pf·Df."""
    return ult(corrida, "pf") * ult(corrida, "Df")


def horas_provincia(corrida):
    """Horas que contrata la provincia usuaria en el último período: pf·DP."""
    return ult(corrida, "pf") * ult(corrida, "DP")


def escribe(x, decimales, signo=False):
    """El número como lo escribe el artículo: coma decimal y signo menos tipográfico."""
    texto = f"{abs(x):.{decimales}f}".replace(".", ",")
    if float(f"{abs(x):.{decimales}f}") == 0.0:
        return texto
    if x < 0:
        return "−" + texto
    return ("+" + texto) if signo else texto


CIFRAS = []


def cifra(apartado, dice, esperado, valor, decimales, sale_de, signo=False, palabras=False):
    """palabras: el artículo no escribe ese número; lo dice en palabras o con menos decimales."""
    CIFRAS.append((apartado, dice, esperado, valor, decimales, sale_de, signo, palabras))


TH = parametro("casos/base", "theta")
A = parametro("casos/base", "a")
RHO_F5 = [float(f["rho"]) for f in tray("barridos/trayectoria_phiM_0.03")][651:1051]

# --- 3.1 ----------------------------------------------------------------------------------
cifra("3.1", "con a = 200 y θ = 0,2 el umbral es 40", "40", TH * A, 0, "parámetros de casos/base: theta·a")
cifra("3.1", "con g = 50 hay pleno empleo", "200", ult("casos/base", "E"), 0, "casos/base.csv, E")
cifra("3.1", "el ingreso en pesos sólo paga 150 horas", "150", ult("casos/B1", "E"), 0, "casos/B1.csv, E")
cifra("3.1", "las otras 50", "50", ult("casos/B1", "U"), 0, "casos/B1.csv, U")
cifra("3.1", "el salario flexible cae 29,4%", "29,4", 100 * (1 - ult("casos/B2", "wf") / ult("casos/base", "wf")), 1,
      "casos/B2.csv y casos/base.csv, wf")
cifra("3.1", "de 0,1429", "0,1429", ult("casos/base", "wf"), 4, "casos/base.csv, wf")
cifra("3.1", "a 0,1008 pesos por hora", "0,1008", ult("casos/B2", "wf"), 4, "casos/B2.csv, wf")
cifra("3.1", "con τ = 5% la provincia contrata 7,5 horas", "7,5", horas_provincia("casos/C1"), 1, "casos/C1.csv, pf·DP")
cifra("3.1", "y el sector privado deja de comprar 7,5", "7,5", horas_privadas("casos/B1") - horas_privadas("casos/C1"), 1,
      "casos/B1.csv y casos/C1.csv, pf·Df")
cifra("3.1", "con τ = 10%, 15", "15", horas_provincia("casos/C3"), 0, "casos/C3.csv, pf·DP")
cifra("3.1", "y 15", "15", horas_privadas("casos/B1") - horas_privadas("casos/C3"), 0, "casos/B1.csv y casos/C3.csv, pf·Df")
cifra("3.1", "las horas pagadas en pesos siguen siendo 150", "150", ult("casos/C1", "E"), 0, "casos/C1.csv, E")
cifra("3.1", "con τ = 5% son 157,9 horas", "157,9", ult("casos/C2", "E"), 1, "casos/C2.csv, E")
cifra("3.1", "las 7,9 del programa", "7,9", horas_provincia("casos/C2"), 1, "casos/C2.csv, pf·DP")
cifra("3.1", "absorber las 50 horas pediría una alícuota de 25%", "25", 100 * (1 - ult("casos/B1", "E") / A), 0,
      "casos/B1.csv: 1 − E/a")
cifra("3.1", "con esa alícuota de 25% se venden las 200 horas", "200", res("recesion", "U12", "E_50"), 0,
      "recesion/resumen.csv, U12, E_50")

# --- 3.2 ----------------------------------------------------------------------------------
cifra("3.2", "son 50 horas del pool", "50", ult("casos/D1", "HU"), 0, "casos/D1.csv, HU")
cifra("3.2", "y 10 de los contribuyentes", "10", ult("casos/D1", "HD"), 0, "casos/D1.csv, HD")
cifra("3.2", "las horas pagadas en pesos siguen siendo 150", "150", ult("casos/D1", "E"), 0, "casos/D1.csv, E")
cifra("3.2", "el reposo es la paridad, ρ = 1", "1,000", ult("casos/D1", "rho"), 3, "casos/D1.csv, rho", palabras=True)
cifra("3.2", "al mismo reposo se llega si la moneda arranca a la mitad de la paridad", "1,000", ult("casos/D2", "rho"), 3,
      "casos/D2.csv, rho", palabras=True)
cifra("3.2", "arranca a la mitad", "0,5", en("casos/D2", 51, "rho"), 1, "casos/D2.csv, rho del período 51", palabras=True)
cifra("3.2", "y con una obligación proporcional del mismo monto", "1,000", ult("casos/D9", "rho"), 3, "casos/D9.csv, rho", palabras=True)
cifra("3.2", "del mismo monto: también 10 horas de los contribuyentes", "10", ult("casos/D9", "HD"), 0, "casos/D9.csv, HD")
cifra("3.2", "del mismo monto: θ_P = 0,32 sobre el ingreso en pesos", "0,32", (1 - TH) * parametro("casos/D9", "thetaP"), 2,
      "parametros_de_los_casos.csv, D9: (1 − theta)·thetaP; la equivalencia está en MODELO.md, sección 13")
_ft = [f for f in barrido("A", "FT") if f["termina"] == "reposo"]
cifra("3.2", "con T̄ entre 52,5", "52,5", min(2.5 * float(f["valor"]) for f in _ft), 1, "barridos.csv, barrido A, diseño FT: 2,5·j")
cifra("3.2", "y 80 la paridad se mantiene", "80", max(2.5 * float(f["valor"]) for f in _ft), 0, "barridos.csv, barrido A, diseño FT: 2,5·j")
cifra("3.2", "la paridad se mantiene: el menor ρ de esas corridas", "1,000", min(float(f["rho"]) for f in _ft), 3,
      "barridos.csv, barrido A, diseño FT, rho", palabras=True)
cifra("3.2", "las horas de los contribuyentes crecen de 2,5", "2,5", min(float(f["HD"]) for f in _ft), 1, "barridos.csv, barrido A, diseño FT, HD")
cifra("3.2", "a 30", "30", max(float(f["HD"]) for f in _ft), 0, "barridos.csv, barrido A, diseño FT, HD")
cifra("3.2", "con g = 38 quedan 10 horas en el programa", "10", del_barrido("C", "FT", 38.0, "HU"), 0, "barridos.csv, barrido C, diseño FT, gl = 38, HU")
cifra("3.2", "sin que cambie el valor de la moneda", "1,000", del_barrido("C", "FT", 38.0, "rho"), 3, "barridos.csv, barrido C, diseño FT, gl = 38, rho", palabras=True)

# --- 3.3 ----------------------------------------------------------------------------------
cifra("3.3", "la moneda en circulación crece 10 por período con T̄ = 40", "10", crece_VM("casos/D3"), 0, "casos/D3.csv, VM: último período menos el anterior")
cifra("3.3", "con una obligación de 80% del pool, vale 80% (participación con descuento)", "80", 100 * ult("casos/D4", "rho"), 0, "casos/D4.csv, rho")
cifra("3.3", "vale 80% (obligación proporcional)", "80", 100 * ult("casos/D5", "rho"), 0, "casos/D5.csv, rho")
for _d, _nombre in (("FD", "con descuento"), ("PR", "proporcional")):
    _bajo = [f for f in barrido("A", _d) if float(f["valor"]) < 20]
    cifra("3.3", f"con la obligación entre 20% del pool ({_nombre})", "20", 100 * min(float(f["z"]) for f in _bajo), 0, f"barridos.csv, barrido A, diseño {_d}, z")
    cifra("3.3", f"y 95% del pool ({_nombre})", "95", 100 * max(float(f["z"]) for f in _bajo), 0, f"barridos.csv, barrido A, diseño {_d}, z")
    cifra("3.3", f"ρ va de 0,2 ({_nombre})", "0,20", min(float(f["rho"]) for f in _bajo), 2, f"barridos.csv, barrido A, diseño {_d}, rho", palabras=True)
    cifra("3.3", f"a 0,95 ({_nombre})", "0,95", max(float(f["rho"]) for f in _bajo), 2, f"barridos.csv, barrido A, diseño {_d}, rho")
cifra("3.3", "entran 40 de las 50 horas", "40", ult("casos/D4", "HU"), 0, "casos/D4.csv, HU")
cifra("3.3", "y las otras 10 quedan sin empleo", "10", ult("casos/D4", "U") - ult("casos/D4", "HU"), 0, "casos/D4.csv, U − HU")
cifra("3.3", "con obligación proporcional entran las 50", "50", ult("casos/D5", "HU"), 0, "casos/D5.csv, HU")
cifra("3.3", "cada hora que paga la Nación sostiene otras cuatro", "4", 1 / TH - 1, 0, "parámetros de casos/base: 1/theta − 1", palabras=True)
cifra("3.3", "con c = 0,25 alcanza una obligación de 45", "45", res("circulacion", "C8", "Tbar"), 0, "circulacion/resumen.csv, C8, Tbar")
cifra("3.3", "alcanza: termina a la par", "1,000", res("circulacion", "C8", "rho"), 3, "circulacion/resumen.csv, C8, rho", palabras=True)
cifra("3.3", "si deja de circular 12 períodos la moneda baja a 70% de la paridad", "70", 100 * res("circulacion", "C8", "rho_min"), 0,
      "circulacion/resumen.csv, C8, rho_min")

# --- 3.4 ----------------------------------------------------------------------------------
cifra("3.4", "las horas pagadas en pesos caen de 150 a 130", "130", ult("casos/G3", "E"), 0, "casos/G3.csv, E")
cifra("3.4", "el pool sube de 50 a 70", "70", ult("casos/G3", "U"), 0, "casos/G3.csv, U")
cifra("3.4", "con descuento, el salario del programa pasa a valer 85,7%", "85,7", 100 * ult("casos/G3", "rho"), 1, "casos/G3.csv, rho")
cifra("3.4", "y el programa contrata 60 de las 70 horas", "60", ult("casos/G3", "HU"), 0, "casos/G3.csv, HU")
cifra("3.4", "con obligación proporcional vale 74,3%", "74,3", 100 * ult("casos/G2", "rho"), 1, "casos/G2.csv, rho")
cifra("3.4", "y entran las 70", "70", ult("casos/G2", "HU"), 0, "casos/G2.csv, HU")
cifra("3.4", "la paridad se conserva mientras g supere 28", "28", TH * (A - parametro("casos/D1", "Tbar") * parametro("casos/D1", "pgM")), 0,
      "parámetros de casos/D1: theta·(a − Tbar·pgM)")
cifra("3.4", "o 28,6 si la obligación es proporcional", "28,6", TH * A / (1 + parametro("casos/D9", "thetaP")), 1,
      "parámetros de casos/D9: theta·a/(1 + thetaP)")
cifra("3.4", "debajo de 28 no hay reposo: con g = 27, obligación fija y todos, ρ cae al piso", "0,000", del_barrido("C", "FT", 27.0, "rho"), 3,
      "barridos.csv, barrido C, diseño FT, gl = 27, rho", palabras=True)
cifra("3.4", "encima de 28 hay paridad: con g = 29", "1,000", del_barrido("C", "FT", 29.0, "rho"), 3, "barridos.csv, barrido C, diseño FT, gl = 29, rho", palabras=True)
cifra("3.4", "con g = 34 el pool baja a 30", "30", ult("casos/G6", "U"), 0, "casos/G6.csv, U")
cifra("3.4", "y la moneda sigue a la par", "1,000", ult("casos/G6", "rho"), 3, "casos/G6.csv, rho", palabras=True)
cifra("3.4", "el pool llega a 66,7 horas", "66,7", res("recesion", "M12", "pool_max"), 1, "recesion/resumen.csv, M12, pool_max")
cifra("3.4", "el programa las contrata todas: horas sin empleo", "0", res("recesion", "M12", "sin_empleo_max"), 0, "recesion/resumen.csv, M12, sin_empleo_max", palabras=True)
cifra("3.4", "la moneda baja a 79% de la paridad", "79", 100 * res("recesion", "M12", "rho_min"), 0, "recesion/resumen.csv, M12, rho_min")
cifra("3.4", "y tarda 352 períodos en volver a 99%", "352", res("recesion", "M12", "ultimo_rho_menor_0.99_contado"), 0,
      "recesion/resumen.csv, M12, ultimo_rho_menor_0.99_contado")
cifra("3.4", "entre 49% con las velocidades probadas", "49", 100 * res("recesion", "R12", "rho_min"), 0, "recesion/resumen.csv, R12, rho_min")
cifra("3.4", "y 93%", "93", 100 * res("recesion", "L12", "rho_min"), 0, "recesion/resumen.csv, L12, rho_min")
cifra("3.4", "25% con 20 períodos", "25", 100 * res("recesion", "M20", "rho_min"), 0, "recesion/resumen.csv, M20, rho_min")
cifra("3.4", "con una obligación de 70 no pierde la paridad", "1,000", res("recesion", "V70-12", "rho_min"), 3, "recesion/resumen.csv, V70-12, rho_min", palabras=True)
cifra("3.4", "con una obligación de 55 baja a 14%", "14", 100 * res("recesion", "V55-12", "rho_min"), 0, "recesion/resumen.csv, V55-12, rho_min")
cifra("3.4", "el programa en pesos deja hasta 20,3 horas sin empleo", "20,3", res("recesion", "U12", "sin_empleo_max"), 1,
      "recesion/resumen.csv, U12, sin_empleo_max")
cifra("3.4", "salvo que tenga una reserva de 0,8 períodos de recaudación", "0,8", res("recesion", "F12", "fondo_en_periodos_de_recaudacion"), 1,
      "recesion/resumen.csv, F12, fondo_en_periodos_de_recaudacion")
cifra("3.4", "con descuento la moneda baja menos, a 90%", "90", 100 * res("recesion", "D12", "rho_min"), 0, "recesion/resumen.csv, D12, rho_min")
cifra("3.4", "pero quedan sin empleo hasta 5,7 horas", "5,7", res("recesion", "D12", "sin_empleo_max"), 1, "recesion/resumen.csv, D12, sin_empleo_max")
cifra("3.4", "si la Nación paga 20% más por hora, el tipo de cambio sube 20%", "20", 100 * (ult("casos/G5", "e") / en("casos/G5", 50, "e") - 1), 0,
      "casos/G5.csv, e: último período contra el período 50")
cifra("3.4", "de 0,1143", "0,1143", (1 - TH) * en("casos/G5", 50, "e"), 4, "casos/G5.csv, (1 − theta)·e del período 50")
cifra("3.4", "a 0,1371 pesos por unidad", "0,1371", (1 - TH) * ult("casos/G5", "e"), 4, "casos/G5.csv, (1 − theta)·e del último período")
cifra("3.4", "el salario del programa conserva su valor en horas", "1,000", ult("casos/G5", "rho"), 3, "casos/G5.csv, rho", palabras=True)
cifra("3.4", "con la suba de golpe el pool llega a 67,5", "67,5", max(float(f["U"]) for f in tray("casos/G5")), 1, "casos/G5.csv, U: el mayor de la corrida")
cifra("3.4", "y la moneda baja a 98% de la paridad antes de volver", "98", 100 * min(float(f["rho"]) for f in tray("casos/G5")[50:]), 0,
      "casos/G5.csv, rho: el menor desde el período 50")
cifra("3.4", "con salario flexible los contribuyentes trabajan las 60 horas de la obligación", "60", ult("casos/G4", "HD"), 0, "casos/G4.csv, HD")
cifra("3.4", "y ρ = 1", "1,000", ult("casos/G4", "rho"), 3, "casos/G4.csv, rho", palabras=True)
cifra("3.4", "el tipo de cambio cae 15,3% con g = 26", "15,3", -100 * (ult("casos/G4", "e") / en("casos/G4", 50, "e") - 1), 1,
      "casos/G4.csv, e: último período contra el período 50")
cifra("3.4", "y se mueve entre −30,0%", "−30,0", del_barrido("C", "FL", 22.0, "cambio_e_pct"), 1, "barridos.csv, barrido C, diseño FL, gl = 22, cambio_e_pct")
cifra("3.4", "y +32,9% cuando g va de 22 a 38", "+32,9", del_barrido("C", "FL", 38.0, "cambio_e_pct"), 1,
      "barridos.csv, barrido C, diseño FL, gl = 38, cambio_e_pct", signo=True)
cifra("3.4", "si recurren al programa, el ajuste deja el salario donde estaba", "0,0", res("reacciones", "B1", "cambio_pf_pct"), 1,
      "reacciones/resumen.csv, B1, cambio_pf_pct", palabras=True)
cifra("3.4", "y el tipo de cambio donde estaba", "0,0", res("reacciones", "B1", "cambio_e_pct"), 1, "reacciones/resumen.csv, B1, cambio_e_pct", palabras=True)
cifra("3.4", "con un pool de 26,7 horas", "26,7", res("reacciones", "B1", "U_ultimo"), 1, "reacciones/resumen.csv, B1, U_ultimo")
cifra("3.4", "con un margen de 20% la obligación pasa de 60 a 84", "84", res("reacciones", "R1a", "DM_ultimo"), 0, "reacciones/resumen.csv, R1a, DM_ultimo")
cifra("3.4", "la moneda no se mueve de la par", "1,000", res("reacciones", "R1a", "rho_min_desde_51"), 3, "reacciones/resumen.csv, R1a, rho_min_desde_51", palabras=True)
cifra("3.4", "el programa contrata las 70 horas", "70", res("reacciones", "R1a", "HU_ultimo"), 0, "reacciones/resumen.csv, R1a, HU_ultimo")
cifra("3.4", "y los contribuyentes trabajan 14", "14", res("reacciones", "R1a", "HD_ultimo"), 0, "reacciones/resumen.csv, R1a, HD_ultimo")
cifra("3.4", "pagan 65% del salario neto en pesos", "65", 100 * res("reacciones", "R1a", "DM_ultimo") / res("reacciones", "R1a", "E_ultimo"), 0,
      "reacciones/resumen.csv, R1a, DM_ultimo/E_ultimo: a la par, una unidad vale una hora de salario neto")
cifra("3.4", "en lugar de 40%", "40", 100 * ult("casos/D1", "DM") / ult("casos/D1", "E"), 0, "casos/D1.csv, DM/E")
cifra("3.4", "si demora 10 períodos, la moneda baja a 96% de la par", "96", 100 * res("reacciones", "R1b", "rho_min_desde_51"), 0,
      "reacciones/resumen.csv, R1b, rho_min_desde_51")
cifra("3.4", "si demora 50, a 0,02%", "0,02", 100 * res("reacciones", "R1d", "rho_min_desde_51"), 2, "reacciones/resumen.csv, R1d, rho_min_desde_51")
cifra("3.4", "con obligación proporcional y 50 períodos de demora no baja de 69%", "69", 100 * res("reacciones", "R3b", "rho_min_desde_51"), 0,
      "reacciones/resumen.csv, R3b, rho_min_desde_51")
cifra("3.4", "si la provincia no responde y el salario es flexible, la moneda baja hasta 4% de la paridad", "4",
      100 * res("reacciones", "B2", "rho_min_desde_51"), 0, "reacciones/resumen.csv, B2, rho_min_desde_51")
cifra("3.4", "con un cupo de 50 horas la paridad se conserva en todos los períodos", "1,000", res("reacciones", "R2a", "rho_min_desde_51"), 3,
      "reacciones/resumen.csv, R2a, rho_min_desde_51", palabras=True)
cifra("3.4", "pero quedan 20 sin empleo", "20", res("reacciones", "R2a", "U_menos_HU_ultimo"), 0, "reacciones/resumen.csv, R2a, U_menos_HU_ultimo")

# --- 3.5 ----------------------------------------------------------------------------------
cifra("3.5", "puede entregar por fuera del programa menos de 10 unidades por período", "10",
      parametro("casos/D1", "Tbar") - ult("casos/D1", "U") / parametro("casos/D1", "pgM"), 0, "casos/D1.csv y sus parámetros: Tbar − U/pgM")
cifra("3.5", "con G^X = 5 trabajan 5 horas", "5", ult("emision/X1", "HD"), 0, "emision/X1.csv, HD")
cifra("3.5", "en lugar de 10", "10", ult("casos/D1", "HD"), 0, "casos/D1.csv, HD")
cifra("3.5", "con 9, una", "1", del_barrido("B", "FT", 9.0, "HD"), 0, "barridos.csv, barrido B, diseño FT, GX = 9, HD")
cifra("3.5", "con G^X = 15 la circulación crece 5 por período", "5", crece_VM("emision/X2"), 0, "emision/X2.csv, VM: último período menos el anterior")
cifra("3.5", "con descuento el salario del programa vale 90%", "90", 100 * ult("emision/X3", "rho"), 0, "emision/X3.csv, rho")
cifra("3.5", "y el programa contrata 45 de las 50 horas", "45", ult("emision/X3", "HU"), 0, "emision/X3.csv, HU")
cifra("3.5", "se vacía si lo entregado por fuera supera la obligación entera", "0,0", ult("emision/X6", "HU"), 1, "emision/X6.csv, HU", palabras=True)
cifra("3.5", "con obligación proporcional vale 92,3%", "92,3", 100 * ult("emision/X5", "rho"), 1, "emision/X5.csv, rho")
cifra("3.5", "y entran todas", "50", ult("emision/X5", "HU"), 0, "emision/X5.csv, HU")
for _x in ("X1", "X2", "X3", "X4", "X5", "X6"):
    cifra("3.5", f"las horas pagadas en pesos son 150 en todos los casos ({_x})", "150", ult("emision/" + _x, "E"), 0, f"emision/{_x}.csv, E")

# --- 3.6 ----------------------------------------------------------------------------------
cifra("3.6", "las horas pagadas en pesos más las del programa, por lo que vale su salario, suman 150", "150",
      ult("casos/D6", "E") + ult("casos/D6", "rho") * ult("casos/D6", "HU"), 0, "casos/D6.csv, E + rho·HU")
cifra("3.6", "con T̄ = 60 son 140 horas en pesos", "140", ult("casos/D6", "E"), 0, "casos/D6.csv, E")
cifra("3.6", "y 60 en el programa", "60", ult("casos/D6", "HU"), 0, "casos/D6.csv, HU")
cifra("3.6", "a un salario que vale 16,7% del salario en pesos", "16,7", 100 * ult("casos/D6", "rho"), 1, "casos/D6.csv, rho")
cifra("3.6", "las 60 horas valen juntas lo que las 10 que la economía en pesos perdió", "10", ult("casos/D6", "rho") * ult("casos/D6", "HU"), 0,
      "casos/D6.csv, rho·HU")
cifra("3.6", "con T̄ = 100 son 100 horas", "100", ult("casos/D7", "E"), 0, "casos/D7.csv, E")
cifra("3.6", "y 50%", "50", 100 * ult("casos/D7", "rho"), 0, "casos/D7.csv, rho")
cifra("3.6", "con obligación proporcional, 107,1 horas", "107,1", ult("casos/D8", "E"), 1, "casos/D8.csv, E")
cifra("3.6", "y 46,2% con θ_P = 0,4", "46,2", 100 * ult("casos/D8", "rho"), 1, "casos/D8.csv, rho")
cifra("3.6", "con ajuste rápido oscila sin amortiguarse entre 0,4%", "0,4", 100 * min(RHO_F5), 1,
      "barridos/trayectoria_phiM_0.03.csv, rho: mínimo de los períodos 651 a 1050")
cifra("3.6", "y 32% de la paridad", "32", 100 * max(RHO_F5), 0, "barridos/trayectoria_phiM_0.03.csv, rho: máximo de los períodos 651 a 1050")

# --- Notas de las figuras -----------------------------------------------------------------
for _caso, _dice in (("C4", "80"), ("C6", "86"), ("C8", "90")):
    cifra("figura 2", f"con 25% de la moneda circulando hay paridad con una obligación de {_dice}% del pool", _dice,
          100 * res("circulacion", _caso, "Tbar") / res("circulacion", _caso, "U"), 0, f"circulacion/resumen.csv, {_caso}, Tbar/U")
    cifra("figura 2", f"hay paridad ({_caso})", "1,000", res("circulacion", _caso, "rho"), 3, f"circulacion/resumen.csv, {_caso}, rho", palabras=True)
cifra("figura 2", "el de 86% es de una corrida con un pool de 70", "70", res("circulacion", "C6", "U"), 0, "circulacion/resumen.csv, C6, U")

# --- Cuadro 1 -----------------------------------------------------------------------------
RAYA = "—"
CUADRO_1 = (
    ("Programa", "¿La Nación grava el ingreso del programa?", "Horas pagadas en pesos", "De ellas, las compra la provincia",
     "Horas del programa en moneda propia", "Salario del programa / salario en pesos"),
    ("Sin programa", RAYA, "150,0", RAYA, RAYA, RAYA),
    ("En pesos, τ = 5%", "Sí", "150,0", "7,5", RAYA, "1"),
    ("En pesos, τ = 5%", "No", "157,9", "7,9", RAYA, "1,25"),
    ("En pesos, τ = 25%", "No", "200,0", "50,0", RAYA, "1,25"),
    ("En moneda propia, T̄ = 60", "No", "150,0", RAYA, "50,0", "1"),
    ("En moneda propia, T̄ = 60", "Sí", "140,0", RAYA, "60,0", "0,17"),
)


def sin_ceros(x, decimales):
    """1 y 1,25 como los escribe el cuadro: sin ceros de más."""
    texto = escribe(x, decimales)
    return texto.rstrip("0").rstrip(",") if "," in texto else texto


def cuadro_1():
    """El cuadro 1, rehecho con los archivos de resultados/."""
    def usuaria(corrida):
        x = parametro(corrida, "x")
        return ("En pesos, τ = %s%%" % escribe(100 * parametro(corrida, "tau"), 0), "Sí" if x == 0 else "No", escribe(ult(corrida, "E"), 1),
                escribe(horas_provincia(corrida), 1), RAYA, sin_ceros(1.0 if x == 0 else 1 / (1 - TH), 2))

    def emisora(corrida):
        return ("En moneda propia, T̄ = %s" % escribe(parametro(corrida, "Tbar"), 0), "No" if parametro(corrida, "n") == 0 else "Sí",
                escribe(ult(corrida, "E"), 1), RAYA, escribe(ult(corrida, "HU"), 1), sin_ceros(ult(corrida, "rho"), 2))

    # El programa en pesos con τ = 25% es el estado del que parten U4 a U20: su período 50.
    tau_pu = parametro("recesion/PU", "tau")
    pu = ("En pesos, τ = %s%%" % escribe(100 * tau_pu, 0), "Sí" if parametro("recesion/PU", "x") == 0 else "No",
          escribe(res("recesion", "U12", "E_50"), 1), escribe(res("recesion", "U12", "p_DP_50"), 1), RAYA, sin_ceros(1 / (1 - TH), 2))
    return (CUADRO_1[0], ("Sin programa", RAYA, escribe(ult("casos/B1", "E"), 1), RAYA, RAYA, RAYA),
            usuaria("casos/C1"), usuaria("casos/C2"), pu, emisora("casos/D1"), emisora("casos/D6"))


def main():
    print("CIFRAS DEL ARTÍCULO QUE SALEN DE LAS SIMULACIONES")
    print()
    bien = 0
    apartado_anterior = None
    for apartado, dice, esperado, valor, decimales, sale_de, signo, palabras in CIFRAS:
        if apartado != apartado_anterior:
            print(f"Apartado {apartado}" if apartado[0].isdigit() else f"Nota de la {apartado}")
            apartado_anterior = apartado
        escrito = escribe(valor, decimales, signo)
        coincide = escrito == esperado
        bien += coincide
        segun = f"el artículo lo dice en palabras o con menos decimales; en números, {esperado}" if palabras else f"el artículo dice {esperado}"
        print(f"  [{'sí' if coincide else 'NO'}] «{dice}»: {segun}; el paquete da {valor!r} ({escrito}). {sale_de}")
    print()
    print("Cuadro 1, rehecho con los archivos de resultados/")
    rehecho = cuadro_1()
    for fila in rehecho:
        print("  | " + " | ".join(fila) + " |")
    celdas = sum(len(f) for f in CUADRO_1[1:])
    iguales = sum(a == b for fa, fb in zip(CUADRO_1[1:], rehecho[1:]) for a, b in zip(fa, fb))
    print(f"  Fuentes: casos/B1, casos/C1, casos/C2, el período 50 de recesion/U12 (resumen), casos/D1 y casos/D6.")
    print(f"  Celdas iguales a las del artículo: {iguales} de {celdas}.")
    print()
    total = len(CIFRAS)
    en_palabras = sum(c[7] for c in CIFRAS)
    print(f"De las {total} cifras, el artículo escribe {total - en_palabras} con ese número y dice {en_palabras} en palabras o con menos decimales.")
    print(f"RESULTADO: {bien} de {total} cifras coinciden, y {iguales} de {celdas} celdas del cuadro 1.")
    return 0 if bien == total and iguales == celdas else 1


if __name__ == "__main__":
    sys.exit(main())
