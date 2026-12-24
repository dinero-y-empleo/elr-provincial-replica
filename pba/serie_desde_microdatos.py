# -*- coding: utf-8 -*-
"""
Arma serie_trimestral.csv con los microdatos de la Encuesta Permanente de Hogares (EPH) del
INDEC, y cuenta los subocupados del segundo trimestre de 2024 que trae datos_2024.csv.

Los microdatos no están en el paquete: son públicos y los distribuye el INDEC (base individual
de cada trimestre). El programa los lee como se bajan:

- los zip con DBF (por ejemplo t403_dbf.zip);
- los zip con txt (por ejemplo EPH_usu_2_Trim_2024_txt.zip);
- archivos sueltos: Individual_t403.dbf, usu_individual_T224.txt y parecidos. Una base que
  venga en .rar hay que descomprimirla antes.

La serie del paquete se armó con las bases en DBF del tercer trimestre de 2003 al segundo de
2015 y con las bases en txt desde el segundo trimestre de 2016.

El trimestre se toma del nombre del archivo. Si un trimestre está en varios archivos se usa
uno solo: primero los zip con DBF, después los DBF sueltos, los zip con txt y los txt sueltos;
dentro de cada clase, el primero por orden alfabético de la ruta, sin distinguir mayúsculas.
Un archivo sin la columna ESTADO, o con esa columna vacía, se saltea.

Uso, desde esta carpeta:
    python -B -X utf8 serie_desde_microdatos.py <carpeta con los microdatos> [más carpetas] [--salida <carpeta>]

Busca también en las subcarpetas. Compara lo que arma con serie_trimestral.csv, fila por fila
y con los decimales del archivo, y con datos_2024.csv, e informa los trimestres que no
encontró. Con --salida escribe ahí la serie armada, con el mismo formato; sin eso no escribe
nada.

Necesita numpy y pandas.
"""
import re
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
PBA = [33, 2, 3, 34, 38, 93]   # Partidos del GBA, Gran La Plata, Bahía Blanca-Cerri, Mar del Plata,
                               # San Nicolás-Villa Constitución y Viedma-Carmen de Patagones (los dos últimos, desde 2006T3)
JORNADA = 40                   # horas por semana de cada desocupado
COLUMNAS = ["CODUSU", "NRO_HOGAR", "AGLOMERADO", "PONDERA", "CH06", "ESTADO", "INTENSI"]
RESERVA_DESDE, RESERVA_HASTA = "2007T2", "2015T4"      # años cuyas series el INDEC (2016) pide considerar con reservas
ORDEN = ["periodo", "anio", "trim", "n_aglomerados", "hogares", "des25", "ee_des25", "h25", "h25_inf", "h25_sup",
         "des18", "ee_des18", "h18", "h18_inf", "h18_sup", "reserva_indec"]


def trimestre(nombre):
    """(año, trimestre) según el nombre del archivo, o None."""
    n = nombre.lower()
    m = re.search(r"t(\d)(\d\d)(?!\d)", n)
    if m and 1 <= int(m.group(1)) <= 4:
        return 2000 + int(m.group(2)), int(m.group(1))
    m = re.search(r"(\d)(?:to|do|er)?[._ ]?trim[._ ]?(\d{4})", n)
    if m and 1 <= int(m.group(1)) <= 4:
        return int(m.group(2)), int(m.group(1))
    return None


def de_dbf(crudo):
    """Las columnas que hacen falta de un archivo DBF, como texto."""
    n = int.from_bytes(crudo[4:8], "little")
    largo_encabezado = int.from_bytes(crudo[8:10], "little")
    campos, o = [], 32
    while crudo[o] != 0x0D:
        campos.append((crudo[o:o + 11].split(b"\x00")[0].decode("latin-1").upper(), crudo[o + 16]))
        o += 32
    tipo = np.dtype([("_borrado", "S1")] + [(nombre, "S%d" % largo) for nombre, largo in campos])
    a = np.frombuffer(crudo, dtype=tipo, count=n, offset=largo_encabezado)
    return pd.DataFrame({nombre: pd.Series(a[nombre]).str.decode("latin-1") for nombre, _ in campos if nombre in COLUMNAS})


def de_txt(origen):
    return pd.read_csv(origen, sep=";", dtype=str, encoding="latin-1", usecols=lambda c: c.strip('"').upper() in COLUMNAS)


def ordena(d):
    """Columnas con su nombre en mayúsculas y los números como números. None si el archivo no sirve."""
    d.columns = [c.strip('"').upper() for c in d.columns]
    if "ESTADO" not in d.columns:
        return None
    for c in COLUMNAS:
        if c not in d.columns:
            d[c] = np.nan
    for c in COLUMNAS[1:]:
        d[c] = pd.to_numeric(d[c].astype(str).str.replace(",", ".", regex=False).str.strip(), errors="coerce")
    d["CODUSU"] = d["CODUSU"].astype(str).str.strip()
    return None if d["ESTADO"].isna().all() else d[COLUMNAS]


def individual(nombres, final):
    return [x for x in nombres if "ind" in x.lower() and x.lower().endswith(final)]


def fuentes(carpetas):
    """Los archivos que pueden traer una base individual, en el orden en que se usan."""
    # Mismo orden en cualquier sistema: por las partes de la ruta, sin distinguir mayúsculas.
    todos = sorted((p for c in carpetas for p in Path(c).rglob("*") if p.is_file()),
                   key=lambda p: (tuple(x.casefold() for x in p.parts), p.parts))
    zips = [p for p in todos if p.suffix.lower() == ".zip"]
    lista = []
    for p in zips:                                             # 1. zip con DBF
        with zipfile.ZipFile(p) as z:
            for x in individual(z.namelist(), ".dbf"):
                lista.append((trimestre(p.name) or trimestre(Path(x).name), "zip con DBF", p, x))
    for p in todos:                                            # 2. DBF sueltos
        if p.suffix.lower() == ".dbf" and "ind" in p.name.lower():
            lista.append((trimestre(p.name), "DBF", p, None))
    for p in zips:                                             # 3. zip con txt
        with zipfile.ZipFile(p) as z:
            for x in individual(z.namelist(), ".txt"):
                lista.append((trimestre(Path(x).name) or trimestre(p.name), "zip con txt", p, x))
    for p in todos:                                            # 4. txt sueltos
        b = p.name.lower()
        if b.endswith(".txt") and ("indiv" in b or "personas" in b) and "hogar" not in b:
            lista.append((trimestre(p.name), "txt", p, None))
    return [f for f in lista if f[0]]


def lee(clase, ruta, miembro):
    if clase == "zip con DBF":
        with zipfile.ZipFile(ruta) as z:
            return de_dbf(z.read(miembro))
    if clase == "DBF":
        return de_dbf(ruta.read_bytes())
    if clase == "zip con txt":
        with zipfile.ZipFile(ruta) as z, z.open(miembro) as f:
            return de_txt(f)
    return de_txt(ruta)


def total_y_error(d, mascara):
    """Total ponderado y error estándar, con el hogar como conglomerado y el aglomerado como estrato."""
    y = np.where(mascara, d["PONDERA"].to_numpy(), 0.0)
    g = pd.DataFrame({"h": d["AGLOMERADO"].to_numpy(),
                      "c": d["CODUSU"].astype(str).to_numpy() + "_" + d["NRO_HOGAR"].astype(str).to_numpy(),
                      "y": y})
    z = g.groupby(["h", "c"], sort=False)["y"].sum().reset_index()
    var = 0.0
    for _, zz in z.groupby("h"):
        n = len(zz)
        if n > 1:
            var += n / (n - 1) * float(((zz["y"] - zz["y"].mean()) ** 2).sum())
    return float(y.sum()), var ** 0.5


def fila_del_trimestre(periodo, d):
    d = d[d["AGLOMERADO"].isin(PBA)].copy()
    d["PONDERA"] = d["PONDERA"].astype(float)
    d["NRO_HOGAR"] = d["NRO_HOGAR"].astype(int)
    d["AGLOMERADO"] = d["AGLOMERADO"].astype(int)
    hogares = float(d.groupby(["CODUSU", "NRO_HOGAR"], sort=False)["PONDERA"].first().sum())
    fila = dict(periodo=periodo, anio=int(periodo[:4]), trim=int(periodo[-1]), n_aglomerados=int(d["AGLOMERADO"].nunique()), hogares=hogares)
    for edad in (25, 18):
        des, ee = total_y_error(d, ((d["ESTADO"] == 2) & (d["CH06"] >= edad)).to_numpy())
        fila["des%d" % edad], fila["ee_des%d" % edad] = des, ee
        fila["h%d" % edad] = JORNADA * des / hogares
        fila["h%d_inf" % edad] = JORNADA * (des - 1.96 * ee) / hogares
        fila["h%d_sup" % edad] = JORNADA * (des + 1.96 * ee) / hogares
    subocupados = float(d.loc[(d["ESTADO"] == 1) & (d["INTENSI"] == 1) & (d["CH06"] >= 18), "PONDERA"].sum())
    return fila, subocupados


def main(argumentos):
    salida = None
    if "--salida" in argumentos:
        i = argumentos.index("--salida")
        salida = Path(argumentos[i + 1])
        argumentos = argumentos[:i] + argumentos[i + 2:]
    if not argumentos:
        print(__doc__)
        return 2
    print("LA SERIE TRIMESTRAL DE LA PROVINCIA, ARMADA CON LOS MICRODATOS DE LA EPH")
    print("Python %s; numpy %s; pandas %s" % (sys.version.split()[0], np.__version__, pd.__version__))
    print()
    filas, subocupados, usados, salteados, repetidos = [], {}, {}, [], 0
    for per, clase, ruta, miembro in fuentes(argumentos):
        periodo = "%dT%d" % per
        if periodo in usados:
            repetidos += 1
            continue
        d = ordena(lee(clase, ruta, miembro))
        if d is None:
            salteados.append("%s (%s, %s)" % (ruta.name, clase, periodo))
            continue
        fila, sub = fila_del_trimestre(periodo, d)
        filas.append(fila)
        subocupados[periodo] = sub
        usados[periodo] = clase
    if not filas:
        print("No se encontró ninguna base individual en esas carpetas.")
        return 2
    S = pd.DataFrame(filas).sort_values(["anio", "trim"]).reset_index(drop=True)
    S["reserva_indec"] = (S["periodo"] >= RESERVA_DESDE) & (S["periodo"] <= RESERVA_HASTA)
    S = S[ORDEN]
    clases = {}
    for c in usados.values():
        clases[c] = clases.get(c, 0) + 1
    print("Trimestres armados: %d (%s). Archivos de un trimestre ya armado: %d." % (len(S), "; ".join("%d de %s" % (v, k) for k, v in clases.items()), repetidos))
    for s in salteados:
        print("  salteado, sin la columna ESTADO o con esa columna vacía: " + s)
    print()

    # Se compara fila por fila, con los seis decimales con que está escrito el archivo del paquete.
    # splitlines() separa igual con el fin de línea de Windows (\r\n) que con el de Linux (\n).
    renglones = S.to_csv(index=False, float_format="%.6f").splitlines()
    armadas = {x.split(",")[0]: x for x in renglones[1:] if x}
    with open(AQUI / "serie_trimestral.csv", encoding="utf-8", newline="") as f:
        del_paquete = {x.split(",")[0]: x for x in f.read().splitlines()[1:] if x}
    faltan = [p for p in del_paquete if p not in armadas]
    de_mas = [p for p in armadas if p not in del_paquete]
    distintos = [p for p in armadas if p in del_paquete and armadas[p] != del_paquete[p]]
    comunes = len(armadas) - len(de_mas)
    print("Comparación con serie_trimestral.csv (%d trimestres), fila por fila" % len(del_paquete))
    print("  trimestres armados que están en la serie: %d; con la fila igual, letra por letra: %d" % (comunes, comunes - len(distintos)))
    if distintos:
        print("  DISTINTOS: " + ", ".join(distintos))
    if faltan:
        print("  de la serie, no se encontraron microdatos de: " + ", ".join(faltan))
    if de_mas:
        print("  armados que la serie no trae: " + ", ".join(de_mas))
    bien = not distintos and not de_mas
    if "2024T2" in subocupados:
        import csv
        with open(AQUI / "datos_2024.csv", newline="", encoding="utf-8") as f:
            dato = {x["clave"]: float(x["valor"]) for x in csv.DictReader(f)}
        igual = subocupados["2024T2"] == dato["subocupados_18_y_mas"]
        bien = bien and igual
        print("  subocupados de 18 años y más, 2024T2: %d; en datos_2024.csv: %d; %s" % (subocupados["2024T2"], dato["subocupados_18_y_mas"], "iguales" if igual else "DISTINTOS"))
    else:
        print("  sin los microdatos de 2024T2 no se cuentan los subocupados de datos_2024.csv")
    print()
    if salida is not None:
        salida.mkdir(parents=True, exist_ok=True)
        # Se escribe con \n en cualquier sistema, como el archivo del paquete.
        (salida / "serie_trimestral.csv").write_bytes(("\n".join(renglones) + "\n").encode("utf-8"))
        print("Escrita: %s" % (salida / "serie_trimestral.csv"))
    if bien and not faltan:
        print("RESULTADO: COINCIDE con serie_trimestral.csv en los %d trimestres, y con datos_2024.csv." % len(del_paquete))
    elif bien:
        print("RESULTADO: COINCIDE en los %d trimestres armados; faltan los microdatos de %d." % (comunes, len(faltan)))
    else:
        print("RESULTADO: NO COINCIDE.")
    return 0 if bien else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
