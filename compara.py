# -*- coding: utf-8 -*-
"""
Compara los resultados de esta carpeta con los de otra corrida del mismo paquete, valor por
valor.

Sirve para comprobar una corrida hecha en otra computadora. Ahí las huellas del manifiesto
pueden cambiar, porque los últimos decimales dependen del sistema; lo que tiene que coincidir
son los valores.

Uso:
    python -B -X utf8 compara.py <otra carpeta>

<otra carpeta> es una copia del paquete en la que se corrió replica.py: tiene que tener
resultados/ y tablas_de_apoyo/. Este programa no corre nada del modelo y no escribe nada:
lee los dos juegos de archivos e imprime qué encontró.

Qué mira:
- las trayectorias (un CSV por corrida): que terminen en el mismo período y cuánto difieren
  en cualquier período y variable;
- los resúmenes y las tablas de apoyo: en las corridas que terminan, que terminen igual, que
  no cambie ningún texto y cuánto difieren los números;
- las corridas que no llegan al reposo: ahí el último valor depende de la computadora, y lo
  que se compara es la amplitud de rho.

Termina con «COINCIDEN» si todo cumple las tolerancias de abajo, y con «NO COINCIDEN» si no.
Sólo usa la biblioteca estándar.
"""

import csv
import hashlib
import pathlib
import re
import sys

sys.dont_write_bytecode = True

# Tolerancias. Las diferencias se miden como |x − y| / max(|x|, 1).
TOL_TRAYECTORIAS = 1e-9     # cualquier período y variable de una trayectoria
TOL_RESUMENES = 1e-6        # los números de los resúmenes y las tablas, en las corridas que terminan
TOL_AMPLITUD = 0.01         # la amplitud de rho de una corrida sin reposo: 1%

SIN_REPOSO = ("sin reposo", "tope")
NUMERO = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
AMPLITUD_EN_TEXTO = re.compile(r"amplitud de rho (-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)")


def es_cuenta(columna, p, q):
    """Una columna que cuenta períodos, con dos enteros: puede cambiar en uno entre
    computadoras, porque el período en que se cumple un criterio depende del último decimal."""
    return (("periodo" in columna or columna.startswith("contados") or columna.startswith("t_"))
            and p.lstrip("-").isdigit() and q.lstrip("-").isdigit())


def huella(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


def leer(ruta):
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def es_numero(texto):
    try:
        float(texto)
        return True
    except ValueError:
        return False


def diferencia(x, y):
    x, y = float(x), float(y)
    if x == y or (x != x and y != y):
        return 0.0
    return abs(x - y) / max(abs(x), 1.0)


def diferencia_texto(x, y):
    """Dos celdas de texto: None si el texto cambia; si es el mismo salvo los números que
    trae, la mayor diferencia entre esos números."""
    if NUMERO.sub("#", x) != NUMERO.sub("#", y):
        return None
    return max([diferencia(p, q) for p, q in zip(NUMERO.findall(x), NUMERO.findall(y))] or [0.0])


def archivos(raiz):
    return sorted(str(p.relative_to(raiz)).replace("\\", "/")
                  for carpeta in ("resultados", "tablas_de_apoyo")
                  for p in (raiz / carpeta).rglob("*") if p.is_file())


def es_trayectoria(nombre):
    return (nombre.startswith("resultados/") and nombre.endswith(".csv")
            and "resumen" not in nombre and not nombre.endswith("barridos.csv")
            and not nombre.endswith("parametros_de_los_casos.csv"))


def nombre_de_fila(nombre, fila):
    if "robustez" in nombre or "estabilidad" in nombre:
        return " ".join(fila[:3])
    if nombre.endswith("barridos.csv"):
        return " ".join(fila[:4])
    if nombre.endswith("parametros_de_los_casos.csv"):
        return "/".join(fila[:2]) + " desde el " + fila[5]
    if "igualdad" in nombre:
        return fila[0] + ", período " + fila[2]
    if nombre.startswith("tablas_de_apoyo/"):
        return " ".join(fila[:3])
    return fila[0]


def main(argumentos):
    if len(argumentos) != 1:
        print(__doc__)
        return 2
    A = pathlib.Path(__file__).resolve().parent
    B = pathlib.Path(argumentos[0]).resolve()
    fallas = []

    print("COMPARACIÓN DE DOS CORRIDAS DEL PAQUETE, VALOR POR VALOR")
    print("esta carpeta y <otra carpeta>")
    print()
    for carpeta in ("resultados", "tablas_de_apoyo"):
        if not (B / carpeta).is_dir():
            print(f"En la otra carpeta no está {carpeta}/: ahí hay que correr replica.py antes.")
            return 2
    la, lb = archivos(A), archivos(B)
    if la != lb:
        solo_a = sorted(set(la) - set(lb))
        solo_b = sorted(set(lb) - set(la))
        print(f"Los dos juegos no tienen los mismos archivos. Sólo en esta carpeta: {len(solo_a)}"
              f"{' (' + ', '.join(solo_a[:5]) + ')' if solo_a else ''}. Sólo en la otra: {len(solo_b)}"
              f"{' (' + ', '.join(solo_b[:5]) + ')' if solo_b else ''}.")
        fallas.append("no tienen los mismos archivos")
    comunes = [x for x in la if x in set(lb)]
    iguales = {x for x in comunes if huella(A / x) == huella(B / x)}
    print(f"Archivos de resultados/ y tablas_de_apoyo/: {len(comunes)}. Con la misma huella en las "
          f"dos: {len(iguales)}; con otra huella: {len(comunes) - len(iguales)}.")
    if len(iguales) == len(comunes):
        print("Todos los archivos son idénticos.")
    print()

    # --- Trayectorias ---------------------------------------------------------------------
    tray = [x for x in comunes if es_trayectoria(x)]
    print(f"TRAYECTORIAS: {len(tray)}")
    peor, largos = (0.0, ""), []
    for x in tray:
        if x in iguales:
            continue
        ra, rb = leer(A / x), leer(B / x)
        if len(ra) != len(rb):
            largos.append(f"{x}: {len(ra) - 2} y {len(rb) - 2} períodos")
        for i in range(1, min(len(ra), len(rb))):
            for j in range(1, len(ra[0])):
                d = diferencia(ra[i][j], rb[i][j])
                if d > peor[0]:
                    peor = (d, f"{x}, período {ra[i][0]}, {ra[0][j]}")
    print(f"  con la misma huella: {sum(x in iguales for x in tray)}")
    print(f"  mayor diferencia en cualquier período y variable: {peor[0]:.2e}"
          f"{' (' + peor[1] + ')' if peor[1] else ''}")
    if largos:
        print("  no terminan en el mismo período: " + "; ".join(largos))
        fallas.append("hay trayectorias que no terminan en el mismo período")
    if peor[0] >= TOL_TRAYECTORIAS:
        fallas.append("una trayectoria difiere en más de %g" % TOL_TRAYECTORIAS)
    print()

    # --- Resúmenes y tablas ---------------------------------------------------------------
    otros = [x for x in comunes if not es_trayectoria(x) and x.endswith(".csv")]
    print(f"RESÚMENES Y TABLAS DE APOYO (CSV): {len(otros)}")
    sin_reposo = []          # (archivo, nombre, fila de esta carpeta, fila de la otra, cabecera)
    for x in otros:
        if x in iguales:
            print(f"  {x}: misma huella")
            continue
        ra, rb = leer(A / x), leer(B / x)
        cab = ra[0]
        if len(ra) != len(rb) or cab != rb[0]:
            print(f"  {x}: no tienen las mismas filas o columnas")
            fallas.append(f"{x} no tiene las mismas filas o columnas")
            continue
        col_termina = cab.index("termina") if "termina" in cab else None
        peor, cuentas, textos, cambia_fin = (0.0, ""), [], [], []
        for fa, fb in zip(ra[1:], rb[1:]):
            nombre = nombre_de_fila(x, fa)
            if col_termina is not None and fa[col_termina] != fb[col_termina]:
                cambia_fin.append(f"{nombre}: «{fa[col_termina]}» y «{fb[col_termina]}»")
                continue
            floja = ((col_termina is not None and fa[col_termina] in SIN_REPOSO)
                     or "sin reposo" in fa)
            if floja:
                if fa != fb:
                    sin_reposo.append((x, nombre, fa, fb, cab))
                continue
            for j, (p, q) in enumerate(zip(fa, fb)):
                if p == q:
                    continue
                if es_cuenta(cab[j], p, q):
                    cuentas.append((nombre, cab[j], int(p), int(q)))
                    continue
                if es_numero(p) and es_numero(q):
                    d = diferencia(p, q)
                else:
                    d = diferencia_texto(p, q)
                    if d is None:
                        textos.append(f"{nombre}, {cab[j]}")
                        continue
                if d > peor[0]:
                    peor = (d, f"{nombre}, {cab[j]}")
        print(f"  {x}: mayor diferencia en las corridas que terminan {peor[0]:.2e}"
              f"{' (' + peor[1] + ')' if peor[1] else ''}")
        if cuentas:
            print(f"      cuentas de períodos que cambian ({len(cuentas)}): "
                  + "; ".join(f"{n}, {c}: {p} y {q}" for n, c, p, q in cuentas[:6])
                  + (" …" if len(cuentas) > 6 else ""))
            if any(abs(p - q) > 1 for _, _, p, q in cuentas):
                fallas.append(f"{x}: una cuenta de períodos cambia en más de uno")
        if cambia_fin:
            print("      terminan de otro modo: " + "; ".join(cambia_fin[:6]))
            fallas.append(f"{x}: hay corridas que terminan de otro modo")
        if textos:
            print("      cambia un texto: " + "; ".join(textos[:6]))
            fallas.append(f"{x}: cambia un texto en una corrida que termina")
        if peor[0] >= TOL_RESUMENES:
            fallas.append(f"{x}: una corrida que termina difiere en más de %g" % TOL_RESUMENES)
    print()

    # --- Corridas sin reposo --------------------------------------------------------------
    print(f"CORRIDAS QUE NO LLEGAN AL REPOSO Y DIFIEREN: {len(sin_reposo)}")
    print("  El último valor depende de la computadora. Se compara la amplitud de rho.")
    for x, nombre, fa, fb, cab in sin_reposo:
        amplitudes = [c for c in cab if c.startswith("amplitud_rho")]
        if amplitudes:
            pares = []
            for c in amplitudes:
                va, vb = fa[cab.index(c)], fb[cab.index(c)]
                if va != "" and vb != "":
                    pares.append((c, float(va), float(vb)))
            bien = all(abs(a - b) <= TOL_AMPLITUD * max(abs(a), 1e-12) for _, a, b in pares)
            print(f"  {x}, {nombre}: " + "; ".join(f"{c} {a:.6f} y {b:.6f}" for c, a, b in pares)
                  + ("" if bien else "  <-- no coinciden"))
            if not bien:
                fallas.append(f"{x}, {nombre}: la amplitud de rho no coincide")
        else:
            en_a = [float(v) for celda in fa for v in AMPLITUD_EN_TEXTO.findall(celda)]
            en_b = [float(v) for celda in fb for v in AMPLITUD_EN_TEXTO.findall(celda)]
            if en_a and len(en_a) == len(en_b):
                bien = all(abs(a - b) <= TOL_AMPLITUD * max(abs(a), 1e-12) for a, b in zip(en_a, en_b))
                print(f"  {x}, {nombre}: amplitud de rho "
                      + "; ".join(f"{a:.6f} y {b:.6f}" for a, b in zip(en_a, en_b))
                      + ("" if bien else "  <-- no coinciden"))
                if not bien:
                    fallas.append(f"{x}, {nombre}: la amplitud de rho no coincide")
            else:
                print(f"  {x}, {nombre}: difiere y la fila no trae la amplitud de rho; está en "
                      f"resultados/estabilidad_resumen.csv")
    print()

    # --- Tablas en Markdown ---------------------------------------------------------------
    md = [x for x in comunes if x.endswith(".md") and x not in iguales]
    if md:
        print("TABLAS DE APOYO EN MARKDOWN CON OTRA HUELLA (los valores están en sus CSV):")
        for x in md:
            ta = (A / x).read_text(encoding="utf-8").split("\n")
            tb = (B / x).read_text(encoding="utf-8").split("\n")
            n = sum(p != q for p, q in zip(ta, tb)) + abs(len(ta) - len(tb))
            print(f"  {x}: {n} líneas distintas de {len(ta)}")
        print()

    if fallas:
        print("NO COINCIDEN:")
        for texto in fallas:
            print("  - " + texto)
        return 1
    print("COINCIDEN: las dos corridas dan los mismos valores, con las tolerancias de este "
          "programa.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
