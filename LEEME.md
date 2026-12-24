# Paquete de réplica de las simulaciones

## Qué es

Esta carpeta rehace desde cero, con un solo programa, todas las corridas del artículo y las
tablas de apoyo. Trae además lo que hace falta para ir de las corridas a las cifras, los
cuadros y las figuras del artículo.

| Archivo | Qué es |
|---|---|
| `LEEME.md` | Este archivo. |
| `MODELO.md` | Las ecuaciones del modelo, con las etiquetas que usa `motor.py`: (6″), (M6), (Mc′) y las demás. |
| `motor.py` | El modelo: las ecuaciones y la simulación período a período. |
| `replica.py` | El programa que corre todo con `motor.py` y escribe los resultados. |
| `resultados/` | Lo que calcula el programa: las corridas de los casos y los resúmenes. |
| `tablas_de_apoyo/` | Ocho tablas, cada una en CSV y en Markdown. |
| `MANIFIESTO.json` | Huella SHA-256 y tamaño de cada archivo de `resultados/` y de `tablas_de_apoyo/`. |
| `registro/replica_salida.txt` | Qué hizo la última corrida del programa y cuánto tardó cada paso. |
| `compara.py` | Compara los resultados de esta carpeta con los de otra corrida, valor por valor. |
| `cifras_del_articulo.py` | Saca de `resultados/` cada cifra que el artículo da de las simulaciones, y el cuadro 1. |
| `pba/` | Los órdenes de magnitud para la provincia de Buenos Aires: los datos, el programa que rehace las cifras de la sección 4 del artículo y el cuadro 2, el que arma la serie con los microdatos de la EPH, y su `LEEME_pba.md`. |
| `figuras.py` | Dibuja las seis figuras del artículo. |
| `figuras/` | Las seis figuras del artículo, en PNG. |

Para rehacer las corridas alcanzan `motor.py` y `replica.py`. El programa crea o reemplaza
`resultados/`, `tablas_de_apoyo/`, `MANIFIESTO.json` y `registro/`.

## Qué hace falta

- Python 3. Se usó Python 3.12.
- Sólo la biblioteca estándar de Python. No hay que instalar nada. Las excepciones son
  `figuras.py`, que necesita matplotlib, numpy, pandas y Pillow, y
  `pba/serie_desde_microdatos.py`, que necesita numpy y pandas, y los microdatos de la EPH.
- Unos 500 MB de memoria libre. La corrida más larga, de 200 000 períodos, ocupa unos
  400 MB mientras se calcula.
- Unos 60 MB de disco para los resultados.

## Cómo se corre y cuánto tarda

Desde esta carpeta:

    python -B -X utf8 replica.py

Sin argumentos hace los once pasos, en la secuencia de la lista de abajo. También se pueden
pedir algunos pasos, por ejemplo:

    python -B -X utf8 replica.py circulacion igualdad

Los pasos pedidos se hacen siempre en esa misma secuencia. Cada paso se puede pedir solo:
calcula los estados de partida que necesita.

`tablas` es distinto: lee lo que dejaron `casos`, `robustez` y `estabilidad`. Si falta un
archivo, lo dice y no arma la tabla que lo necesita.

El programa no lee ni escribe nada fuera de esta carpeta. No deja `__pycache__`, aunque se
lo corra sin `-B`.

En una computadora de escritorio común, todo tarda unos cinco minutos:

| Paso | Tiempo |
|---|---|
| `casos` | 10 segundos |
| `robustez` | un minuto y medio |
| `estabilidad` | dos minutos y tres cuartos |
| `emision` | 2 segundos |
| `barridos` | 23 segundos |
| `reacciones` | 3 segundos |
| `recesion` | 9 segundos |
| `circulacion` | 2 segundos |
| `igualdad` | 3 segundos |
| `parametros` | menos de un segundo |
| `tablas` | un segundo |

## Qué archivo deja cada paso

| Paso | Archivos |
|---|---|
| `casos` | `resultados/casos/<caso>.csv`, 28 archivos, uno por caso. |
| `robustez` | `resultados/robustez_resumen.csv`: 168 corridas, una fila por corrida. |
| `estabilidad` | `resultados/estabilidad_resumen.csv`: 16 corridas, una fila por corrida. |
| `emision` | `resultados/emision/<caso>.csv`, 6 archivos. |
| `barridos` | `resultados/barridos/barridos.csv`: 133 corridas, una fila por corrida. Y dos corridas completas, `trayectoria_phiM_0.01.csv` y `trayectoria_phiM_0.03.csv`. |
| `reacciones` | `resultados/reacciones/<caso>.csv`, 19 archivos, y `resumen.csv`, con 23 filas. |
| `recesion` | `resultados/recesion/<caso>.csv`, 20 archivos, y `resumen.csv`, con 26 filas. |
| `circulacion` | `resultados/circulacion/<caso>.csv`, 9 archivos, y `resumen.csv`, con 13 filas. |
| `igualdad` | `resultados/igualdad/resumen.csv`: 2 corridas, 8 períodos de cada una. |
| `parametros` | `resultados/parametros_de_los_casos.csv`: la receta de cada corrida. No corre nada. |
| `tablas` | `tablas_de_apoyo/tabla_<n>_<nombre>.csv` y `.md`: ocho tablas. |

Los CSV con el nombre de un caso y las dos trayectorias tienen la corrida completa: una fila
por período desde el 0 (el estado de partida) y 33 columnas, el período `t` y las 32 variables
del modelo. Qué es cada variable y en qué unidad está figura al comienzo de `motor.py`. De las
demás corridas queda sólo lo que dice el resumen de su paso.

Al terminar, el programa escribe `MANIFIESTO.json`, que no tiene fechas ni tiempos, y
`registro/replica_salida.txt`, que sí los tiene.

Formato de los números:
- En los CSV, cada número tiene la precisión completa: la representación más corta que
  devuelve el mismo valor, con al menos seis decimales.
- En los Markdown van seis decimales; los enteros, sin decimales.
- En los Markdown van en notación científica, con tres decimales, las columnas de error y
  todo número distinto de cero menor que 1e-4 en valor absoluto.

## Los casos

Cada corrida arranca del último período de otra, con todas sus variables y con los parámetros
que regían al final. Los períodos 1 a 50 siguen así; lo que cambia rige desde el período 51,
salvo que se diga otra cosa. La corrida sigue hasta el reposo, el colapso o el tope de
200 000 períodos.

Los nombres valen dentro de cada paso. `B1` a `B5` están en `casos` y en `reacciones`; `C1` a
`C4`, en `casos` y en `circulacion`; `D4` y `D8`, en `casos` y en `recesion`. Son corridas
distintas: en `parametros_de_los_casos.csv` cada una figura con su paso.

«Usuaria» es la provincia que contrata en pesos y «emisora» la que tiene moneda propia.

### Estados de partida

La última columna es el nombre de la corrida en `parametros_de_los_casos.csv`. P0, P1 y P2 son
casos y tienen su CSV. Los demás no se guardan.

| Estado | Qué es | Corrida |
|---|---|---|
| `P0` | Sin provincia, con gl = 30 y salario rígido. Es el reposo de B1. | `casos/B1` |
| `P1` | Emisora con obligación fija, Tbar = 60. Es el reposo de D1. | `casos/D1` |
| `P2` | Emisora con obligación proporcional, thetaP = 0.4. Es el reposo de D9. | `casos/D9` |
| `P3` | Como P1, con participación «descuento». | `casos/P3` |
| `P4` | Como P1, con salario flexible: parte del reposo de B2. | `casos/P4` |
| `PU` | Usuaria con tau = 0.25 y x = 1, desde P0: contrata a todo el pool. | `recesion/PU` |
| `P1a` | Como P1, con Tbar = 55. | `recesion/P1a` |
| `P1b` | Como P1, con Tbar = 70. | `recesion/P1b` |
| `P1c` | Como P1, con phiM = 0.0003. | `recesion/P1c` |
| `P1d` | Como P1, con phiM = 0.003. | `recesion/P1d` |
| `C2 con Tbar=45` | Como C2 de `circulacion`, con Tbar = 45. | `circulacion/C2 con Tbar=45` |

### `casos`

| Caso | Qué es |
|---|---|
| `base` | Estado base: parámetros de referencia con gl = 50, desde el estado inicial. |
| `B1` | Desde el estado base, gl = 30 y phi_mas = 0 (salario rígido). |
| `B2` | Desde el estado base, gl = 30 (salario flexible, phi_mas = 0.001). |
| `B3` | Desde el estado base, gl = 30 y phi_mas = 0.0001. |
| `B4` | Desde el estado base, gl = 30, pg = 8 y phi_mas = 0. |
| `B5` | Desde el estado base, gl = 30, pg = 6 y phi_mas = 0. |
| `C1` | Desde el reposo de B1, usuaria con tau = 0.05 y x = 0. |
| `C2` | Desde el reposo de B1, usuaria con tau = 0.05 y x = 1. |
| `C3` | Desde el reposo de B1, usuaria con tau = 0.10 y x = 0. |
| `C4` | Desde el reposo de B1, usuaria con tau = 0.10 y x = 1. |
| `D1` | Desde el reposo de B1, emisora con Tbar = 60 y n = 0. |
| `D2` | Como D1, con rho_inicial = 0.5. |
| `D3` | Desde el reposo de B1, emisora con Tbar = 40 y n = 0. |
| `D4` | Como D3, con participación «descuento». |
| `D5` | Desde el reposo de B1, emisora con thetaP = 4/15 y n = 0. |
| `D6` | Desde el reposo de B1, emisora con Tbar = 60 y n = 1. |
| `D7` | Desde el reposo de B1, emisora con Tbar = 100 y n = 1. |
| `D8` | Desde el reposo de B1, emisora con thetaP = 0.4 y n = 1. |
| `D9` | Desde el reposo de B1, emisora con thetaP = 0.4 y n = 0. |
| `G1` | Desde el reposo de D1, gl = 26. |
| `G2` | Desde el reposo de D9, gl = 26. |
| `G3` | Desde P3, gl = 26. |
| `G4` | Desde P4, gl = 26. |
| `G5` | Desde el reposo de D1, pg y pf divididos por 1.2 en el período 51 (ver abajo). |
| `G6` | Desde el reposo de D1, gl = 34. |
| `G7` | Desde el reposo de D6, gl = 26. |
| `G8` | Desde el reposo de D8, gl = 26. |
| `reversion` | Desde el reposo de D1, gl = 26 desde el período 51 y otra vez gl = 30 desde el 351. |

G5 se calcula en dos tramos. El primero va del período 1 al 50. El segundo arranca del
período 50 con pf dividido por 1.2 y lleva pg = 7/1.2 desde el 51. En el archivo, el período
50 queda tal como salió del primer tramo.

### `emision`

La emisora entrega además GX por período sin contratar horas.

| Caso | Qué es |
|---|---|
| `X1` | Desde P1, GX = 5. |
| `X2` | Desde P1, GX = 15. |
| `X3` | Desde P3, GX = 15. |
| `X4` | Desde P2, GX = 5. |
| `X5` | Desde P2, GX = 15. |
| `X6` | Desde P3, GX = 65. |

### `barridos`

Cuatro barridos, cada uno con varios diseños. En `barridos.csv` cada fila es una corrida: un
barrido, un diseño y un valor del parámetro.

| Barrido | Qué cambia en el período 51 | Diseños |
|---|---|---|
| `A` | Desde P0 se prende la emisora. La obligación es j/20 de lo que cuesta contratar a todo el pool: Tbar = 2.5·j o thetaP = j/60. | FT, FD, PR |
| `B` | GX, de 2.5 a 20. | FT, FD, PR |
| `C` | gl, de 22 a 38. | FT, FD, PR, FL |
| `D` | Desde P0 se prende la emisora con n = 1: Tbar de 55 a 120 (NF) o thetaP de 0.1 a 0.6 (NP). | NF, NP |

| Diseño | Qué es | De dónde parten B y C |
|---|---|---|
| `FT` | Obligación fija; se ofrece todo el pool. | P1 |
| `FD` | Obligación fija; participación «descuento». | P3 |
| `PR` | Obligación proporcional. | P2 |
| `FL` | Como FT, con salario flexible. | P4 |
| `NF` | Como FT, con n = 1. | — |
| `NP` | Como PR, con n = 1. | — |

No están los puntos en que la obligación es exactamente igual a lo que entrega la provincia
(j = 20, GX = 10 y gl = 28). De la igualdad se ocupa el paso `igualdad`.

| Trayectoria | Qué es |
|---|---|
| `trayectoria_phiM_0.01` | Como D6, con phiM = 0.01 desde el período 1. Son 1050 períodos, llegue o no al reposo. |
| `trayectoria_phiM_0.03` | Lo mismo, con phiM = 0.03. |

### `reacciones`

Tres cosas que la provincia puede agregar al programa: que la obligación siga al pool
(`regla_m`), un tope de horas (`cupo`) y que el programa sea un piso del salario en pesos
(`piso`).

| Caso | Qué es |
|---|---|
| `R1a` | Desde P1, gl = 26 y regla_m = 0.2. |
| `R1b` | Como R1a, con regla_m recién desde el período 61. |
| `R1c` | Como R1a, con regla_m recién desde el período 76. |
| `R1d` | Como R1a, con regla_m recién desde el período 101. |
| `R2a` | Desde P1, gl = 26 y cupo = 50. |
| `R2b` | Desde P1, gl = 26 y cupo = 55. |
| `R3a` | Desde P2, gl = 26 y regla_m = 0.2. |
| `R3b` | Como R3a, con regla_m recién desde el período 101. |
| `B1` | Desde P4, piso = 1 desde el período 1; gl = 26. |
| `B2` | Desde P1, piso = 1 y phi_mas = 0.001 desde el período 1; gl = 26. |
| `B3` | Como B2, desde P3. |
| `B4` | Como B2, desde P2. |
| `B5` | Como B2, con gl = 29. |
| `B6` | Como B2, con regla_m = 0.2 desde el período 51. |
| `B7` | Como B2, con cupo = 50 desde el período 51. |
| `B8` | Desde P1, phi_mas = 0.001 desde el período 1 y piso = 0. En el 51 no cambia nada. |
| `N1` | Desde P0, emisora con Tbar = 60, n = 1 y cupo = 10. |
| `N2` | Como N1, con cupo = 30. |
| `N3` | Como N1, con cupo = 50. |
| `B2a` | Como B2, con phi_mas = 0.0003. Está sólo en el resumen. |
| `B2b` | Como B2, con phi_mas = 0.003. Está sólo en el resumen. |
| `B2c` | Como B2, con phiM = 0.0003. Está sólo en el resumen. |
| `B2d` | Como B2, con phiM = 0.003. Está sólo en el resumen. |

### `recesion`

gl baja a 26 en el período 51, sigue así n períodos y vuelve a 30 en el período 51 + n.

| Caso | Qué es |
|---|---|
| `S4` | Desde P0, sin provincia, con n = 4. |
| `S8` | Desde P0, sin provincia, con n = 8. |
| `S12` | Desde P0, sin provincia, con n = 12. |
| `S20` | Desde P0, sin provincia, con n = 20. |
| `U4` | Desde PU, con n = 4. |
| `U8` | Desde PU, con n = 8. |
| `U12` | Desde PU, con n = 12. |
| `U20` | Desde PU, con n = 20. |
| `M4` | Desde P1, con n = 4. |
| `M8` | Desde P1, con n = 8. |
| `M12` | Desde P1, con n = 12. |
| `M20` | Desde P1, con n = 20. |
| `D4` | Desde P3, con n = 4. |
| `D8` | Desde P3, con n = 8. |
| `D12` | Desde P3, con n = 12. |
| `D20` | Desde P3, con n = 20. |
| `V55-12` | Desde P1a, con n = 12. Está sólo en el resumen. |
| `V55-20` | Desde P1a, con n = 20. Está sólo en el resumen. |
| `V70-12` | Desde P1b, con n = 12. |
| `V70-20` | Desde P1b, con n = 20. |
| `L12` | Desde P1c, con n = 12. Está sólo en el resumen. |
| `R12` | Desde P1d, con n = 12. Está sólo en el resumen. |
| `G12` | Desde P1, con regla_m = 0.2 desde el período 51 y n = 12. |
| `G20` | Desde P1, con regla_m = 0.2 desde el período 51 y n = 20. |
| `F12` | Como U12, con un fondo sumado a la caja del estado de partida. Está sólo en el resumen. |
| `F20` | Como U20, con un fondo sumado a la caja del estado de partida. Está sólo en el resumen. |

El fondo de F12 y F20 es el menor con el que U queda por debajo de 1e-6 en los períodos 51 a
450. Sale de una búsqueda: cincuenta pasos de bisección entre cero y cuatro períodos de
recaudación, con corridas de 450 períodos.

### `circulacion`

Con circ > 0, los dueños de la moneda provincial gastan una parte de la que ofrecen en
reventa en contratar horas del pool, al salario del programa.

| Caso | Qué es |
|---|---|
| `C1` | Como D1 de `casos`, con circ = 0.10. |
| `C2` | Como D1 de `casos`, con circ = 0.25. |
| `C3` | Como D4 de `casos`, con circ = 0.10. |
| `C4` | Como D4 de `casos`, con circ = 0.25. |
| `C5` | Desde el reposo de C1, gl = 26. |
| `C6` | Desde el reposo de C2, gl = 26. |
| `C7` | Desde el reposo de C2, gl = 26 en los períodos 51 a 62; después, 30. |
| `C8` | Desde `C2 con Tbar=45`, circ = 0 en los períodos 51 a 62; después, 0.25. |
| `C9` | Desde `C2 con Tbar=45`, gl = 26 y circ = 0 en los períodos 51 a 62; después, 30 y 0.25. |

El resumen trae además, para comparar, cuatro corridas sin circulación: D1, D4 y G1 de `casos`
y M12 de `recesion`. Sus CSV están en las carpetas de esos dos pasos.

### `igualdad`

La obligación es exactamente igual a lo que cuesta contratar a todo el pool. Las dos corridas
siguen hasta el período 20 050, sin regla de reposo.

| Caso | Qué es |
|---|---|
| `I1` | Desde P0, emisora con Tbar = 50 y rho_inicial = 1. |
| `I2` | Lo mismo, con rho_inicial = 0.5. |

## Robustez y estabilidad

`resultados/robustez_resumen.csv` tiene 168 corridas. La columna `bloque` dice a qué parte
pertenece cada una:

| Parte | Corridas | Qué cambia respecto de los parámetros de referencia |
|---|---|---|
| referencia | 11 | Nada: B1, B2, C1, C2, D1, D2, D3, D4, D5, D6 y D8, como en `casos`. |
| A | 64 | k = 0.35 y 0.95, phi = 0.0005 y 0.002 (diez casos); kM = 0.35 y 0.95, phiM = 0.0005 y 0.002 (seis casos con emisora). |
| B-1 | 20 | phiM = 0.0001, 0.0003, 0.003 y 0.01 en D2, D4, D5, D6 y D8. |
| B-2 | 10 | phi = 0.0001, 0.01 y 0.1, y k = 0.1 y 1, en B1 y B2. |
| B-3 | 10 | phiM = 0.03 y 0.1 en D2, D4, D5, D6 y D8. |
| C | 20 | Largo del período, m = 2 y 4: a, gl (el del estado base y el de la corrida), Tbar, k y kM divididos por m, en los diez casos de A. |
| D-1 | 10 | rho_inicial = 0.2 y 1e-6 en D1; 0.5 y 0.2 en D4, D5, D6 y D8. |
| D-2 | 1 | La reversión. |
| E-1 | 12 | pgM = 2 y 0.25, con Tbar dividido por pgM, en los seis casos con emisora. |
| E-2 | 10 | Otro juego de parámetros: theta = 0.25, pg = 5, a = 120, k = 0.5, gl = 36 en el estado base y 18 después, kM = 0.5. |

Los diez casos de A son los once de referencia menos D2. Los seis casos con emisora son D1,
D3, D4, D5, D6 y D8.

`resultados/estabilidad_resumen.csv` tiene 16 corridas con emisora.
- Todas siguen la misma receta: el reposo de B1 con los parámetros de la corrida, 50
  períodos sin provincia y la emisora desde el período 51.
- Con m = 4 se dividen por 4 a, gl (el del estado base y el de la corrida), Tbar, k y kM.
  phiM no se divide.

| Parte | Corridas | Qué es |
|---|---|---|
| S-1 | 8 | D6 con phiM = 0.01, 0.015, 0.02 y 0.03, con m = 1 y con m = 4. |
| S-2 | 6 | D2, D5 y D8 con phiM = 0.03 y 0.1, con m = 4. |
| S-3 | 1 | D6 con phiM = 0.03 y rho_inicial = 0.17. |
| S-4 | 1 | D7 con phiM = 0.03. |

## Las columnas de los resúmenes

`ultimo_periodo` es el período en que termina la corrida, y los períodos contados (`contados`,
`contados_desde_51`, `periodos_contados`) son los que van desde el 51. Las columnas que llevan
el nombre de una variable, solo o con `_ultimo`, traen su valor en el último período; con
`_50`, en el período 50, el último antes del cambio.

### El tipo de cambio: `e` y `e_neto`

- `e` es el tipo de cambio del modelo, pfM/pf: pesos por unidad de moneda provincial, sin
  descontar impuestos. Es la columna `e` de todas las corridas y la que usa el motor.
- `e_neto` es el mismo tipo de cambio después del impuesto nacional. El ingreso en pesos lo
  paga; con n = 0, el ingreso en moneda provincial no. Por eso, con n = 0,
  `e_neto` = (1 − theta)·`e`. Con n = 1 lo pagan los dos y `e_neto` = `e`.
- El motor no lo calcula: está sólo en los resúmenes de `recesion` y de `circulacion`, donde
  n = 0 en todas las corridas.

### `robustez_resumen.csv` y `estabilidad_resumen.csv`

- `bloque`, `variante`, `caso` y `m`: qué corrida es.
- Los parámetros de la corrida. `phi` es el valor de phi_menos y, con salario flexible, el de
  phi_mas; `gl_base` es el gl del estado base.
- `termina`: reposo, colapso, sin reposo, error o fuera del dominio.
- `ultimo_periodo` y `contados`. En D-2, `contados` va desde el período 351.
- Las 32 variables del último período.
- `error_formula` y `variable_error`: el mayor error contra la fórmula del reposo y en qué
  variable.
- `periodos_piso` y `racha_piso`: los períodos con rho en el piso y la racha más larga.
- `rho_min`, `rho_max`, `V_min` y `t_V_min`, desde el período 51.
- `detalle`: lo que no entra en las otras columnas.

La estabilidad tiene nueve columnas más. Se llenan sólo en las corridas que llegan al tope sin
reposo:
- `rho_medio_5000`: la media de rho en los últimos 5000 períodos.
- `amplitud_rho_5000` y `amplitud_E_5000`: el máximo menos el mínimo de rho y de E en los
  últimos 5000 períodos.
- `amplitud_rho_tramo_1` a `_5`: el máximo menos el mínimo de rho en los períodos 51 a
  40 000, 40 001 a 80 000, 80 001 a 120 000, 120 001 a 160 000 y 160 001 a 200 000.
- `periodos_por_vuelta`: en los últimos 5000 períodos, un máximo es un período t con
  rho(t−1) < rho(t) ≥ rho(t+1). El dato es (último máximo − primer máximo) / (cantidad de
  máximos − 1).

### `barridos/barridos.csv`

- `barrido`, `diseno`, `parametro` y `valor`: qué corrida es. `z`, sólo en el barrido A, es
  j/20.
- `termina`, `ultimo_periodo` y `contados`.
- Las 32 variables del último período.
- `primer_periodo_piso` y `crecimiento_VM`, sólo en los colapsos: el primer período con rho en
  el piso y cuánto creció VM en el último.
- `periodos_en_piso` y `rho_min`: los períodos con rho en el piso y el menor rho, desde el 51.
- `V_min` y `DfDg_min`: el menor V, desde el período 0, y el menor Df + Dg, desde el 1.
- `e_50` y `cambio_e_pct`, sólo en B y C: `e` en el período 50 y cuánto cambia hasta el
  último, en porcentaje.
- `error_formula` y `variable_error`: el mayor error contra la fórmula del reposo y en qué
  variable. Vacías en los colapsos.

### `reacciones/resumen.csv`

- `caso`, `parte_de`, `desde_el_periodo_1` y `desde_el_periodo_51`: qué corrida es, de qué
  estado parte y qué cambia desde cada período.
- `termina`, `ultimo_periodo` y `contados_desde_51`.
- `<variable>_50` y `<variable>_ultimo`. `U_menos_HU` es U − HU: las horas del pool que no
  contrata el programa.
- `cambio_pf_pct` y `cambio_e_pct`: cuánto cambian pf y e entre el período 50 y el último, en
  porcentaje. El de e va vacío si en el período 50 no había emisora.
- `rho_min_desde_51` y `periodo_rho_min`: el menor rho y el primer período en que ocurre.
- `periodos_rho_menor_0.99` y `ultimo_periodo_rho_menor_0.99`: cuántos períodos, desde el 51,
  tienen rho por debajo de 0.99, y cuál es el último (vacío si no hay ninguno).

### `recesion/resumen.csv`

- `caso`, `parte_de` y `n`: qué corrida es, de qué estado parte y cuánto dura la recesión.
- `termina`, `ultimo_periodo` y `periodos_contados`.
- `<variable>_50` y `<variable>_ultimo`. `U_menos_HU` es U − HU: las horas sin empleo. `p_DP`
  es p·DP: las horas que contrata la usuaria. `MODELO.md` las escribe p^f·D^P: en estas
  corridas p y pf difieren en menos de 1e-9, y las dos cuentas, en menos de 1e-8.
- Los máximos y los mínimos desde el período 51, con el primer período en que ocurren.
  `pool_max` es el mayor U + p·DP, o sea el pool antes de que contrate la usuaria.
  `sin_empleo_max` es el mayor U − HU.
- `exceso_sin_empleo`: la suma, desde el período 51, de U − HU menos su valor en el período
  50.
- `periodos_rho_menor_0.99`: cuántos períodos, desde el 51, tienen rho por debajo de 0.99.
  `ultimo_rho_menor_0.99_contado` es el último de ellos, contado desde el 51; 0 si no hay.
- `periodos_SuM_mayor_1e-7`: en cuántos períodos quedó sin vender moneda ofrecida en reventa.
- `fondo_en_periodos_de_recaudacion` y `fondo_en_pesos`: el fondo de F12 y F20. `TP_de_PU` es
  la recaudación por período en PU; `B_periodo_450` y `B_min_51_a_450`, la caja en el período
  450 y la menor desde el 51.

Si no hay emisora, van vacías las seis columnas que miden rho, e_neto y SuM desde el período
51. En F12 y F20 van sólo las cinco últimas, además de las que dicen qué corrida es y cómo
termina.

### `circulacion/resumen.csv`

- `caso`, `se_compara_con`, `parte_de` y `desde_el_51`: qué corrida es, con cuál sin
  circulación se compara, de dónde parte y qué cambia.
- `Tbar`, `participacion` y `circ`: los valores que rigen al final.
- `termina`, `ultimo_periodo` y `periodos_contados`.
- `U`, `HU`, `HC`, `sin_empleo`, `HD`, `rho`, `e`, `e_neto` y `VM`, en el último período. `HC`
  son las horas del pool que contratan los dueños de la moneda provincial, F(rho)·U − HU, con
  F = 1 si la participación es «todos» y F = min(1, rho) si es «descuento». `sin_empleo` es
  U − HU − HC.
- `rho_min`, `periodo_rho_min`, `periodos_rho_menor_0.99`, `sin_empleo_max` y `VM_max`: desde
  el período 51.

### `igualdad/resumen.csv`

- `corrida`, `rho_inicial` y `periodo`.
- `rho`, `e`, `U`, `HU`, `HD`, `DM`, `VM` y `SuM`, en ese período. El 50 es el último sin
  provincia.

### `parametros_de_los_casos.csv`

La receta de cada corrida de `casos`, `emision`, `reacciones`, `recesion`, `circulacion` e
`igualdad`, de las dos trayectorias de `barridos` y de los estados de partida. Las corridas de
`robustez` y `estabilidad` ya llevan sus parámetros en el resumen, y las de `barridos.csv`, el
que cambia.

Hay una fila por tramo: un tramo empieza en el período desde el que rige un juego de
parámetros.
- `paso` y `corrida`.
- `archivo`: dónde queda. Es su CSV, o el resumen si no tiene uno propio; vacío si no se
  guarda.
- `parte_de`: «estado inicial», o la corrida de cuyo último período arranca, escrita
  `paso/corrida`.
- `hasta`: «corte» si sigue hasta el reposo, el colapso o el tope; si no, el período en que
  termina.
- `desde_el_periodo`: el primer período del tramo.
- Los 24 parámetros, con el valor que recibe el motor en ese tramo. `None` es «sin dar».
- `ademas`: lo que la corrida cambia y no es un parámetro. Vacía en casi todas.

## Las tablas de apoyo

| Tabla | Qué trae |
|---|---|
| 1 | La línea de base: el estado base y B1 a B5. |
| 2 | La provincia usuaria: C1 a C4 de `casos`. |
| 3 | La provincia emisora sin impuesto nacional: D1 a D5 y D9. |
| 4 | El impuesto nacional: D6, D7 y D8, al lado de D1 y D9. |
| 5 | Los choques: G1 a G8. |
| 6 | La robustez: cómo termina cada corrida, por parte. |
| 7 | La estabilidad: las 16 corridas. |
| 8 | Las fórmulas del reposo contra la simulación, variable por variable, en los casos de las tablas 1 a 5. |

El CSV tiene la precisión completa. El Markdown tiene los mismos números, redondeados, y una
nota que explica las columnas.

## Criterios

- **Reposo.** En cada una de las 32 variables, el cambio de un período al siguiente,
  dividido por max(|x|, 1), es menor que 1e-11; x es el valor del primero de los dos
  períodos. En pfM, rho y e se usa el cambio relativo a ese valor, y dos valores iguales
  cuentan como quietos. La corrida termina en el primer período que lo cumple. El reposo se
  busca desde el último cambio de parámetros, y ese período ya puede cumplirlo: el 51 en casi
  todas, el 1 en el estado base, el 351 en la reversión, el 51 + n en `recesion` y el 63 en
  C7, C8 y C9 de `circulacion`. En `reacciones` se busca siempre desde el 51.
- **Colapso.** El motor corta la corrida cuando rho pasa 1000 períodos seguidos en el piso
  (pfM = 1e-12·pgM).
  - En `robustez`, `estabilidad` y las tablas de apoyo cuenta como colapso si VM crece en
    todos los períodos de esa racha. Si no crece, se anota «sobrante en absorción».
  - En `circulacion`, si VM crece en el último período y es mayor que al empezar la racha.
  - En los demás resúmenes, «colapso» es ese corte. En `barridos.csv`, `crecimiento_VM` dice
    cuánto crece VM.
  - Un reposo con rho en el piso no es un colapso. En `circulacion` figura como «reposo con
    la moneda en el piso».
- **Dominio.** Con n = 1 tiene que cumplirse V ≥ 0 y Df + Dg > 0 en todos los períodos. En
  `robustez` y `estabilidad`, la corrida que no lo cumple se reconoce por la columna
  `termina`, que dice «fuera del dominio». En `barridos.csv` se ve en `V_min` y `DfDg_min`.
- **Tope.** 200 000 períodos por corrida. Tienen un largo fijo, sin regla de reposo, las dos
  trayectorias de `barridos` (1050 períodos), F12 y F20 (450) e I1 e I2 (20 050).
- **Error contra la fórmula.** En `robustez`, `estabilidad` y las tablas de apoyo es el error
  relativo; es absoluto donde la fórmula da cero o dice «menor que 1e-4». En `barridos` es
  relativo en los precios y los cocientes (pf, rho y e), y |x − fórmula| / max(|fórmula|, 1)
  en las horas, los saldos y los flujos.

## Parámetros de referencia

Los nombres son los de `motor.py`. Son los valores de `parametros_levey()`: las corridas usan
estos, salvo lo que dice cada una. gl vale 50 en el estado base y 30 en las demás, salvo donde
se dice otra cosa.

| Parámetro | Valor | Qué es |
|---|---|---|
| `theta` | 0.2 | Parte del ingreso en pesos que cobra la Nación como impuesto. |
| `pg` | 7 | Precio del peso que fija la Nación: horas de trabajo por peso. |
| `a` | 200 | Horas que se ofrecen por período. |
| `k` | 0.7 | Parte de sus pesos que el sector privado gasta por período. |
| `gl` | None | Límite del gasto nacional, en horas por período. None: sin límite. |
| `phi_menos` | 0.001 | Velocidad con que baja pf, o sea con que sube el salario privado. |
| `phi_mas` | 0.001 | Velocidad con que sube pf, o sea con que baja el salario privado. Con 0, el salario es rígido a la baja. |
| `tau` | 0 | Parte del ingreso en pesos que cobra la provincia usuaria. |
| `x` | 0 | 0 si la Nación grava lo que paga la usuaria; 1 si no lo grava. |
| `pgM` | 1 | Precio de la moneda provincial que fija la emisora: horas de trabajo por unidad. |
| `kM` | 0.7 | Parte de la moneda provincial en circulación que sus dueños ofrecen en reventa por período. |
| `phiM` | 0.001 | Velocidad con que se ajusta el precio de reventa de la moneda provincial. |
| `Tbar` | None | Obligación fija, en moneda provincial por período. None: la obligación es proporcional. |
| `thetaP` | None | Obligación proporcional: parte del ingreso en pesos. None: la obligación es fija. |
| `participacion` | todos | «todos» si se ofrece al programa todo el pool; «descuento» si se ofrece la parte min(1, rho). |
| `n` | 0 | 0 si la Nación no grava el ingreso en moneda provincial; 1 si lo grava. |
| `rho_inicial` | 1 | rho del período en que se prende la emisora. |
| `GX` | 0 | Moneda que la emisora entrega por período sin contratar horas. |
| `cupo` | None | Tope de horas del programa por período. None: sin tope. |
| `regla_m` | None | Margen de la obligación sobre el pool del período anterior. None: la obligación no sigue al pool. |
| `piso` | 0 | 1 si el programa es un piso del salario en pesos; 0 si no. |
| `provincia_usuaria` | False | True si la provincia usuaria está prendida. |
| `provincia_emisora` | False | True si la provincia emisora está prendida. Hay que darle una sola obligación, Tbar o thetaP. |
| `circ` | 0 | Parte de la moneda ofrecida en reventa que se gasta en contratar horas del pool, al salario del programa. |

El estado inicial tiene todo en cero salvo pf = 3 y Df = Dg = 1.

## De las corridas al artículo

Tres programas van de los resultados a lo que el artículo publica, y un cuarto arma una de
las tablas de `pba/` desde su origen. Ninguno corre el modelo.

- `cifras_del_articulo.py` lee `resultados/` e imprime, para cada cifra que el artículo da de
  las simulaciones, qué dice el artículo, el valor que sale del paquete y de qué archivo sale.
  Rehace también el cuadro 1. Se corre después de `replica.py`:

      python -B -X utf8 cifras_del_articulo.py

- `pba/calculos_pba.py` rehace las cifras de la sección 4 del artículo y el cuadro 2, con los
  datos de la carpeta `pba/`. No usa `resultados/`. Los datos y sus fuentes están en
  `pba/LEEME_pba.md`.

      python -B -X utf8 pba/calculos_pba.py

- `pba/serie_desde_microdatos.py` arma `pba/serie_trimestral.csv` con los microdatos de la
  Encuesta Permanente de Hogares, que distribuye el INDEC y no están en el paquete, y la
  compara con la del paquete. No hace falta para rehacer las cifras: es para quien quiera
  llegar hasta el origen de la serie.

      python -B -X utf8 pba/serie_desde_microdatos.py carpeta_con_los_microdatos

- `figuras.py` dibuja las seis figuras con `resultados/` y `pba/`, y las escribe en `figuras/`
  o en la carpeta que se le indique. Las de `figuras/` son las del artículo. Con matplotlib
  3.11.2 salieron con los mismos píxeles en tres entornos: en Linux con Python 3.13 y con
  Python 3.14, las dos veces con Pillow 13.0.0, y en Windows 11 con Python 3.12 y Pillow
  12.3.0; el archivo PNG puede no ser igual byte a byte. Con otras versiones, o con un
  matplotlib que no sea el que se distribuye en PyPI, pueden cambiar algunos píxeles, sobre
  todo en las letras.

      python -B -X utf8 figuras.py otra_carpeta

## Cómo comprobar el resultado

**En la misma computadora**
1. Copie `LEEME.md`, `motor.py` y `replica.py` a otra carpeta.
2. Corra ahí `python -B -X utf8 replica.py`.
3. Compare los dos `MANIFIESTO.json`: tienen que ser iguales, con las mismas huellas
   SHA-256 de cada archivo de `resultados/` y de `tablas_de_apoyo/`.

Las huellas de `motor.py` y de `replica.py` tienen que ser las que figuran en `motor_sha256` y
en `replica_sha256`. Una huella se puede calcular con Python:

    python -c "import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" motor.py

**En otra computadora**

Las huellas pueden cambiar, porque los últimos decimales dependen del sistema. Ahí se
comparan los valores, con `compara.py`:

    python -B -X utf8 compara.py otra_carpeta

`otra_carpeta` es la copia en la que se corrió `replica.py`. El programa dice si las dos
corridas coinciden y cuánto difieren. Qué esperar:
- en las corridas que terminan, diferencias en los últimos decimales y el mismo modo de
  terminar;
- un período de reposo puede cambiar en uno, porque el período en que se cumple el criterio
  depende del último decimal;
- en las corridas que no llegan al reposo coinciden las amplitudes, no el último valor. Son
  las de la tabla de apoyo 7 y las corridas «sin reposo» de la robustez. En ellas puede cambiar
  también el texto de `detalle`, que nombra la variable que más se mueve en el último período.
