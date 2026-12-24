# -*- coding: utf-8 -*-
"""
Rehace las cifras de la sección 4 del artículo (los órdenes de magnitud para la provincia de
Buenos Aires) y el cuadro 2.

No usa el modelo. Lee dos archivos de esta carpeta:
- serie_trimestral.csv: por trimestre, los hogares y los desocupados de los aglomerados de la
  provincia, calculados con los microdatos de la EPH (INDEC);
- datos_2024.csv: los demás datos, cada uno con su fuente.
Qué es cada dato y cómo se armó la serie está en LEEME_pba.md.

La base es una sola: los desocupados de 18 años y más. Cuántos entrarían al programa no se
sabe de antemano, y la cuenta se hace para tres niveles de absorción: que entre la mitad de
esa cifra, toda o el doble.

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
NIVELES = (("la mitad", 0.5), ("todos", 1.0), ("el doble", 2.0))     # niveles de absorción

# --- Las cuentas ---------------------------------------------------------------------------
# Puestos de una jornada que sostiene, a la paridad, una hora por semana y por hogar.
PUESTOS_POR_HORA = HOGARES / JORNADA
# Horas por semana y por hogar con las que la obligación iguala al pool de desocupados de 18
# años y más, con los hogares de cada trimestre: jornada × desocupados / hogares.
H18 = [JORNADA * float(f["des18"]) / float(f["hogares"]) for f in SERIE]
CON_RESERVAS = [f["reserva_indec"] == "True" for f in SERIE]
T2024 = next(f for f in SERIE if f["periodo"] == "2024T2")
T2026 = next(f for f in SERIE if f["periodo"] == "2026T2")
DES18, EE18 = float(T2024["des18"]), float(T2024["ee_des18"])
SUBOCUPADOS = DATO["subocupados_18_y_mas"]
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


def alcanza(horas, nivel=1.0):
    """En cuántos trimestres una obligación de tantas horas por hogar supera al pool, si entra
    al programa esa parte de los desocupados (1 es todos)."""
    return sum(horas > nivel * h for h in H18)


def no_alcanza(horas, nivel=1.0):
    """Los trimestres en que no lo supera."""
    return [f["periodo"] for f, h in zip(SERIE, H18) if not horas > nivel * h]


CIFRAS = []


def cifra(dice, esperado, valor, decimales, cuenta, recorta=False, palabras=False):
    """palabras: el artículo no escribe ese número; lo dice en palabras."""
    CIFRAS.append((dice, esperado, valor, decimales, cuenta, recorta, palabras))


cifra("con los 4,9 millones de hogares", "4,9", HOGARES / 1e6, 1, "datos_2024.csv: hogares_del_diseno")
cifra("cada hora por hogar sostiene a la paridad 122.500 puestos de 40 horas", "122.500", PUESTOS_POR_HORA, 0, "hogares / jornada")
cifra("los desocupados de 18 años y más eran 644,7 mil", "644,7", DES18 / 1e3, 1, "serie_trimestral.csv, 2024T2, des18")
cifra("los subocupados, que ese trimestre eran 933,3 mil", "933,3", SUBOCUPADOS / 1e3, 1, "datos_2024.csv: subocupados_18_y_mas")
cifra("con ellos la cuenta llega a 2,4 veces los desocupados", "2,4", (DES18 + SUBOCUPADOS) / DES18, 1, "(des18 + subocupados) / des18")
cifra("cuatro horas cubren 76% de los desocupados", "76", 100 * 4 * PUESTOS_POR_HORA / DES18, 0, "4 × puestos por hora / des18")
cifra("para todos hacen falta 5,3", "5,3", DES18 / PUESTOS_POR_HORA, 1, "des18 / puestos por hora")
cifra("de 4,6", "4,6", (DES18 - 1.96 * EE18) / PUESTOS_POR_HORA, 1, "(des18 − 1,96 × error estándar) / puestos por hora")
cifra("a 5,9 por el error muestral", "5,9", (DES18 + 1.96 * EE18) / PUESTOS_POR_HORA, 1, "(des18 + 1,96 × error estándar) / puestos por hora")
cifra("para el doble, 10,5", "10,5", 2 * DES18 / PUESTOS_POR_HORA, 1, "2 × des18 / puestos por hora")
cifra("y con los subocupados, 12,9", "12,9", (DES18 + SUBOCUPADOS) / PUESTOS_POR_HORA, 1, "(des18 + subocupados) / puestos por hora")
cifra("con cuatro horas, 76% del salario en pesos si entran todos los desocupados", "76", 100 * 4 * PUESTOS_POR_HORA / DES18, 0,
      "4 × puestos por hora / des18: la razón entre los puestos que la obligación sostiene y los que entran")
cifra("y 38% si entra el doble", "38", 100 * 4 * PUESTOS_POR_HORA / (2 * DES18), 0, "4 × puestos por hora / (2 × des18)")
cifra("la obligación que iguala al pool de desocupados fue de 4", "4", min(H18), 1, "serie_trimestral.csv: mínimo de jornada × des18 / hogares", recorta=True)
cifra("a 11,5 horas entre 2003 y 2026", "11,5", max(H18), 1, "serie_trimestral.csv: máximo de jornada × des18 / hogares")
cifra("en el segundo trimestre de 2026, de 5,2", "5,2", JORNADA * float(T2026["des18"]) / float(T2026["hogares"]), 1, "serie_trimestral.csv, 2026T2")
cifra("cuatro horas habrían alcanzado para todos en uno", "1", alcanza(4), 0, "serie_trimestral.csv: trimestres con 4 mayor que jornada × des18 / hogares",
      palabras=True)
cifra("de los 88 trimestres con microdatos", "88", len(SERIE), 0, "serie_trimestral.csv: filas")
cifra("y para la mitad en 79", "79", alcanza(4, 0.5), 0, "serie_trimestral.csv: trimestres con 4 mayor que la mitad de jornada × des18 / hogares")
cifra("ocho habrían alcanzado para todos en 79", "79", alcanza(8), 0, "serie_trimestral.csv: trimestres con 8 mayor que jornada × des18 / hogares")
cifra("y para el doble en uno", "1", alcanza(8, 2.0), 0, "serie_trimestral.csv: trimestres con 8 mayor que el doble de jornada × des18 / hogares",
      palabras=True)
cifra("los nueve trimestres restantes", "9", len(no_alcanza(8)), 0, "88 − 79", palabras=True)
cifra("son, en los dos casos, los mismos", "9", len(set(no_alcanza(8)) & set(no_alcanza(4, 0.5))), 0,
      "trimestres en que no alcanzan ni ocho horas para todos ni cuatro para la mitad", palabras=True)
cifra("ninguno cae en los años cuyas series el INDEC pide considerar con reservas", "0",
      sum(c for c, h in zip(CON_RESERVAS, H18) if not 8 > h), 0, "de esos nueve, los que tienen reserva_indec = True", palabras=True)
cifra("con ocho por hogar, los contribuyentes habrían trabajado 2,7", "2,7", 8 - JORNADA * DES18 / HOGARES, 1, "8 − jornada × des18 / hogares del diseño")
cifra("cada hora por hogar equivale a 4% de lo que la provincia recaudó en 2024", "4", 100 * PUESTOS_POR_HORA * PUESTO_POR_ANIO / RECAUDACION, 0,
      "puestos por hora × salario mínimo × 12 / recaudación")
cifra("las cuatro del diseño, a 16%", "16", 100 * 4 * PUESTOS_POR_HORA * PUESTO_POR_ANIO / RECAUDACION, 0, "4 × lo anterior")
cifra("pagar en pesos a todos los desocupados costaba 21% de esa recaudación", "21", 100 * DES18 * PUESTO_POR_ANIO / RECAUDACION, 0,
      "des18 × salario mínimo × 12 / recaudación")
cifra("a la mitad, 10%", "10", 100 * 0.5 * DES18 * PUESTO_POR_ANIO / RECAUDACION, 0, "la mitad de lo anterior")
cifra("al doble, 42%", "42", 100 * 2 * DES18 * PUESTO_POR_ANIO / RECAUDACION, 0, "el doble")
cifra("0,9% del producto bruto geográfico", "0,9", 100 * DES18 * PUESTO_POR_ANIO / PBG, 1, "des18 × salario mínimo × 12 / producto bruto geográfico")
cifra("0,5%", "0,5", 100 * 0.5 * DES18 * PUESTO_POR_ANIO / PBG, 1, "la mitad")
cifra("y 1,8%", "1,8", 100 * 2 * DES18 * PUESTO_POR_ANIO / PBG, 1, "el doble")

# Otras cosas que el artículo dice en palabras: se informa el valor, sin comparar.
EN_PALABRAS = (
    ("introducción: cuatro horas cubren en 2024 tres cuartos de los desocupados de 18 años y más", 4 * PUESTOS_POR_HORA / DES18),
    ("las cuatro horas del diseño, casi cuatro veces el impuesto inmobiliario edificado", 4 * PUESTOS_POR_HORA * PUESTO_POR_ANIO / DATO["inmobiliario_edificado_2024"]),
    ("conclusiones: un impuesto de un quinto de lo que la provincia recauda", DES18 * PUESTO_POR_ANIO / RECAUDACION),
    ("de un décimo si entra la mitad", 0.5 * DES18 * PUESTO_POR_ANIO / RECAUDACION),
    ("y de dos quintos si entra el doble", 2 * DES18 * PUESTO_POR_ANIO / RECAUDACION),
)

# --- Cuadro 2 ------------------------------------------------------------------------------
CUADRO_2 = (
    ("2", "245", "8%", "0,38", "1", "0", "0"),
    ("4 (Mario, 2024)", "490", "16%", "0,76", "79", "1", "0"),
    ("6", "735", "24%", "1,14", "88", "54", "0"),
    ("8", "980", "32%", "1,52", "88", "79", "1"),
    ("10", "1.225", "40%", "1,90", "88", "85", "27"),
    ("13", "1.592,5", "52%", "2,47", "88", "88", "67"),
)
ENCABEZADO_2 = ("Obligación (horas por semana y por hogar)", "Puestos de 40 horas a la paridad (miles)", "Valor / recaudación de 2024",
                "Obligación / desocupados de 18 años y más", "Trimestres en que alcanza si entra la mitad", "Si entran todos", "Si entra el doble")


def cuadro_2():
    filas = []
    for horas in (2, 4, 6, 8, 10, 13):
        puestos = horas * PUESTOS_POR_HORA
        filas.append((str(horas) + (" (Mario, 2024)" if horas == 4 else ""),
                      sin_ceros(puestos / 1e3, 1),
                      escribe(100 * puestos * PUESTO_POR_ANIO / RECAUDACION, 0) + "%",
                      escribe(puestos / DES18, 2)) + tuple(str(alcanza(horas, nivel)) for _, nivel in NIVELES))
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
    print(f"  los trimestres en que ocho horas no alcanzan para todos, que son los que siguen a la crisis de 2001: {', '.join(no_alcanza(8))}")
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
