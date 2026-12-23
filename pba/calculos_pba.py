# -*- coding: utf-8 -*-
"""
Rehace las cifras de la sección 4 del artículo (los órdenes de magnitud para la provincia de
Buenos Aires) y el cuadro 2.

No usa el modelo. Lee dos archivos de esta carpeta:
- serie_trimestral.csv: por trimestre, los hogares y los desocupados de los aglomerados de la
  provincia, calculados con los microdatos de la EPH (INDEC);
- datos_2024.csv: los demás datos, cada uno con su fuente.
Qué es cada dato y cómo se armó la serie está en LEEME_pba.md.

Para cada cifra imprime qué dice el artículo y el valor que sale de los datos, y si coinciden
con los decimales con que el artículo la escribe.

Uso, desde esta carpeta:
    python -B -X utf8 calculos_pba.py

No escribe nada. Sólo usa la biblioteca estándar.
"""

import csv
import pathlib
import sys

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent

with open(AQUI / "datos_2024.csv", newline="", encoding="utf-8") as _f:
    DATO = {fila["clave"]: float(fila["valor"]) for fila in csv.DictReader(_f)}
with open(AQUI / "serie_trimestral.csv", newline="", encoding="utf-8") as _f:
    SERIE = list(csv.DictReader(_f))

HOGARES = DATO["hogares_del_diseno"]
JORNADA = DATO["jornada"]
NIVELES = ("secundario_incompleto", "secundario_completo", "universitario_incompleto", "universitario_completo")

# --- Las cuentas ---------------------------------------------------------------------------
# Puestos de una jornada que sostiene, a la paridad, una hora por semana y por hogar.
PUESTOS_POR_HORA = HOGARES / JORNADA
# Horas por semana y por hogar con las que la obligación iguala al pool, con los hogares de
# cada trimestre: jornada × desocupados / hogares.
H25 = [JORNADA * float(f["des25"]) / float(f["hogares"]) for f in SERIE]
H18 = [JORNADA * float(f["des18"]) / float(f["hogares"]) for f in SERIE]
SIN_RESERVAS = [f["reserva_indec"] != "True" for f in SERIE]
T2024 = next(f for f in SERIE if f["periodo"] == "2024T2")
T2026 = next(f for f in SERIE if f["periodo"] == "2026T2")
DES25, DES18 = float(T2024["des25"]), float(T2024["des18"])
# Población potencialmente empleable de 25 años y más: a la población de cada nivel educativo
# se le aplica la tasa de actividad de referencia y se restan los ocupados, sin bajar de cero.
POTENCIAL = sum(max(0.0, DATO["tasa_de_actividad_de_referencia"] * DATO["poblacion_" + n] - DATO["ocupados_" + n]) for n in NIVELES)
# Valor de un puesto por año, en millones de pesos: una jornada completa a un salario mínimo.
PUESTO_POR_ANIO = DATO["salario_minimo_mensual"] * DATO["meses"] / 1e6
RECAUDACION = DATO["recaudacion_propia_2024"]
PBG = DATO["producto_bruto_geografico_2024"]


def escribe(x, decimales):
    """El número como lo escribe el artículo: coma decimal y punto en los miles."""
    texto = f"{x:,.{decimales}f}"
    return texto.replace(",", "@").replace(".", ",").replace("@", ".")


def sin_ceros(x, decimales):
    texto = escribe(x, decimales)
    return texto.rstrip("0").rstrip(",") if "," in texto else texto


def supera(horas, serie, cuales=None):
    """En cuántos trimestres una obligación de tantas horas por hogar supera al pool."""
    return sum(horas > h for i, h in enumerate(serie) if cuales is None or cuales[i])


CIFRAS = []


def cifra(dice, esperado, valor, decimales, cuenta, recorta=False, palabras=False):
    """palabras: el artículo no escribe ese número; lo dice en palabras."""
    CIFRAS.append((dice, esperado, valor, decimales, cuenta, recorta, palabras))


cifra("con los 4,9 millones de hogares", "4,9", HOGARES / 1e6, 1, "datos_2024.csv: hogares_del_diseno")
cifra("cada hora por hogar sostiene a la paridad 122.500 puestos de 40 horas", "122.500", PUESTOS_POR_HORA, 0, "hogares / jornada")
cifra("los desocupados de 25 años y más, 441,7 mil personas", "441,7", DES25 / 1e3, 1, "serie_trimestral.csv, 2024T2, des25")
cifra("los de 18 y más, 644,7 mil", "644,7", DES18 / 1e3, 1, "serie_trimestral.csv, 2024T2, des18")
cifra("la población potencialmente empleable de 25 años y más, 1.556,1 mil", "1.556,1", POTENCIAL / 1e3, 1,
      "datos_2024.csv: suma, por nivel educativo, de tasa de referencia × población − ocupados")
cifra("cuatro horas alcanzan para los desocupados de 25 años y más, con un margen de 11%", "11", 100 * (4 * PUESTOS_POR_HORA / DES25 - 1), 0,
      "4 × puestos por hora / des25 − 1")
cifra("la población potencialmente empleable pide 12,7", "12,7", POTENCIAL / PUESTOS_POR_HORA, 1, "potencialmente empleables / puestos por hora")
cifra("la obligación que iguala al pool fue de 2,3", "2,3", min(H25), 1, "serie_trimestral.csv: mínimo de jornada × des25 / hogares")
cifra("a 7,3 horas entre 2003 y 2026 para los desocupados de 25 años y más", "7,3", max(H25), 1, "serie_trimestral.csv: máximo de jornada × des25 / hogares")
cifra("y de 4", "4", min(H18), 1, "serie_trimestral.csv: mínimo de jornada × des18 / hogares", recorta=True)
cifra("a 11,5 para los de 18 y más", "11,5", max(H18), 1, "serie_trimestral.csv: máximo de jornada × des18 / hogares")
cifra("en el segundo trimestre de 2026, de 3,8", "3,8", JORNADA * float(T2026["des25"]) / float(T2026["hogares"]), 1, "serie_trimestral.csv, 2026T2")
cifra("y 5,2", "5,2", JORNADA * float(T2026["des18"]) / float(T2026["hogares"]), 1, "serie_trimestral.csv, 2026T2")
cifra("cuatro horas habrían superado al primer pool en 61", "61", supera(4, H25), 0, "serie_trimestral.csv: trimestres con 4 mayor que jornada × des25 / hogares")
cifra("de los 88 trimestres con microdatos", "88", len(SERIE), 0, "serie_trimestral.csv: filas")
cifra("los otros 27", "27", len(SERIE) - supera(4, H25), 0, "88 − 61")
cifra("ocho lo habrían superado siempre", "88", supera(8, H25), 0, "serie_trimestral.csv: trimestres con 8 mayor que jornada × des25 / hogares",
      palabras=True)
cifra("fuera de los años con reservas, cuatro horas alcanzan en 29", "29", supera(4, H25, SIN_RESERVAS), 0,
      "serie_trimestral.csv: lo mismo, en los trimestres con reserva_indec = False")
cifra("de 56 trimestres", "56", sum(SIN_RESERVAS), 0, "serie_trimestral.csv: trimestres con reserva_indec = False")
cifra("con ocho por hogar, los contribuyentes habrían trabajado 2,7", "2,7", 8 - JORNADA * DES18 / HOGARES, 1, "8 − jornada × des18 / hogares del diseño")
cifra("cada hora por hogar equivale a 4% de lo que la provincia recaudó en 2024", "4", 100 * PUESTOS_POR_HORA * PUESTO_POR_ANIO / RECAUDACION, 0,
      "puestos por hora × salario mínimo × 12 / recaudación")
cifra("las cuatro del diseño, a 16%", "16", 100 * 4 * PUESTOS_POR_HORA * PUESTO_POR_ANIO / RECAUDACION, 0, "4 × lo anterior")
cifra("pagar en pesos a los desocupados de 25 años y más costaba 14% de esa recaudación", "14", 100 * DES25 * PUESTO_POR_ANIO / RECAUDACION, 0,
      "des25 × salario mínimo × 12 / recaudación")
cifra("a los de 18 y más, 21%", "21", 100 * DES18 * PUESTO_POR_ANIO / RECAUDACION, 0, "des18 × salario mínimo × 12 / recaudación")
cifra("a la población potencialmente empleable, 50%", "50", 100 * POTENCIAL * PUESTO_POR_ANIO / RECAUDACION, 0, "potencialmente empleables × salario mínimo × 12 / recaudación")
cifra("0,6% del producto bruto geográfico", "0,6", 100 * DES25 * PUESTO_POR_ANIO / PBG, 1, "des25 × salario mínimo × 12 / producto bruto geográfico")
cifra("0,9%", "0,9", 100 * DES18 * PUESTO_POR_ANIO / PBG, 1, "des18 × salario mínimo × 12 / producto bruto geográfico")
cifra("y 2,2%", "2,2", 100 * POTENCIAL * PUESTO_POR_ANIO / PBG, 1, "potencialmente empleables × salario mínimo × 12 / producto bruto geográfico")
cifra("nota del cuadro 2: la segunda cuenta, de 23,6 millones de horas", "23,6", DATO["horas_de_la_segunda_cuenta"] / 1e6, 1, "datos_2024.csv: horas_de_la_segunda_cuenta")
cifra("y 590.000 puestos", "590.000", DATO["horas_de_la_segunda_cuenta"] / JORNADA, 0, "horas de la segunda cuenta / jornada")
cifra("equivale a 4,8 horas por hogar", "4,8", DATO["horas_de_la_segunda_cuenta"] / HOGARES, 1, "horas de la segunda cuenta / hogares del diseño")

# Otras cosas que el artículo dice en palabras: se informa el valor, sin comparar.
EN_PALABRAS = (
    ("un margen que es del orden del error muestral de la estimación: error de los desocupados de 25 años y más, en %",
     100 * float(T2024["ee_des25"]) / DES25),
    ("seis horas alcanzan también para los de 18 a 24: obligación / desocupados de 18 y más", 6 * PUESTOS_POR_HORA / DES18),
    ("con cuatro horas y toda la población potencialmente empleable, cerca de un tercio del salario en pesos", 4 * PUESTOS_POR_HORA / POTENCIAL),
    ("las cuatro horas del diseño, casi cuatro veces el impuesto inmobiliario edificado", 4 * PUESTOS_POR_HORA * PUESTO_POR_ANIO / DATO["inmobiliario_edificado_2024"]),
)

# --- Cuadro 2 ------------------------------------------------------------------------------
CUADRO_2 = (
    ("2", "245", "8%", "0,55", "0,38", "0,16", "0", "0"),
    ("4 (Mario, 2024)", "490", "16%", "1,11", "0,76", "0,31", "61", "1"),
    ("6", "735", "24%", "1,66", "1,14", "0,47", "85", "54"),
    ("8", "980", "32%", "2,22", "1,52", "0,63", "88", "79"),
    ("10", "1.225", "40%", "2,77", "1,90", "0,79", "88", "85"),
    ("13", "1.592,5", "52%", "3,61", "2,47", "1,02", "88", "88"),
)
ENCABEZADO_2 = ("Obligación (horas por semana y por hogar)", "Puestos de 40 horas a la paridad (miles)", "Valor / recaudación de 2024",
                "Obligación / pool: desocupados de 25 y más", "Desocupados de 18 y más", "Potencialmente empleables",
                "Trimestres en que supera al pool de 25 y más", "Al de 18 y más")


def cuadro_2():
    filas = []
    for horas in (2, 4, 6, 8, 10, 13):
        puestos = horas * PUESTOS_POR_HORA
        filas.append((str(horas) + (" (Mario, 2024)" if horas == 4 else ""),
                      sin_ceros(puestos / 1e3, 1),
                      escribe(100 * puestos * PUESTO_POR_ANIO / RECAUDACION, 0) + "%",
                      escribe(puestos / DES25, 2), escribe(puestos / DES18, 2), escribe(puestos / POTENCIAL, 2),
                      str(supera(horas, H25)), str(supera(horas, H18))))
    return tuple(filas)


def main():
    print("CIFRAS DE LA SECCIÓN 4 DEL ARTÍCULO Y CUADRO 2")
    print()
    bien = 0
    for dice, esperado, valor, decimales, cuenta, recorta, palabras in CIFRAS:
        escrito = sin_ceros(valor, decimales) if recorta else escribe(valor, decimales)
        coincide = escrito == esperado
        bien += coincide
        segun = f"el artículo lo dice en palabras; en números, {esperado}" if palabras else f"el artículo dice {esperado}"
        print(f"  [{'sí' if coincide else 'NO'}] «{dice}»: {segun}; los datos dan {valor!r} ({escrito}). {cuenta}")
    print()
    print("Otras cosas que el artículo dice en palabras (se informa el valor, sin comparar)")
    for dice, valor in EN_PALABRAS:
        print(f"  {dice}: {escribe(valor, 2)}")
    print()
    print("Cuadro 2, rehecho")
    rehecho = cuadro_2()
    print("  | " + " | ".join(ENCABEZADO_2) + " |")
    for fila in rehecho:
        print("  | " + " | ".join(fila) + " |")
    celdas = sum(len(f) for f in CUADRO_2)
    iguales = sum(a == b for fa, fb in zip(CUADRO_2, rehecho) for a, b in zip(fa, fb))
    print(f"  Celdas iguales a las del artículo: {iguales} de {celdas}.")
    print()
    print(f"RESULTADO: {bien} de {len(CIFRAS)} cifras coinciden, y {iguales} de {celdas} celdas del cuadro 2.")
    return 0 if bien == len(CIFRAS) and iguales == celdas else 1


if __name__ == "__main__":
    sys.exit(main())
