"""
Motor del modelo: calcula, período a período, una economía con desempleo en la que hay dos
monedas, el peso y la de una provincia, la M.

Tiene tres partes:
- El bloque en pesos: el modelo de Levey (2025) con límite al gasto nacional y con un ajuste
  del salario privado que puede ser distinto cuando baja y cuando sube (6′).
- La provincia usuaria: cobra un impuesto en pesos y gasta esos pesos en contratar horas que
  quedaron sin comprador.
- La provincia emisora: exige una obligación en M y paga en M las horas de un programa de
  empleo, abierto a los que no encontraron comprador en pesos (el pool).
Se prende una provincia, la otra o ninguna; las dos a la vez, no.

MODELO.md: las ecuaciones del modelo, con estas mismas etiquetas.
Acá, cada línea que implementa una ecuación lleva su etiqueta en un comentario.

Qué se usa desde afuera:
- parametros_levey(**cambios): los parámetros de referencia, con los cambios que se den.
- simular(parametros, n_periodos, cambios, estado0, parar): corre una simulación y devuelve
  la trayectoria, una lista con el estado de cada período.
- guardar_csv(trayectoria, ruta): escribe la trayectoria en un CSV.
- avanzar(previo, par): calcula un solo período.
- validar_parametros(par), estado_inicial() y agregar_derivadas(estado, par): los tres pasos
  previos que hace simular(), por si hacen falta sueltos.
- NOMBRES_PARAMETROS, COLUMNAS_CSV y las cuatro listas VARIABLES_*: los nombres, en orden.

Uso mínimo:
    import motor
    par = motor.parametros_levey(gl=30.0)
    tray = motor.simular(par, 6000, cambios={3001: {"gl": 35.0}})
    motor.guardar_csv(tray, "corrida.csv")

La notación es la de Levey: p es el precio del dinero en horas, o sea cuántas horas hay que
entregar por una unidad de moneda. El salario es su inverso: wf = 1/pf y wg = 1/pg. Si p
sube, el salario baja.

Las variables, con su unidad. Son 32; con el período, t, hacen las 33 columnas del CSV.

  Bloque en pesos
    V       pesos en manos del sector privado, al cierre del período        pesos
    G       gasto nacional                                                  pesos por período
    T       impuesto nacional                                               pesos por período
    S       pesos que el sector privado ofrece a cambio de horas            pesos por período
    D       pesos que se piden a cambio de todas las horas ofrecidas        pesos por período
    Df      pesos que se consiguen trabajando para el sector privado        pesos por período
    Dg      pesos que se consiguen trabajando para la Nación                pesos por período
    Du      pesos que se piden y no se consiguen                            pesos por período
    DuBar   presión sobre pf cuando la Nación paga menos que los privados   pesos por período
    Su      pesos ofrecidos que no encuentran horas                         pesos por período
    pf      precio privado del peso                                         horas por peso
    p       precio medio del peso                                           horas por peso
    Y       ingreso en pesos                                                pesos por período
    U       horas sin comprador en pesos: el pool                           horas por período
    E       horas vendidas por pesos                                        horas por período
    wf      salario privado                                                 pesos por hora
    wg      salario que paga la Nación                                      pesos por hora
  Provincia usuaria
    DP      pesos que gasta la provincia contratando horas                  pesos por período
    TP      impuesto provincial                                             pesos por período
    B       caja de la provincia, al cierre del período                     pesos
  Provincia emisora
    VM      M en circulación, al cierre del período                         M
    pfM     precio de reventa de la M                                       horas por M
    rho     pfM/pgM: 1 si la M vale en la reventa lo mismo que trabajando   sin unidad
            para la provincia
    e       tipo de cambio, pfM/pf                                          pesos por M
    DM      M que se pide para pagar la obligación                          M por período
    DfM     M que los contribuyentes compran en la reventa                  M por período
    DgM     M que los contribuyentes consiguen trabajando para la provincia M por período
    SuM     M ofrecida en la reventa que no se vende                        M por período
    DuBarM  presión sobre pfM cuando comprar M cuesta menos horas que       M por período
            trabajar para la provincia
    GU      M que paga el programa                                          M por período
    HU      horas del pool que contrata el programa                         horas por período
    HD      horas que los contribuyentes trabajan para la provincia         horas por período

Los parámetros y sus unidades están junto a NOMBRES_PARAMETROS.

Sólo usa la biblioteca estándar.
"""

import csv
import math

# ---------------------------------------------------------------------------------------
# Nombres
# ---------------------------------------------------------------------------------------

# Las doce variables del bloque en pesos.
VARIABLES_ESTADO = ("V", "G", "T", "S", "D", "Df", "Dg", "Du", "DuBar", "Su", "pf", "p")

# Las cinco que se derivan de ellas: ingreso, horas sin comprador, horas vendidas y los dos
# salarios.
VARIABLES_DERIVADAS = ("Y", "U", "E", "wf", "wg")

# Las tres de la provincia usuaria: pesos que gasta (DP), impuesto provincial (TP) y caja al
# cierre del período (B). Con la provincia apagada valen cero.
VARIABLES_USUARIA = ("DP", "TP", "B")

# Las doce de la provincia emisora: M en circulación (VM), precio de reventa de la M (pfM),
# rho = pfM/pgM, tipo de cambio e = pfM/pf, demanda de M (DM), M comprada en la reventa (DfM)
# y conseguida trabajando para la provincia (DgM), M ofrecida y no vendida (SuM), presión de
# (M9′) (DuBarM), emisión al pool (GU), horas del programa (HU) y de trabajo directo (HD).
# Con la emisora apagada valen cero.
VARIABLES_EMISORA = ("VM", "pfM", "rho", "e", "DM", "DfM", "DgM", "SuM", "DuBarM", "GU",
                     "HU", "HD")

# Columnas del CSV: el período y las 32 variables.
COLUMNAS_CSV = (("t",) + VARIABLES_ESTADO + VARIABLES_DERIVADAS + VARIABLES_USUARIA
                + VARIABLES_EMISORA)

# Los 24 parámetros. Qué es cada uno y en qué unidad está:
#   Bloque en pesos
#     theta          parte del ingreso en pesos que cobra la Nación (sin unidad)
#     pg             precio del peso que fija la Nación (horas por peso)
#     a              horas que se ofrecen (horas por período)
#     k              parte de V que el sector privado gasta por período
#     gl             límite del gasto nacional (horas por período); None, sin límite
#     phi_menos      velocidad con que baja pf, o sea sube el salario privado (1/pesos)
#     phi_mas        velocidad con que sube pf, o sea baja el salario privado (1/pesos)
#   Provincia usuaria
#     tau            parte del ingreso en pesos que cobra la provincia (sin unidad)
#     x              0 si la Nación grava lo que paga la provincia; 1 si no lo grava
#   Provincia emisora
#     pgM            precio de la M que fija la provincia (horas por M)
#     kM             parte de V_M que sus dueños ofrecen en reventa por período
#     phiM           velocidad de ajuste de pfM (1/M)
#     Tbar           obligación fija (M por período); None, si es proporcional
#     thetaP         obligación proporcional: parte del ingreso en pesos; None, si es fija
#     participacion  "todos", si se ofrece todo el pool; "descuento", si se ofrece la parte
#                    min(1, rho)
#     n              0 si la Nación no grava el ingreso en M; 1 si lo grava
#     rho_inicial    rho del período en que se prende la provincia (sin unidad)
#     GX             M que la provincia entrega sin contratar horas (M por período)
#     cupo           tope de horas del programa (horas por período); None, sin tope
#     regla_m        margen de la obligación sobre el pool del período anterior (sin
#                    unidad); None, la obligación no sigue al pool
#     piso           1 si el programa es un piso del salario en pesos; 0 si no
#   Interruptores
#     provincia_usuaria, provincia_emisora    True, prendida; False, apagada
#   Y uno más de la provincia emisora
#     circ           parte de la M ofrecida en reventa (kM·VM) que se gasta en contratar
#                    horas del pool, al salario del programa (de 0 a menos de 1)
NOMBRES_PARAMETROS = ("theta", "pg", "a", "k", "gl", "phi_menos", "phi_mas", "tau", "x",
                      "pgM", "kM", "phiM", "Tbar", "thetaP", "participacion", "n",
                      "rho_inicial", "GX", "cupo", "regla_m", "piso",
                      "provincia_usuaria", "provincia_emisora")
NOMBRES_PARAMETROS += ("circ",)

# Con circ > 0, un ρ de hasta 1 + TOL_RHO_CIRC cuenta como 1 (es redondeo); si es mayor,
# ErrorDelMotor.
TOL_RHO_CIRC = 1e-12

# Error máximo admitido en V al resolver las simultáneas del período.
TOLERANCIA_V = 1e-12

# Tope de pasos de la bisección. Alcanza de sobra para llegar a dos números de punto
# flotante consecutivos desde cualquier intervalo inicial (hacen falta unos 55).
_MAX_BISECCIONES = 2200

# Tope de veces que se agranda al doble el intervalo inicial de la bisección (sólo hace
# falta con la emisora y n = 1; ver _resolver_V).
_MAX_AMPLIACIONES = 200

# Piso numérico de la M: pfM no baja de PISO_RHO·pgM, o sea rho no baja de 1e-12. Si rho
# está en el piso PERIODOS_COLAPSO períodos seguidos, la corrida termina: la M no tiene
# valor de reposo.
PISO_RHO = 1e-12
PERIODOS_COLAPSO = 1000
MENSAJE_COLAPSO = "la M no tiene valor de reposo"

MENSAJE_DOS_PROVINCIAS = (
    "Las dos provincias prendidas a la vez no son un caso del modelo. "
    "Prendé una sola: provincia_usuaria o provincia_emisora.")


class BloqueNoImplementado(NotImplementedError):
    """Para un bloque del modelo sin implementar. Este motor los tiene todos y no lo usa."""


class CombinacionNoValida(ValueError):
    """Combinación de parámetros que no es un caso del modelo: las dos provincias prendidas
    a la vez; GX distinto de cero con la emisora apagada o con n = 1; cupo distinto de None
    con la emisora apagada; regla_m distinto de None, o piso = 1, con la emisora apagada o
    con n = 1; circ mayor que cero con la emisora apagada, sin obligación fija, con n = 1, o
    junto con GX, cupo, regla_m o piso."""


class ErrorDelMotor(RuntimeError):
    """Problema numérico: una ecuación no está definida o la solución no se pudo encontrar."""


class Trayectoria(list):
    """
    Lo que devuelve simular(): una lista en la que trayectoria[t] es el estado del período
    t, con un atributo más, `colapso`. Vale None si la corrida no terminó por colapso de la
    M. Si terminó así, es un diccionario con el período del corte (periodo_corte), el primer
    período de la racha en el piso (inicio_racha), el primer período en el piso de toda la
    corrida (primer_periodo_piso), cuánto creció V_M en el último período (crecimiento_VM) y
    un mensaje (mensaje).
    """
    colapso = None


# ---------------------------------------------------------------------------------------
# Parámetros y estado inicial
# ---------------------------------------------------------------------------------------

def parametros_levey(**cambios):
    """
    Los parámetros de referencia. Los del bloque en pesos son los de Levey: theta = 0,2,
    pg = 7, a = 200, k = 0,7 y phi = 0,001 para las dos velocidades. Por defecto no hay
    límite de gasto (gl = None: la Nación contrata a todos, el ELR de Levey) y las dos
    provincias están apagadas.
    La provincia usuaria trae tau = 0 y x = 0: aunque se la prenda, no hace nada hasta que
    se le dé una alícuota.
    La provincia emisora trae pgM = 1, kM = 0,7, phiM = 0,001, participacion = "todos"
    (F = 1), n = 0 (la Nación no grava el ingreso en M), rho_inicial = 1 y ninguna
    obligación (Tbar = thetaP = None): para prenderla hay que dar una sola, Tbar o thetaP.
    Todo lo demás viene apagado: GX = 0 (ninguna emisión por fuera del programa),
    cupo = None (sin tope de horas), regla_m = None (la obligación no sigue al pool),
    piso = 0 (el programa no es un piso del salario en pesos) y circ = 0 (con la M ofrecida
    en reventa no se contratan horas).
    `cambios` reemplaza valores, por ejemplo parametros_levey(gl=30.0).
    """
    par = dict(theta=0.2, pg=7.0, a=200.0, k=0.7, gl=None,
               phi_menos=0.001, phi_mas=0.001, tau=0.0, x=0,
               pgM=1.0, kM=0.7, phiM=0.001, Tbar=None, thetaP=None,
               participacion="todos", n=0, rho_inicial=1.0, GX=0.0,
               cupo=None, regla_m=None, piso=0,
               provincia_usuaria=False, provincia_emisora=False)
    par["circ"] = 0.0
    desconocidos = sorted(n for n in cambios if n not in NOMBRES_PARAMETROS)
    if desconocidos:
        raise ValueError(f"Parámetros desconocidos: {desconocidos}. "
                         f"Los válidos son: {list(NOMBRES_PARAMETROS)}.")
    par.update(cambios)
    return par


def _es_numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def validar_parametros(par):
    """
    Revisa los parámetros antes de calcular nada. Una combinación que no es un caso del
    modelo da CombinacionNoValida (ver esa clase). Si falta o sobra un parámetro, o si un
    valor no permite hacer las cuentas, da ValueError.
    """
    faltan = [n for n in NOMBRES_PARAMETROS if n not in par]
    sobran = sorted(n for n in par if n not in NOMBRES_PARAMETROS)
    if faltan or sobran:
        raise ValueError(f"Parámetros mal dados. Faltan: {faltan}. "
                         f"Sobran (nombres desconocidos): {sobran}.")
    # Las dos provincias a la vez no son un caso del modelo.
    if par["provincia_usuaria"] and par["provincia_emisora"]:
        raise CombinacionNoValida(MENSAJE_DOS_PROVINCIAS)
    for n in ("theta", "pg", "a", "k", "phi_menos", "phi_mas", "tau"):
        if not _es_numero(par[n]):
            raise ValueError(f"El parámetro {n} tiene que ser un número finito; vino {par[n]!r}.")
    if par["gl"] is not None and not _es_numero(par["gl"]):
        raise ValueError(f"gl tiene que ser None (sin límite) o un número; vino {par['gl']!r}.")
    # Valores con los que las cuentas no están definidas.
    if par["pg"] <= 0:
        raise ValueError("pg tiene que ser positivo (se divide por pg).")
    if par["a"] <= 0:
        raise ValueError("a tiene que ser positivo (D = a/p).")
    if par["k"] < 0:
        raise ValueError("k no puede ser negativo.")
    if not 0 <= par["theta"] <= 1:
        raise ValueError("theta tiene que estar entre 0 y 1.")
    if par["phi_menos"] < 0 or par["phi_mas"] < 0:
        raise ValueError("phi_menos y phi_mas no pueden ser negativos.")
    if par["gl"] is not None and par["gl"] < 0:
        raise ValueError("gl no puede ser negativo.")
    # Provincia usuaria.
    if not 0 <= par["tau"] <= 1:
        raise ValueError("tau tiene que estar entre 0 y 1.")
    if isinstance(par["x"], bool) or par["x"] not in (0, 1):
        raise ValueError(f"x tiene que ser 0 (la Nación grava el ingreso del programa) o 1 "
                         f"(queda fuera de la base); vino {par['x']!r}.")
    # Provincia emisora.
    for nombre in ("pgM", "kM", "phiM", "rho_inicial", "GX"):
        if not _es_numero(par[nombre]):
            raise ValueError(f"El parámetro {nombre} tiene que ser un número finito; "
                             f"vino {par[nombre]!r}.")
    for nombre in ("Tbar", "thetaP"):
        if par[nombre] is not None and not _es_numero(par[nombre]):
            raise ValueError(f"{nombre} tiene que ser None (sin esa obligación) o un número; "
                             f"vino {par[nombre]!r}.")
    if par["pgM"] <= 0:
        raise ValueError("pgM tiene que ser positivo (se divide por pgM).")
    if par["kM"] < 0:
        raise ValueError("kM no puede ser negativo.")
    if par["phiM"] < 0:
        raise ValueError("phiM no puede ser negativo.")
    if par["rho_inicial"] <= 0:
        raise ValueError("rho_inicial tiene que ser positivo: pfM no puede arrancar en cero.")
    if par["GX"] < 0:
        raise ValueError("GX no puede ser negativo: es la M que la provincia entrega por "
                         "período por fuera del programa.")
    if par["Tbar"] is not None and par["Tbar"] < 0:
        raise ValueError("Tbar no puede ser negativo.")
    if par["thetaP"] is not None and not 0 <= par["thetaP"] <= 1:
        raise ValueError("thetaP tiene que estar entre 0 y 1.")
    if par["participacion"] not in ("todos", "descuento"):
        raise ValueError(f"participacion tiene que ser \"todos\" (F = 1) o \"descuento\" "
                         f"(F = min(1, rho)); vino {par['participacion']!r}.")
    if isinstance(par["n"], bool) or par["n"] not in (0, 1):
        raise ValueError(f"n tiene que ser 0 (la Nación no grava el ingreso en M) o 1 "
                         f"(lo grava); vino {par['n']!r}.")
    if par["provincia_emisora"] and (par["Tbar"] is None) == (par["thetaP"] is None):
        raise ValueError(f"Con la provincia emisora prendida hay que dar una sola forma de "
                         f"obligación: Tbar (fija, en M por período) o thetaP "
                         f"(proporcional al ingreso en pesos). Vino Tbar={par['Tbar']!r} y "
                         f"thetaP={par['thetaP']!r}.")
    # Cupo del programa, margen de la obligación sobre el pool y piso del salario.
    for nombre in ("cupo", "regla_m"):
        if par[nombre] is not None and not _es_numero(par[nombre]):
            raise ValueError(f"{nombre} tiene que ser None (apagado) o un número; vino "
                             f"{par[nombre]!r}.")
    if par["cupo"] is not None and par["cupo"] < 0:
        raise ValueError(f"cupo no puede ser negativo: es el tope de horas del programa por "
                         f"período. Vino {par['cupo']!r}.")
    if par["regla_m"] is not None and par["regla_m"] < 0:
        raise ValueError(f"regla_m no puede ser negativo: es el margen de la obligación sobre "
                         f"el pool. Vino {par['regla_m']!r}.")
    if isinstance(par["piso"], bool) or par["piso"] not in (0, 1):
        raise ValueError(f"piso tiene que ser 0 (apagado) o 1 (el programa como piso del "
                         f"salario en pesos); vino {par['piso']!r}.")
    # Emisión por fuera del programa: sólo con la emisora prendida y n = 0.
    if par["GX"] != 0 and not par["provincia_emisora"]:
        raise CombinacionNoValida(f"GX distinto de cero (vino {par['GX']!r}) con la provincia "
                                  f"emisora apagada no es un caso del modelo.")
    if par["GX"] != 0 and par["n"] == 1:
        raise CombinacionNoValida(f"GX distinto de cero (vino {par['GX']!r}) con n = 1 no es un "
                                  f"caso del modelo: sólo se define con n = 0.")
    # Cupo: sólo con la emisora prendida (con n = 0 o n = 1).
    if par["cupo"] is not None and not par["provincia_emisora"]:
        raise CombinacionNoValida(f"cupo distinto de None (vino {par['cupo']!r}) con la "
                                  f"provincia emisora apagada no es un caso del modelo.")
    # Obligación que sigue al pool y piso del salario: sólo con la emisora prendida y n = 0.
    # `fe` dice qué es cada parámetro.
    for nombre, prendido, fe in (("regla_m", par["regla_m"] is not None,
                                  "regla_m es el margen de la obligación sobre el pool"),
                                 ("piso", par["piso"] == 1,
                                  "piso = 1 hace del programa un piso del salario en pesos")):
        if prendido and not par["provincia_emisora"]:
            raise CombinacionNoValida(f"{nombre} = {par[nombre]!r} con la provincia emisora "
                                      f"apagada no es un caso del modelo ({fe}).")
        if prendido and par["n"] == 1:
            raise CombinacionNoValida(f"{nombre} = {par[nombre]!r} con n = 1 no es un caso del "
                                      f"modelo ({fe}): sólo se define con "
                                      f"n = 0.")
    # Horas contratadas con la M ofrecida en reventa: el valor de circ y las combinaciones en
    # que se define.
    if not _es_numero(par["circ"]):
        raise ValueError(f"circ tiene que ser un número finito; vino {par['circ']!r}.")
    if not 0 <= par["circ"] < 1:
        raise ValueError(f"circ tiene que ser 0 o más, y menos que 1: es la parte de k_M·V_M con "
                         f"la que se contratan horas del pool. Vino {par['circ']!r}.")
    if par["circ"] > 0:
        motivos = [texto for hay, texto in (
            (not par["provincia_emisora"], "la provincia emisora apagada"),
            (par["Tbar"] is None, "sin obligación fija (Tbar)"),
            (par["n"] != 0, f"n = {par['n']!r}"),
            (par["GX"] != 0, f"GX = {par['GX']!r}"),
            (par["cupo"] is not None, f"cupo = {par['cupo']!r}"),
            (par["regla_m"] is not None, f"regla_m = {par['regla_m']!r}"),
            (par["piso"] != 0, f"piso = {par['piso']!r}")) if hay]
        if motivos:
            raise CombinacionNoValida(f"circ = {par['circ']!r} no se define con "
                                      f"{'; '.join(motivos)}.")


def estado_inicial():
    """
    Estado inicial, el de Levey: todo en cero salvo pf = 3 y Df = Dg = 1. Trae las doce
    variables del bloque en pesos, las tres de la provincia usuaria (en cero: la caja arranca
    vacía) y las doce de la emisora (en cero: está apagada). simular() le agrega las cinco
    derivadas con los parámetros del período 0.
    """
    e = {v: 0.0 for v in VARIABLES_ESTADO + VARIABLES_USUARIA + VARIABLES_EMISORA}
    e["pf"] = 3.0
    e["Df"] = 1.0
    e["Dg"] = 1.0
    return e


def agregar_derivadas(estado, par):
    """Agrega al estado el ingreso, las horas sin comprador, las vendidas y los dos salarios."""
    # Y_t = D^f_t + D^g_t + D^P_t (ingreso en pesos). Sin provincia usuaria, D^P = 0.
    estado["Y"] = estado["Df"] + estado["Dg"] + estado["DP"]
    estado["U"] = estado["p"] * estado["Du"]       # U_t = p_t·D^u_t (horas sin comprador)
    estado["E"] = par["a"] - estado["U"]           # E_t = a − U_t (horas vendidas por pesos)
    estado["wf"] = 1.0 / estado["pf"]              # w_f = 1/p^f
    estado["wg"] = 1.0 / par["pg"]                 # w_g = 1/p^g
    return estado


# ---------------------------------------------------------------------------------------
# Un período
# ---------------------------------------------------------------------------------------

def _reparto(V, D, H, Gl, theta, k, prov, grava=None):
    """
    Dado V_t, las demás incógnitas simultáneas del período: S, Df, Dg, G, T, DP y TP.
    prov es None si la provincia usuaria está apagada; si no, (tau, x, B_{t−1}).
    grava es None salvo con la provincia emisora prendida y n = 1 (la Nación grava el
    ingreso en M); entonces es (p_t, e_t, F(ρ_t), p^g_M, cupo) y T sale de (10‴), con G^U de
    (Mc), o de (Mc′) si hay cupo.
    """
    S = k * V                                                          # (2)
    if Gl is None:          # sin límite de gasto: ELR nacional de Levey
        Df = H * min(D, S)                                             # (4)
        Dg = D - Df                                                    # (5)
    else:                   # con límite de gasto G^l
        Df = H * min(D, S) + (1.0 - H) * max(min(S, D - Gl), 0.0)      # (4′)
        Dg = H * max(min(D - S, Gl), 0.0) + (1.0 - H) * min(D, Gl)     # (5′)
    G = Dg                                                             # G_t = D^g_t
    if prov is None:        # provincia usuaria apagada: el bloque en pesos solo
        DP = TP = 0.0
        if grava is None:
            T = theta * (Df + Dg)                                      # (10)
        else:               # emisora con n = 1: la Nación grava el ingreso en M
            p, e, F, pgM, cupo = grava
            U = p * (D - (Df + Dg))                                    # U_t = p_t·D^u_t, con (8)
            if cupo is None:
                GU = F * U / pgM                                       # (Mc)
            else:           # con cupo, el mismo G^U_t de (Mc′)
                GU = min(F * U, cupo) / pgM                            # (Mc′)
            T = theta * (Df + Dg) + theta * e * GU                     # (10‴) con n = 1
    else:                   # provincia usuaria
        tau, x, B_ant = prov
        # Gasta la caja al cierre del período anterior, sólo en lo que quedó sin comprador.
        DP = min(B_ant, max(D - Df - Dg, 0.0))                         # (P1), con B_{t−1}
        TP = tau * (Df + Dg + DP)                                      # (P2)
        T = theta * (Df + Dg + (1.0 - x) * DP)                         # (10″)
    return S, Df, Dg, G, T, DP, TP


def _resolver_V(V_ant, D, H, Gl, theta, k, prov, grava=None):
    """
    Resuelve las simultáneas del período: busca la única raíz de
        f(V) = V − V_{t−1} − (G + D^P − T − T^P),
    con G, T, D^P y T^P sacados de V por (2), (4)/(4′), (5)/(5′), G = D^g, (10), (10″) o
    (10‴), (P1) y (P2). Es la (1″); con la provincia usuaria apagada D^P = T^P = 0 y es
    la (1).
    G + D^P − T − T^P no crece cuando S crece (su pendiente respecto de S es 0, −1,
    −(θ + τ) o −(1 + x·θ), según el tramo), así que f es continua y creciente con
    pendiente ≥ 1; por eso la raíz está a distancia no mayor que |f(V_{t−1})| de V_{t−1},
    y ese es el intervalo inicial (con un margen de 1).
    Con la emisora prendida y n = 1 (grava no es None), en el tramo D^f = S, D^g = G^l la
    pendiente respecto de S es c − θ, con c = θ·e_t·F(ρ_t)·p_t/p^g_M. f sigue siendo
    creciente mientras k·(c − θ) < 1 (si no, da ErrorDelMotor), pero su pendiente puede
    quedar por debajo de 1: si el intervalo inicial no encierra la raíz, se lo agranda al
    doble hasta que la encierre. Con pendiente ≥ 1 eso nunca pasa.
    Con cupo, en el tramo en que el cupo limita, G^U no depende de V y la pendiente respecto
    de S es −θ, como con n = 0: f sigue siendo continua y creciente con la misma condición
    k·(c − θ) < 1.
    Método: bisección hasta que los dos extremos del intervalo son números de punto
    flotante consecutivos. Devuelve (V, cota): cota es el ancho final del intervalo, que
    acota el error en V; si no queda por debajo de TOLERANCIA_V, da ErrorDelMotor.
    """
    if grava is not None:
        p, e, F, pgM, _ = grava
        c = theta * e * F * p / pgM
        if not k * (c - theta) < 1.0:
            raise ErrorDelMotor(f"Con n = 1 la función de (1) deja de ser creciente: "
                                f"k·(c − θ) = {k * (c - theta)!r} no es menor que 1.")

    def f(V):
        _, _, _, G, T, DP, TP = _reparto(V, D, H, Gl, theta, k, prov, grava)
        return V - V_ant - (G + DP - T - TP)                           # (1″) como f(V) = 0

    margen = abs(f(V_ant)) + 1.0
    lo, hi = V_ant - margen, V_ant + margen
    f_lo, f_hi = f(lo), f(hi)
    ampliaciones = 0
    while not (f_lo < 0.0 < f_hi) and ampliaciones < _MAX_AMPLIACIONES:
        margen *= 2.0
        lo, hi = V_ant - margen, V_ant + margen
        f_lo, f_hi = f(lo), f(hi)
        ampliaciones += 1
    if not (f_lo < 0.0 < f_hi):
        raise ErrorDelMotor(f"No se pudo encerrar la raíz de (1): f({lo!r}) = {f_lo!r}, "
                            f"f({hi!r}) = {f_hi!r}.")
    for _ in range(_MAX_BISECCIONES):
        medio = lo + 0.5 * (hi - lo)
        if not (lo < medio < hi):
            break               # lo y hi ya son consecutivos: no se puede achicar más
        f_medio = f(medio)
        if f_medio > 0.0:
            hi, f_hi = medio, f_medio
        elif f_medio < 0.0:
            lo, f_lo = medio, f_medio
        else:
            return medio, 0.0   # raíz exacta en punto flotante
    else:
        raise ErrorDelMotor("La bisección de la ecuación (1) no terminó.")
    cota = hi - lo
    if not cota < TOLERANCIA_V:
        raise ErrorDelMotor(f"El error en V ({cota!r}) no queda por debajo de {TOLERANCIA_V}.")
    V = lo if -f_lo <= f_hi else hi     # el extremo donde |f| es menor
    return V, cota


def _precios_M(previo, par, pf):
    """
    Precios de la M en el período t, que sólo dependen del período anterior: (M6) con el piso
    numérico, ρ_t, e_t, F(ρ_t) de (Mc) y H_{M,t}. Devuelve también V_M del período anterior y
    el diagnóstico del piso.
    Si en t−1 la emisora estaba apagada (p^f_M = 0: prendida, nunca baja del piso), se
    prende en t y arranca así: V_{M,t−1} = 0, p^f_{M,t−1} = rho_inicial·p^g_M y los
    desequilibrios de t−1 en cero. Entonces p^f_{M,t} = rho_inicial·p^g_M.
    """
    pgM = par["pgM"]
    pfM_ant = previo.get("pfM", 0.0)
    if pfM_ant > 0.0:       # la emisora ya estaba prendida en t−1
        VM_ant = previo["VM"]
        desequilibrio = previo["DuBarM"] - previo["SuM"]       # D^ū_{M,t−1} − S^u_{M,t−1}
        seguidos_ant = previo.get("periodos_en_piso", 0)
    else:                   # se prende en t
        pfM_ant = par["rho_inicial"] * pgM
        VM_ant = 0.0
        desequilibrio = 0.0
        seguidos_ant = 0
    try:
        candidato = pfM_ant * math.exp(par["phiM"] * desequilibrio)    # (M6)
    except OverflowError:
        raise ErrorDelMotor(f"(M6) desborda: phiM·(D^ū_M − S^u_M) = "
                            f"{par['phiM'] * desequilibrio!r}.") from None
    if not math.isfinite(candidato):
        raise ErrorDelMotor(f"(M6) no da un número finito: {candidato!r}.")
    piso = PISO_RHO * pgM
    en_piso = candidato <= piso
    pfM = piso if en_piso else candidato        # (M6) con el piso: max(..., 1e-12·p^g_M)
    rho = pfM / pgM                             # ρ_t = p^f_{M,t} / p^g_M
    e = pfM / pf                                # e_t = p^f_{M,t} / p^f_t
    F = 1.0 if par["participacion"] == "todos" else min(1.0, rho)     # F(ρ_t) de (Mc)
    HM = 1.0 if pgM >= pfM else 0.0             # H_{M,t} = 1 si p^g_M ≥ p^f_{M,t}
    return dict(VM_ant=VM_ant, pfM=pfM, rho=rho, e=e, F=F, HM=HM, en_piso=en_piso,
                periodos_en_piso=seguidos_ant + 1 if en_piso else 0)


def _bloque_M_circ(estado, par, precios):
    """
    El bloque M del período con circ > 0. De la M que ofrecen en reventa, sus dueños gastan
    una parte, circ·k_M·V_M, en contratar horas del pool al salario del programa; el programa
    contrata a los demás que se ofrecen. Esa M cambia de mano y no entra en la ecuación de
    V_M. (M3), (M6), (M9′) y H^D son las mismas que con circ = 0.
        O = F(ρ_t)·U_t;  C = min(circ·k_M·V_M, O/p^g_M);  H^C = p^g_M·C
        H^U = O − H^C;  G^U = H^U/p^g_M
        D^f_M = min(D_M, k_M·V_M − C);  D^g_M = D_M − D^f_M;  S^u_M = k_M·V_M − C − D^f_M
        V_M − V_{M,t−1} = G^U − D^f_M
    La solución exacta, con A = V_{M,t−1} + O/p^g_M, es la primera que cumpla su condición:
        1. V_M = A/(1 + k_M), si k_M·V_M − C ≤ D_M;
        2. V_M = (A − D_M)/(1 + circ·k_M), si circ·k_M·V_M ≤ O/p^g_M;
        3. V_M = A − D_M − O/p^g_M.
    H^C no es una columna del CSV: es F(ρ_t)·U_t − H^U_t.
    Las cuentas suponen p^g_M ≥ p^f_M (H_M = 1). Un ρ de hasta 1 + 1e-12 cuenta como 1: es
    redondeo de (M6). El precio queda como sale de (M6).
    """
    pgM, kM, circ = par["pgM"], par["kM"], par["circ"]
    pfM, rho, e, F = (precios[v] for v in ("pfM", "rho", "e", "F"))
    if rho > 1.0 + TOL_RHO_CIRC:
        raise ErrorDelMotor(f"Con circ > 0 el modelo no está definido para ρ mayor que 1: ρ = {rho!r}.")
    DM = par["Tbar"]                                           # (M3), obligación fija
    O = F * estado["U"]                                        # horas que se ofrecen por M
    A = precios["VM_ant"] + O / pgM
    VM = A / (1.0 + kM)                                        # solución 1
    if kM * VM - min(circ * kM * VM, O / pgM) > DM:
        VM = (A - DM) / (1.0 + circ * kM)                      # solución 2
        if circ * kM * VM > O / pgM:
            VM = A - DM - O / pgM                              # solución 3
    SM = kM * VM                                               # (M2)
    C = min(circ * kM * VM, O / pgM)                           # M con que los dueños contratan
    HC = pgM * C                                               # horas que contratan los dueños
    HU = O - HC                                                # horas del programa
    GU = HU / pgM                                              # lo que emite el programa
    resto = SM - C                                             # M que se ofrece a los contribuyentes
    DfM = min(DM, resto)                                       # (M4), sin la M que ya se gastó
    DgM = DM - DfM                                             # (M5)
    SuM = resto - DfM                                          # (M7), sin la M que ya se gastó
    DuBarM = DgM * max((pgM - pfM) / pgM, 0.0) if DgM != 0.0 else 0.0   # (M9′)
    HD = pgM * DgM                                             # H^D_t = p^g_M·D^g_{M,t}
    return dict(VM=VM, pfM=pfM, rho=rho, e=e, DM=DM, DfM=DfM, DgM=DgM, SuM=SuM,
                DuBarM=DuBarM, GU=GU, HU=HU, HD=HD, en_piso=precios["en_piso"],
                periodos_en_piso=precios["periodos_en_piso"])


def _bloque_M(estado, par, precios, previo):
    """
    El resto del bloque M en el período t, con el bloque en pesos ya resuelto: (M3), (Mc), las
    simultáneas (M2), (M4), (M5) y (M1′), (M7), (M9′) y las horas H^U y H^D. Toma de `estado`
    el ingreso en pesos Y_t y las horas sin comprador U_t. Devuelve las doce variables de la M
    y el diagnóstico del piso.
    Con regla_m la obligación sigue al pool: (M3′) en lugar de (M3), con U_{t−1} y E_{t−1} del
    estado del período anterior (`previo`), también en el período en que se prende la emisora.
        Fija:         D_{M,t} = max(T̄, (1 + regla_m)·U_{t−1}/p^g_M)
        Proporcional: D_{M,t} = θ_{P,t}·Y_t/e_t, con
                      θ_{P,t} = min(1, max(θ_P, (1 + regla_m)·U_{t−1}/E_{t−1}))
                      (1 si E_{t−1} no es positivo)
    Con cupo, el programa contrata hasta un tope de horas: (Mc′) en lugar de (Mc), con
    H^U_t = min(F(ρ_t)·U_t, cupo) y G^U_t = H^U_t/p^g_M.
    Con circ > 0 el bloque lo resuelve _bloque_M_circ().
    Las simultáneas son lineales por tramos en V_M y se resuelven en forma exacta. Con
    H_M = 1, (M1′), V_M − V_{M,t−1} = G^U + G^X − min(D_M, k_M·V_M), da
    V_M = (V_{M,t−1} + G^U + G^X)/(1 + k_M) si con ese valor k_M·V_M ≤ D_M, y
    V_M = V_{M,t−1} + G^U + G^X − D_M si no. Con H_M = 0, D^f_M = 0 y
    V_M = V_{M,t−1} + G^U + G^X. Con G^X = 0, (M1′) es (M1).
    """
    if par["circ"] > 0:
        return _bloque_M_circ(estado, par, precios)
    pgM, kM = par["pgM"], par["kM"]
    pfM, rho, e, F, HM = (precios[v] for v in ("pfM", "rho", "e", "F", "HM"))
    regla = par["regla_m"]
    if par["Tbar"] is not None:
        if regla is None:
            DM = par["Tbar"]                                   # (M3), obligación fija
        else:               # la obligación sigue al pool
            DM = max(par["Tbar"], (1.0 + regla) * previo["U"] / pgM)  # (M3′), fija
    else:
        if regla is None:
            DM = par["thetaP"] * estado["Y"] / e               # (M3), proporcional
        else:               # la alícuota sigue al pool
            if previo["E"] > 0.0:
                thetaP_t = min(1.0, max(par["thetaP"],
                                        (1.0 + regla) * previo["U"] / previo["E"]))
            else:
                thetaP_t = 1.0
            DM = thetaP_t * estado["Y"] / e                    # (M3′), proporcional
    if par["cupo"] is None:
        GU = F * estado["U"] / pgM                             # (Mc)
        HU = F * estado["U"]                                   # H^U_t = F(ρ_t)·U_t
    else:                   # tope de horas en el programa
        HU = min(F * estado["U"], par["cupo"])                 # (Mc′): H^U_t
        GU = HU / pgM                                          # (Mc′): G^U_t = H^U_t/p^g_M
    # Simultáneas (M2), (M4), (M5) y (M1′). G^X entra sólo acá.
    A = precios["VM_ant"] + GU + par["GX"]
    if HM == 0.0:
        VM = A                              # nadie compra M en la reventa: D^f_M = 0
    else:
        VM = A / (1.0 + kM)                 # tramo k_M·V_M ≤ D_M: D^f_M = k_M·V_M
        if kM * VM > DM:
            VM = A - DM                     # tramo k_M·V_M > D_M: D^f_M = D_M
    SM = kM * VM                                               # (M2)
    DfM = HM * min(DM, SM)                                     # (M4)
    DgM = DM - DfM                                             # (M5)
    # (M1′), V_{M,t} − V_{M,t−1} = G^U_t + G^X − D^f_{M,t}: se cumple por construcción.
    SuM = SM - DfM                                             # (M7)
    DuBarM = DgM * max((pgM - pfM) / pgM, 0.0) if DgM != 0.0 else 0.0   # (M9′)
    HD = pgM * DgM                                             # H^D_t = p^g_M·D^g_{M,t}
    return dict(VM=VM, pfM=pfM, rho=rho, e=e, DM=DM, DfM=DfM, DgM=DgM, SuM=SuM,
                DuBarM=DuBarM, GU=GU, HU=HU, HD=HD, en_piso=precios["en_piso"],
                periodos_en_piso=precios["periodos_en_piso"])


def _fraccion_piso(previo):
    """
    z_{t−1} de (6″), la parte del pool que el programa saca de la presión sobre el salario en
    pesos: min(1, ρ_{t−1}·H^U_{t−1}/U_{t−1}) si en t−1 la emisora estaba prendida
    (p^f_{M,t−1} > 0) y U_{t−1} > 0; si no, 0.
    """
    if previo.get("pfM", 0.0) > 0.0 and previo["U"] > 0.0:
        return min(1.0, previo["rho"] * previo["HU"] / previo["U"])
    return 0.0


def avanzar(previo, par):
    """
    Avanza un período: con el estado del período t−1 (`previo`) y los parámetros `par`,
    devuelve un diccionario nuevo con el estado del período t. No modifica `previo`.

    Orden dentro del período: (6′), (11), (3), H y G^l; las simultáneas (2), (4)/(4′),
    (5)/(5′), G = D^g, (10) y (1); después (7), (8) y (9).
    Con la provincia usuaria prendida: (11) pondera D^P junto con D^f; en las simultáneas
    entran (P1), (P2), (10″) y (1″) en lugar de (10) y (1); (8″) en lugar de (8); y al final
    la caja, B_t = B_{t−1} − D^P_t + T^P_t (P3). Con la provincia apagada D^P = T^P = 0 y la
    caja queda igual.
    Con la provincia emisora prendida: antes de las simultáneas del bloque en pesos van los
    precios de la M, que sólo dependen del período anterior: (M6) con el piso numérico, ρ_t,
    e_t, F(ρ_t) y H_{M,t}. Con n = 1, (10‴) reemplaza a (10) en esas simultáneas. Después del
    bloque en pesos: (M3), (Mc), las simultáneas (M2), (M4), (M5) y (M1′), (M7), (M9′) y las
    horas H^U y H^D. Con la emisora apagada sus doce variables valen 0.
    Con piso = 1, (6″) en lugar de (6′), con z_{t−1} de `previo`. Con cupo, (Mc′) en lugar de
    (Mc), también dentro de (10‴). Con regla_m, (M3′) en lugar de (M3), con U_{t−1} y E_{t−1}
    de `previo`. Con circ > 0, una parte de la M ofrecida en reventa contrata horas del pool
    (ver _bloque_M_circ).
    El estado devuelto trae las 32 variables y, como diagnóstico (no van al CSV): H, Gl,
    cota_error_V, en_piso (si ρ_t está en el piso) y periodos_en_piso (cuántos períodos
    seguidos lleva en el piso; 0 con la emisora apagada).
    Si `previo` no trae DP, B o las variables de la M, valen 0.
    """
    validar_parametros(par)
    theta, pg, a, k, gl = par["theta"], par["pg"], par["a"], par["k"], par["gl"]
    DP_ant = previo.get("DP", 0.0)
    B_ant = previo.get("B", 0.0)

    # Ajuste del precio privado con el desequilibrio del período anterior.
    # I > 0: sobra trabajo, pf sube (el salario privado baja); se usa φ⁺. Si I ≤ 0, φ⁻.
    if par["piso"] == 1:    # el programa como piso del salario en pesos
        z = _fraccion_piso(previo)                                     # z_{t−1} de (6″)
        I = previo["Du"] * (1.0 - z) + previo["DuBar"] - previo["Su"]  # I_{t−1} de (6″)
    else:
        I = previo["Du"] + previo["DuBar"] - previo["Su"]              # I_{t−1} de (6′)
    phi = par["phi_mas"] if I > 0 else par["phi_menos"]                # φ(I_{t−1}) de (6′)
    pf = previo["pf"] * math.exp(phi * I)                              # (6′)

    # Índice de precios: pf y pg ponderados por las compras del período anterior. Las
    # compras de la provincia usuaria (D^P) van al precio pf, junto con las privadas.
    peso = previo["Df"] + DP_ant + previo["Dg"]
    if not peso > 0.0:
        raise ErrorDelMotor("La ecuación (11) no está definida: Df + DP + Dg del período "
                            "anterior es cero.")
    p = ((previo["Df"] + DP_ant) * pf + previo["Dg"] * pg) / peso      # (11), con D^P

    D = a / p                                                          # (3)

    H = 1.0 if pg >= pf else 0.0            # H_t = 1 si p^g ≥ p^f_t
    Gl = None if gl is None else gl / pg    # G^l = g^l / p^g

    # Provincia usuaria: None si está apagada; si no, alícuota, x y caja del cierre de t−1.
    prov = (par["tau"], par["x"], B_ant) if par["provincia_usuaria"] else None

    # Provincia emisora: precios de la M del período (None si está apagada). Van antes de
    # las simultáneas del bloque en pesos porque, con n = 1, (10‴) usa e_t y F(ρ_t), y el
    # cupo si lo hay.
    precios = _precios_M(previo, par, pf) if par["provincia_emisora"] else None
    grava = None
    if precios is not None and par["n"] == 1:
        grava = (p, precios["e"], precios["F"], par["pgM"], par["cupo"])

    # Simultáneas: (2), (4)/(4′), (5)/(5′), G = D^g, (10) y (1); con la provincia usuaria,
    # además (P1) y (P2), y (10″) y (1″) en lugar de (10) y (1); con la emisora y n = 1,
    # (10‴) en lugar de (10).
    V, cota = _resolver_V(previo["V"], D, H, Gl, theta, k, prov, grava)
    S, Df, Dg, G, T, DP, TP = _reparto(V, D, H, Gl, theta, k, prov, grava)

    Su = S - Df                                                        # (7)
    Du = D - (Df + Dg + DP)                                            # (8″); sin provincia, (8)
    DuBar = Dg * max((pg - pf) / pf, 0.0)                              # (9)
    # Caja al cierre del período. Con la provincia usuaria apagada, no se mueve.
    B = B_ant - DP + TP if prov is not None else B_ant                 # (P3)

    estado = dict(V=V, G=G, T=T, S=S, D=D, Df=Df, Dg=Dg, Du=Du, DuBar=DuBar,
                  Su=Su, pf=pf, p=p, DP=DP, TP=TP, B=B)
    agregar_derivadas(estado, par)

    # Bloque de la moneda provincial, con el bloque en pesos ya resuelto.
    if precios is None:
        estado.update(dict.fromkeys(VARIABLES_EMISORA, 0.0))
        estado["en_piso"] = False
        estado["periodos_en_piso"] = 0
    else:
        estado.update(_bloque_M(estado, par, precios, previo))
    estado["H"] = H
    estado["Gl"] = Gl
    estado["cota_error_V"] = cota
    return estado


# ---------------------------------------------------------------------------------------
# Simulación larga y CSV
# ---------------------------------------------------------------------------------------

def simular(parametros, n_periodos, cambios=None, estado0=None, parar=None):
    """
    Corre una simulación de hasta `n_periodos` períodos.

    parametros : diccionario con los veinticuatro nombres de NOMBRES_PARAMETROS.
    cambios    : {t: {nombre: valor}}. Los valores nuevos rigen desde el período t
                 inclusive (t entre 1 y n_periodos). Ejemplo: {3001: {"gl": 35.0}} corre
                 los períodos 1 a 3000 con el gl original y desde el 3001 con gl = 35.
    estado0    : estado del período 0; si no se da, el de estado_inicial(). Tiene que traer
                 las doce variables del bloque en pesos; las tres de la provincia usuaria y
                 las doce de la emisora, si no vienen, valen 0 (la caja vacía y la emisora
                 apagada).
    parar      : función opcional parar(t, previo, actual); si devuelve True, la corrida
                 termina en el período t.

    Los parámetros de todos los períodos se revisan antes de calcular nada: si alguno no
    vale, también si llega por `cambios`, da el error y no calcula ningún período.

    Devuelve la trayectoria, un objeto Trayectoria (una lista): trayectoria[t] es el
    estado del período t (trayectoria[0] es el estado inicial, con las derivadas
    calculadas con los parámetros del período 0).
    Colapso de la M: si ρ está en el piso PERIODOS_COLAPSO períodos seguidos, la corrida
    termina en ese período y trayectoria.colapso lo describe (ver Trayectoria). No es un
    error del programa. Si no hubo colapso, trayectoria.colapso es None.
    """
    par = dict(parametros)
    validar_parametros(par)
    if isinstance(n_periodos, bool) or not isinstance(n_periodos, int) or n_periodos < 0:
        raise ValueError("n_periodos tiene que ser un entero no negativo.")
    cambios = {} if cambios is None else cambios
    for t, nuevos in cambios.items():
        if isinstance(t, bool) or not isinstance(t, int) or not 1 <= t <= n_periodos:
            raise ValueError(f"Período de cambio inválido: {t!r} (va de 1 a {n_periodos}).")
        desconocidos = sorted(n for n in nuevos if n not in NOMBRES_PARAMETROS)
        if desconocidos:
            raise ValueError(f"Cambio en el período {t} con parámetros desconocidos: "
                             f"{desconocidos}.")
    # Los parámetros de cada período con cambios, revisados antes de calcular nada.
    revisar = dict(par)
    for t in sorted(cambios):
        revisar.update(cambios[t])
        validar_parametros(revisar)
    inicial = dict(estado_inicial() if estado0 is None else estado0)
    faltan = [v for v in VARIABLES_ESTADO if v not in inicial]
    if faltan:
        raise ValueError(f"Al estado inicial le faltan variables: {faltan}.")
    for v in VARIABLES_USUARIA + VARIABLES_EMISORA:
        inicial.setdefault(v, 0.0)
    agregar_derivadas(inicial, par)
    trayectoria = Trayectoria([inicial])
    primer_piso = None
    for t in range(1, n_periodos + 1):
        if t in cambios:
            par.update(cambios[t])
            validar_parametros(par)
        actual = avanzar(trayectoria[-1], par)
        trayectoria.append(actual)
        if actual["en_piso"] and primer_piso is None:
            primer_piso = t
        # Colapso de la M: la corrida termina y se señala.
        if actual["periodos_en_piso"] >= PERIODOS_COLAPSO:
            trayectoria.colapso = dict(
                periodo_corte=t,
                inicio_racha=t - actual["periodos_en_piso"] + 1,
                primer_periodo_piso=primer_piso,
                crecimiento_VM=actual["VM"] - trayectoria[-2]["VM"],
                mensaje=MENSAJE_COLAPSO)
            break
        if parar is not None and parar(t, trayectoria[-2], actual):
            break
    return trayectoria


def _numero(x):
    """
    Número para el CSV: con precisión completa (la representación más corta que devuelve
    exactamente el mismo valor) y con al menos seis decimales. Los números muy chicos o
    muy grandes salen en notación científica (por ejemplo 1.5e-14).
    """
    s = repr(float(x))
    if "e" in s or "n" in s:        # notación científica, inf o nan: tal cual
        return s
    entero, _, decimales = s.partition(".")
    return entero + "." + decimales.ljust(6, "0")


def guardar_csv(trayectoria, ruta):
    """
    Guarda la trayectoria en CSV: una fila por período, columnas COLUMNAS_CSV, punto
    decimal, codificación UTF-8 y fin de línea \\n.
    """
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo, lineterminator="\n")
        escritor.writerow(COLUMNAS_CSV)
        for t, estado in enumerate(trayectoria):
            escritor.writerow([str(t)] + [_numero(estado[c]) for c in COLUMNAS_CSV[1:]])
