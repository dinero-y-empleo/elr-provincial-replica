# Los órdenes de magnitud para la provincia de Buenos Aires

Esta carpeta rehace las cifras de la sección 4 del artículo y el cuadro 2. No usa el modelo:
son cuentas con datos de la provincia.

| Archivo | Qué es |
|---|---|
| `LEEME_pba.md` | Este archivo. |
| `serie_trimestral.csv` | Por trimestre, los hogares y los desocupados de los aglomerados de la provincia. |
| `datos_2024.csv` | Los demás datos que usan las cuentas, cada uno con su unidad y su fuente. |
| `calculos_pba.py` | El programa que rehace cada cifra de la sección y el cuadro 2. |
| `serie_desde_microdatos.py` | El programa que arma `serie_trimestral.csv` con los microdatos de la EPH. |

## Cómo se corre

Desde esta carpeta:

    python -B -X utf8 calculos_pba.py

Sólo usa la biblioteca estándar de Python. No escribe nada: imprime, para cada cifra, qué dice
el artículo y el valor que sale de los datos.

## La cuenta

A la paridad, una unidad de la moneda provincial vale una hora de trabajo. Por eso la
obligación y el pool se comparan en horas por semana:

    horas de la obligación = horas por hogar × hogares
    horas del pool         = jornada × personas que entran al programa

De ahí salen las dos medidas del artículo:

    puestos que sostiene una hora por hogar   = hogares / jornada
    horas por hogar que igualan la obligación al pool = jornada × personas que entran / hogares

El pool no son sólo los desocupados: con el programa en marcha se ofrecerían también personas
que hoy no buscan empleo, y cuántas no se sabe de antemano. La cuenta parte de una sola base,
los desocupados de 18 años y más, y se hace para tres niveles de absorción: que entre la
mitad de esa cifra, toda o el doble. El doble equivale a un inactivo por cada desocupado, la
proporción que Galasso y Ravallion (2004) estiman entre quienes consiguieron trabajo por el
Plan Jefes y Jefas de Hogar.

La cuenta es lineal: cada nivel pide las horas de «todos» multiplicadas por el nivel. Como
referencia, sumar a los subocupados lleva la cuenta a 2,4 veces los desocupados.

El cuadro 2 y las cuentas del segundo trimestre de 2024 usan los hogares de Mario (2024),
4,9 millones, y su jornada de 40 horas. La serie por trimestre usa los hogares de cada
trimestre.

## `serie_trimestral.csv`

Sale de los microdatos de la Encuesta Permanente de Hogares (EPH) del INDEC, base individual,
del tercer trimestre de 2003 al segundo de 2026. Son 88 trimestres.

| Columna | Qué es |
|---|---|
| `periodo`, `anio`, `trim` | El trimestre. |
| `n_aglomerados` | Cuántos aglomerados de la provincia releva la encuesta en ese trimestre. |
| `hogares` | Hogares de esos aglomerados. |
| `des25`, `des18` | Desocupados de 25 años y más, y de 18 años y más. |
| `ee_des25`, `ee_des18` | Error estándar de cada uno. |
| `h25`, `h18` | Horas por semana y por hogar que hacen falta para todos los desocupados de cada grupo de edad: 40 × desocupados / hogares. |
| `h25_inf`, `h25_sup`, `h18_inf`, `h18_sup` | Lo mismo con los desocupados menos y más 1,96 errores estándar. |
| `reserva_indec` | `True` en los trimestres cuyas series el INDEC (2016) pide considerar con reservas. |

El artículo usa las columnas de los desocupados de 18 años y más. Las de 25 años y más están
en el archivo y ninguna cuenta las usa.

Cómo se armó:

- **Aglomerados.** Partidos del Gran Buenos Aires (código 33), Gran La Plata (2), Bahía
  Blanca-Cerri (3) y Mar del Plata (34) en todos los trimestres; San Nicolás-Villa
  Constitución (38) y Viedma-Carmen de Patagones (93) desde el tercer trimestre de 2006. La
  encuesta no releva toda la provincia.
- **Desocupados.** Personas con `ESTADO` igual a 2 y la edad (`CH06`) que corresponda, sumadas
  con el ponderador `PONDERA`.
- **Hogares.** Un ponderador `PONDERA` por hogar, sumado. El hogar es el par `CODUSU` y
  `NRO_HOGAR`.
- **Error estándar.** Es una aproximación: toma el hogar como conglomerado y el aglomerado
  como estrato.
- **Trimestres que faltan.** No hay microdatos del tercer trimestre de 2007, ni del tercero de
  2015 al primero de 2016.
- **Años con reservas.** Del segundo trimestre de 2007 al cuarto de 2015.

Los microdatos son públicos y los distribuye el INDEC. No están en esta carpeta.

## `serie_desde_microdatos.py`

Arma la serie desde el origen. Lee las bases individuales de la EPH como las distribuye el
INDEC, en zip con DBF o con txt, y también archivos DBF o txt sueltos. La serie del paquete
se armó con las bases en DBF del tercer trimestre de 2003 al segundo de 2015 y con las bases
en txt desde el segundo trimestre de 2016. De las bases en DBF, cinco se bajaron en .rar y no
en zip (el primer trimestre, el tercero y el cuarto de 2014, y los dos primeros de 2015): hay
que descomprimirlas antes.

    python -B -X utf8 serie_desde_microdatos.py <carpeta con los microdatos> [más carpetas] [--salida <carpeta>]

Compara lo que arma con `serie_trimestral.csv`, trimestre por trimestre, y dice cuáles no
encontró. Con los microdatos del segundo trimestre de 2024 cuenta además los subocupados de
`datos_2024.csv`. Con `--salida` escribe la serie armada en esa carpeta; sin eso no escribe
nada. Necesita numpy y pandas.

## `datos_2024.csv`

Cada fila es un dato: `clave`, `valor`, `unidad` y `fuente`.

- **Hogares y jornada.** Son los de Mario (2024).
- **Subocupados de 18 años y más, segundo trimestre de 2024.** Ocupados con `INTENSI` igual a
  1 (subocupación por insuficiencia horaria) en los seis aglomerados, sumados con `PONDERA`.
  Mario (2018) dimensiona el programa con los desocupados y los subocupados; aquí son una
  referencia de hasta dónde llega esa cuenta, no la base.
- **Salario mínimo.** El salario mínimo, vital y móvil de mayo de 2024, por doce meses. Valuar
  cada jornada completa en un salario mínimo es un supuesto.
- **Recaudación e impuesto inmobiliario edificado de 2024.** Recaudación tributaria de origen
  provincial, por mes y por concepto, del Ministerio de Economía de la provincia de Buenos
  Aires (catálogo de datos abiertos de la provincia, conjunto «Recaudación provincial»,
  `https://catalogo.datos.gba.gob.ar/dataset/recaudacion`, bajado el 16/12/2026). Es la suma de
  los doce meses de 2024. El catálogo dice que los montos están en millones de pesos; están en
  miles. Acá ya están pasados a millones: así la recaudación de 2024 es 4,4% del producto
  bruto geográfico.
- **Producto bruto geográfico de 2024.** A precios corrientes, de la Dirección Provincial de
  Estadística (mismo catálogo, conjunto «Producto Bruto Geográfico (PBG)»,
  `https://catalogo.datos.gba.gob.ar/dataset/pbg`, bajado el 16/12/2026). El dato de 2024 es
  preliminar.

## Referencias

Galasso y Ravallion (2004), INDEC (2016), Mario (2018) y Mario (2024): las referencias
completas están en la bibliografía del artículo.
