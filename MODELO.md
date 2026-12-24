# El modelo

Este documento escribe las ecuaciones que calcula `motor.py`. Cada ecuación lleva la misma
etiqueta que tiene en los comentarios del programa: (6′), (M6), (Mc′) y las demás. Qué corridas
se hacen con el modelo, y con qué parámetros, está en `LEEME.md`.

## 1. Qué es

Es un modelo dinámico, en tiempo discreto, de una economía con un solo bien: la hora de
trabajo, que se vende por moneda. Hay dos monedas: el peso, que emite la Nación, y la moneda
de una provincia, la M. Tiene tres partes.

- **El bloque en pesos.** Es el modelo de Levey (2025) con límite al gasto nacional, con un
  agregado: la velocidad con que se ajusta el salario privado puede ser distinta cuando baja
  y cuando sube. Si la velocidad de baja es cero, el salario privado no baja, y las horas que
  la Nación deja de comprar quedan sin comprador.
- **La provincia usuaria.** Cobra un impuesto en pesos y gasta esos pesos en contratar horas
  que quedaron sin comprador.
- **La provincia emisora.** Paga en M las horas de un programa de empleo, abierto a quienes
  no encontraron comprador en pesos, y exige una obligación que sólo se paga en M. Es el
  modelo básico de Levey (2025) aplicado a una segunda moneda, con tres cambios: la M se
  demanda sólo para pagar la obligación, y por su monto; la provincia compra además, a su
  precio, las horas que no tuvieron comprador en pesos, de modo que su emisión no responde a
  la demanda de M; y la brecha entre el precio que fija la provincia y el de reventa se mide
  contra el primero, p^g_M, y no contra el de reventa (M9′).

Se prende una provincia, la otra o ninguna. Las dos a la vez no son un caso del modelo.

En las etiquetas, una prima o más marcan una variante de la ecuación que lleva ese número;
la letra M, una ecuación de la moneda provincial; la letra P, una de la provincia usuaria.

## 2. Notación

La notación es la de Levey (2025): **p es el precio del dinero en horas**, es decir, cuántas
horas hay que entregar por una unidad de moneda. El salario es su inverso. Si p sube, el
salario baja.

El subíndice t es el período. Un período no tiene una duración de calendario. Las cantidades
que se escriben con D, S, G, T, V o B están en unidades de moneda; las que se escriben con
H, U, E, a o g^l, en horas.

### Variables

Son 32. Con el período, t, hacen las 33 columnas de cada CSV de trayectoria.

| En el CSV | Símbolo | Qué es | Unidad |
|---|---|---|---|
| `V` | V_t | pesos en manos del sector privado, al cierre del período | pesos |
| `G` | G_t | gasto nacional | pesos por período |
| `T` | T_t | impuesto nacional | pesos por período |
| `S` | S_t | pesos que el sector privado ofrece a cambio de horas | pesos por período |
| `D` | D_t | pesos que se piden a cambio de todas las horas ofrecidas | pesos por período |
| `Df` | D^f_t | pesos que se consiguen trabajando para el sector privado | pesos por período |
| `Dg` | D^g_t | pesos que se consiguen trabajando para la Nación | pesos por período |
| `Du` | D^u_t | pesos que se piden y no se consiguen | pesos por período |
| `DuBar` | D^ū_t | presión sobre p^f cuando la Nación paga menos que los privados | pesos por período |
| `Su` | S^u_t | pesos ofrecidos que no encuentran horas | pesos por período |
| `pf` | p^f_t | precio privado del peso | horas por peso |
| `p` | p_t | precio medio del peso | horas por peso |
| `Y` | Y_t | ingreso en pesos | pesos por período |
| `U` | U_t | horas sin comprador en pesos: el pool | horas por período |
| `E` | E_t | horas vendidas por pesos | horas por período |
| `wf` | w_f,t | salario privado | pesos por hora |
| `wg` | w_g | salario que paga la Nación | pesos por hora |
| `DP` | D^P_t | pesos que gasta la provincia usuaria contratando horas | pesos por período |
| `TP` | T^P_t | impuesto provincial | pesos por período |
| `B` | B_t | caja de la provincia usuaria, al cierre del período | pesos |
| `VM` | V_M,t | M en circulación, al cierre del período | M |
| `pfM` | p^f_M,t | precio de reventa de la M | horas por M |
| `rho` | ρ_t | p^f_M,t / p^g_M: vale 1 si la M vale en la reventa lo mismo que trabajando para la provincia | sin unidad |
| `e` | e_t | tipo de cambio, p^f_M,t / p^f_t | pesos por M |
| `DM` | D_M,t | M que se pide para pagar la obligación | M por período |
| `DfM` | D^f_M,t | M que los contribuyentes compran en la reventa | M por período |
| `DgM` | D^g_M,t | M que los contribuyentes consiguen trabajando para la provincia | M por período |
| `SuM` | S^u_M,t | M ofrecida en la reventa que no se vende | M por período |
| `DuBarM` | D^ū_M,t | presión sobre p^f_M cuando comprar M cuesta menos horas que trabajar para la provincia | M por período |
| `GU` | G^U_t | M que paga el programa | M por período |
| `HU` | H^U_t | horas del pool que contrata el programa | horas por período |
| `HD` | H^D_t | horas que los contribuyentes trabajan para la provincia | horas por período |

Con la provincia usuaria apagada, D^P y T^P valen cero y la caja, B, queda como estaba. Con la
provincia emisora apagada valen cero sus doce variables: las de `VM` a `HD` en la tabla.

### Parámetros

Son 24. Los valores de referencia están en `LEEME.md`.

| En el programa | Símbolo | Qué es | Unidad |
|---|---|---|---|
| `theta` | θ | parte del ingreso en pesos que cobra la Nación | sin unidad |
| `pg` | p^g | precio del peso que fija la Nación | horas por peso |
| `a` | a | horas que se ofrecen | horas por período |
| `k` | k | parte de V que el sector privado gasta por período | sin unidad |
| `gl` | g^l | límite del gasto nacional; `None`, sin límite | horas por período |
| `phi_menos` | φ⁻ | velocidad con que baja p^f, o sea con que sube el salario privado | 1/pesos |
| `phi_mas` | φ⁺ | velocidad con que sube p^f, o sea con que baja el salario privado | 1/pesos |
| `tau` | τ | parte del ingreso en pesos que cobra la provincia usuaria | sin unidad |
| `x` | x | 0 si la Nación grava lo que paga la provincia usuaria; 1 si no lo grava | sin unidad |
| `pgM` | p^g_M | precio de la M que fija la provincia | horas por M |
| `kM` | k_M | parte de V_M que sus dueños ofrecen en reventa por período | sin unidad |
| `phiM` | φ_M | velocidad de ajuste de p^f_M | 1/M |
| `Tbar` | T̄ | obligación fija; `None`, si es proporcional | M por período |
| `thetaP` | θ_P | obligación proporcional: parte del ingreso en pesos; `None`, si es fija | sin unidad |
| `participacion` | F | `"todos"`: se ofrece todo el pool, F = 1; `"descuento"`: se ofrece la parte F = min(1, ρ) | sin unidad |
| `n` | n | 0 si la Nación no grava el ingreso en M; 1 si lo grava | sin unidad |
| `rho_inicial` | ρ₀ | ρ del período en que se prende la provincia emisora | sin unidad |
| `GX` | G^X | M que la provincia entrega sin contratar horas | M por período |
| `cupo` | cupo | tope de horas del programa; `None`, sin tope | horas por período |
| `regla_m` | m | margen de la obligación sobre el pool del período anterior; `None`, la obligación no sigue al pool | sin unidad |
| `piso` | piso | 1 si el programa es un piso del salario en pesos; 0 si no | sin unidad |
| `provincia_usuaria` | | prendida (`True`) o apagada (`False`) | |
| `provincia_emisora` | | prendida (`True`) o apagada (`False`) | |
| `circ` | circ | parte de la M ofrecida en reventa que se gasta en contratar horas del pool, al salario del programa; de 0 a menos de 1 | sin unidad |

## 3. El orden de las cuentas en un período

Con el estado del período t − 1 y los parámetros del período t:

1. El precio privado del peso, (6′), y con él el precio medio, (11), los pesos que se piden,
   (3), y quién compra primero, H_t.
2. Si la provincia emisora está prendida, los precios de la M, que sólo dependen del período
   anterior: (M6), ρ_t, e_t, F(ρ_t) y H_M,t.
3. Las ecuaciones simultáneas del bloque en pesos, que dan V_t y el reparto de las horas:
   (2), (4) y (5), o (4′) y (5′), G_t = D^g_t, el impuesto nacional y (1). Con la provincia
   usuaria entran además (P1) y (P2).
4. Lo que queda sin vender y sin comprar, (7), (8) y (9), y la caja de la provincia usuaria,
   (P3).
5. Si la provincia emisora está prendida, el resto de su bloque: la obligación, (M3); lo que
   paga el programa, (Mc); las simultáneas (M2), (M4), (M5) y (M1), que dan V_M,t; y (M7),
   (M9′), H^U_t y H^D_t.

## 4. El bloque en pesos

Las horas que se ofrecen en cada período son a. Quienes las ofrecen piden pesos por todas:

    (3)    D_t = a / p_t

El sector privado ofrece por ellas una parte k de sus pesos, y la Nación compra hasta g^l
horas a su precio:

    (2)    S_t = k·V_t
           G^l = g^l / p^g

Las horas se venden primero a quien paga más. H_t dice quién es:

    H_t = 1 si p^g ≥ p^f_t (el sector privado paga igual o más que la Nación); 0 si no.

Sin límite de gasto (`gl = None`), la Nación compra todo lo que el sector privado no compra:

    (4)    D^f_t = H_t·min(D_t, S_t)
    (5)    D^g_t = D_t − D^f_t

Con límite de gasto:

    (4′)   D^f_t = H_t·min(D_t, S_t) + (1 − H_t)·max(min(S_t, D_t − G^l), 0)
    (5′)   D^g_t = H_t·max(min(D_t − S_t, G^l), 0) + (1 − H_t)·min(D_t, G^l)

La Nación gasta lo que paga por las horas que compra, y cobra una parte θ del ingreso en
pesos. Los pesos del sector privado cambian con el resultado de la Nación:

           G_t = D^g_t
    (10)   T_t = θ·(D^f_t + D^g_t)
    (1)    V_t − V_t−1 = G_t − T_t

(2), (4) o (4′), (5) o (5′), G_t = D^g_t, (10) y (1) se resuelven juntas: S_t depende de V_t y
V_t depende de S_t (sección 9).

Después se calcula lo que quedó sin vender y sin comprar:

    (7)    S^u_t = S_t − D^f_t
    (8)    D^u_t = D_t − (D^f_t + D^g_t)
    (9)    D^ū_t = D^g_t·max((p^g − p^f_t) / p^f_t, 0)

Con esos tres desequilibrios se ajusta el precio privado del período siguiente. En el
período t se usa el desequilibrio de t − 1:

    (6′)   p^f_t = p^f_t−1·exp(φ(I_t−1)·I_t−1)
           I_t−1 = D^u_t−1 + D^ū_t−1 − S^u_t−1
           φ(I) = φ⁺ si I > 0;  φ⁻ si I ≤ 0

Si I > 0 sobra trabajo: p^f sube, o sea el salario privado baja. Con φ⁺ = 0 el salario
privado no baja nunca, y sí puede subir. Con φ⁺ = φ⁻ las dos velocidades son la misma.

El precio medio pondera los dos precios con las compras del período anterior:

    (11)   p_t = (D^f_t−1·p^f_t + D^g_t−1·p^g) / (D^f_t−1 + D^g_t−1)

No está definido si en el período anterior no se compró nada: en ese caso el programa se
detiene con un error.

Variables que se derivan de las anteriores:

    Y_t = D^f_t + D^g_t          ingreso en pesos
    U_t = p_t·D^u_t              horas sin comprador en pesos: el pool
    E_t = a − U_t                horas vendidas por pesos
    w_f,t = 1 / p^f_t            salario privado
    w_g = 1 / p^g                salario que paga la Nación

## 5. La provincia usuaria

Cobra una parte τ del ingreso en pesos y gasta lo que tiene en caja en contratar horas. No
fija precios: compra al precio privado, y sólo horas que quedaron sin comprador. No emite ni
se endeuda: en cada período gasta, a lo sumo, la caja con que cerró el anterior. La caja
arranca en cero.

Dentro de las simultáneas del bloque en pesos entran:

    (P1)   D^P_t = min(B_t−1, max(D_t − D^f_t − D^g_t, 0))
    (P2)   T^P_t = τ·(D^f_t + D^g_t + D^P_t)
    (10″)  T_t = θ·(D^f_t + D^g_t + (1 − x)·D^P_t)
    (1″)   V_t − V_t−1 = G_t + D^P_t − T_t − T^P_t

(10″) y (1″) reemplazan a (10) y (1). Con x = 0 la Nación grava lo que paga la provincia
como cualquier otro ingreso; con x = 1 lo deja fuera de su base.

Después de las simultáneas:

    (8″)   D^u_t = D_t − (D^f_t + D^g_t + D^P_t)
    (P3)   B_t = B_t−1 − D^P_t + T^P_t

(8″) reemplaza a (8). Las compras de la provincia entran en el ingreso y en el precio medio,
junto con las privadas, porque se hacen al precio privado:

    Y_t = D^f_t + D^g_t + D^P_t
    (11)   p_t = ((D^f_t−1 + D^P_t−1)·p^f_t + D^g_t−1·p^g) / (D^f_t−1 + D^P_t−1 + D^g_t−1)

Con la provincia apagada, D^P_t = T^P_t = 0 y quedan las ecuaciones de la sección 4.

## 6. La provincia emisora

La provincia fija el precio al que entrega su moneda: p^g_M horas por M. El salario del
programa es su inverso, 1/p^g_M, en M por hora; no se indexa. Quienes cobraron la M la
revenden, y la compran quienes deben la obligación, los contribuyentes. El precio de esa
reventa es p^f_M, en horas por M.

### Los precios de la M

Sólo dependen del período anterior, y se calculan antes que las simultáneas del bloque en
pesos:

    (M6)   p^f_M,t = max( p^f_M,t−1·exp(φ_M·(D^ū_M,t−1 − S^u_M,t−1)),  10⁻¹²·p^g_M )
           ρ_t = p^f_M,t / p^g_M
           e_t = p^f_M,t / p^f_t
           F(ρ_t) = 1, si se ofrecen todos;  min(1, ρ_t), si la participación cae con el descuento
           H_M,t = 1 si p^g_M ≥ p^f_M,t;  0 si no

El segundo término de (M6) es un piso numérico (sección 11). H_M,t = 1 quiere decir que
comprar la M en la reventa no cuesta más horas que ganarla trabajando para la provincia.

### La obligación, el programa y la reventa

Con el bloque en pesos del período ya resuelto:

    (M3)   D_M,t = T̄                    obligación fija
           D_M,t = θ_P·Y_t / e_t        obligación proporcional al ingreso en pesos

    (Mc)   G^U_t = F(ρ_t)·U_t / p^g_M
           H^U_t = F(ρ_t)·U_t

El programa contrata las horas del pool que se le ofrecen, H^U_t, y las paga con M nueva,
G^U_t. Los dueños de la M ofrecen en reventa una parte k_M de la que circula; los
contribuyentes compran ahí lo que necesitan mientras no les cueste más que ganarlo, y el
resto lo ganan trabajando para la provincia. La M con que se paga la obligación sale de
circulación:

    (M2)   S_M,t = k_M·V_M,t
    (M4)   D^f_M,t = H_M,t·min(D_M,t, S_M,t)
    (M5)   D^g_M,t = D_M,t − D^f_M,t
    (M1)   V_M,t − V_M,t−1 = G^U_t − D^f_M,t

(M2), (M4), (M5) y (M1) se resuelven juntas (sección 9). Después:

    (M7)   S^u_M,t = S_M,t − D^f_M,t
    (M9′)  D^ū_M,t = D^g_M,t·max((p^g_M − p^f_M,t) / p^g_M, 0)
           H^D_t = p^g_M·D^g_M,t

Las horas H^D_t las trabajan los contribuyentes para conseguir la M que no compraron. Se
suman a las a horas que se ofrecen por pesos: no le sacan horas al bloque en pesos.

La M se aprecia mientras vale menos que a la par y los contribuyentes tienen que trabajar
para conseguirla (D^ū_M > 0), y se deprecia cuando sobra en la reventa (S^u_M > 0). La
paridad, ρ = 1, no se impone: es el techo que resulta de (M4), (M5) y (M9′).

Con n = 0 la Nación no grava el ingreso en M y el impuesto nacional es el de (10): el bloque
en pesos no cambia por tener prendida la provincia emisora, salvo con la variante del piso
(sección 7).

## 7. Las variantes de la provincia emisora

Cada una se prende con su parámetro. La sección 8 dice cuáles se pueden combinar.

### La Nación grava el ingreso en M (n = 1)

El ingreso del programa, valuado en pesos al tipo de cambio, entra en la base del impuesto
nacional:

    (10‴)  T_t = θ·(D^f_t + D^g_t) + θ·e_t·G^U_t

con el G^U_t de (Mc), o de (Mc′) si hay cupo, y U_t = p_t·(D_t − D^f_t − D^g_t). (10‴)
reemplaza a (10) dentro de las simultáneas del bloque en pesos, porque U_t depende de V_t.

### La provincia entrega M sin contratar horas (G^X)

    (M1′)  V_M,t − V_M,t−1 = G^U_t + G^X − D^f_M,t

(M1′) reemplaza a (M1). Con G^X = 0 son la misma.

### El programa tiene un tope de horas (cupo)

    (Mc′)  H^U_t = min(F(ρ_t)·U_t, cupo)
           G^U_t = H^U_t / p^g_M

(Mc′) reemplaza a (Mc), también dentro de (10‴).

### La obligación sigue al pool (regla_m)

La obligación es por lo menos lo que costó contratar al pool del período anterior, más un
margen m:

    (M3′)  D_M,t = max(T̄, (1 + m)·U_t−1 / p^g_M)                         obligación fija
           D_M,t = θ_P,t·Y_t / e_t                                        obligación proporcional
           θ_P,t = min(1, max(θ_P, (1 + m)·U_t−1 / E_t−1));  1 si E_t−1 no es positivo

(M3′) reemplaza a (M3). U_t−1 y E_t−1 son los del período anterior también en el período en
que se prende la provincia.

### El programa es un piso del salario en pesos (piso = 1)

Las horas que contrata el programa dejan de presionar el salario en pesos a la baja, en la
proporción en que la M conserva su valor:

    (6″)   p^f_t = p^f_t−1·exp(φ(I_t−1)·I_t−1)
           I_t−1 = D^u_t−1·(1 − z_t−1) + D^ū_t−1 − S^u_t−1
           z_t−1 = min(1, ρ_t−1·H^U_t−1 / U_t−1)

(6″) reemplaza a (6′). z_t−1 vale 0 si en t − 1 la provincia emisora estaba apagada o si
U_t−1 no es positivo. «Apagada en t − 1» quiere decir p^f_M,t−1 = 0, como en la sección 10:
prendida, p^f_M nunca baja del piso de (M6).

### La M circula antes de volver a los contribuyentes (circ > 0)

De la M que ofrecen en reventa, sus dueños gastan una parte, circ·k_M·V_M, en contratar horas
del pool al salario del programa; el programa contrata a los demás que se ofrecen. Esa M
cambia de mano y no entra en la ecuación de V_M:

           O_t = F(ρ_t)·U_t                           horas del pool que se ofrecen por M
           C_t = min(circ·k_M·V_M,t, O_t / p^g_M)     M con que los dueños contratan horas
           H^C_t = p^g_M·C_t                          horas que contratan los dueños
           H^U_t = O_t − H^C_t                        horas que contrata el programa
           G^U_t = H^U_t / p^g_M
           D^f_M,t = min(D_M,t, k_M·V_M,t − C_t)
           D^g_M,t = D_M,t − D^f_M,t
           S^u_M,t = k_M·V_M,t − C_t − D^f_M,t
           V_M,t − V_M,t−1 = G^U_t − D^f_M,t

(M3), (M6), (M9′) y H^D_t son las mismas. H^C_t no es una columna del CSV: es
F(ρ_t)·U_t − H^U_t. Las cuentas suponen ρ_t ≤ 1, o sea H_M,t = 1. Un ρ_t de hasta 1 + 10⁻¹²
cuenta como 1, porque es redondeo de (M6): el programa sigue con estas mismas cuentas, y ρ_t,
p^f_M,t y e_t quedan como salen de (M6). Con un ρ_t mayor el programa se detiene.

## 8. Qué combinaciones son un caso del modelo

- Las dos provincias prendidas a la vez, no.
- Con la provincia emisora prendida hay que dar una sola forma de obligación: T̄ o θ_P.
- G^X distinto de cero: sólo con la provincia emisora prendida y n = 0.
- cupo: sólo con la provincia emisora prendida, con n = 0 o n = 1.
- regla_m y piso = 1: sólo con la provincia emisora prendida y n = 0.
- circ mayor que cero: sólo con la provincia emisora prendida, obligación fija y n = 0, y sin
  G^X, cupo, regla_m ni piso.

Con cualquier otra combinación el programa da un error antes de calcular nada.

## 9. Cómo se resuelve cada período

**Los pesos.** Dado V_t, las demás incógnitas simultáneas salen de (2), (4) o (4′), (5) o
(5′), G_t = D^g_t, el impuesto nacional, (P1) y (P2). El V_t del período es la única raíz de

    f(V) = V − V_t−1 − (G + D^P − T − T^P)

que es (1″) escrita como f(V) = 0; con la provincia usuaria apagada, D^P = T^P = 0 y es (1).
f es continua y creciente. El programa la resuelve por bisección:

- parte del intervalo que va de V_t−1 − m a V_t−1 + m, con m = |f(V_t−1)| + 1, y duplica m,
  hasta 200 veces, mientras f no sea negativa en el extremo de abajo y positiva en el otro;
- lo parte por el punto medio hasta que los dos extremos son números consecutivos de la
  computadora. Si en algún punto medio f da exactamente cero, V_t es ese punto;
- si no, V_t es el extremo en que |f| es menor, y el de abajo si son iguales.

El error en V queda por debajo de 10⁻¹². Las demás incógnitas simultáneas se calculan con ese
V_t. Qué extremo se toma decide el último dígito de V_t, y por eso puede correr en uno el
período en que una corrida cumple el criterio de reposo.

Con n = 1, f es creciente mientras k·(c − θ) < 1, con c = θ·e_t·F(ρ_t)·p_t / p^g_M; si no se
cumple, el programa se detiene. La condición se comprueba así, con F(ρ_t), también cuando hay
cupo.

**La M.** Las simultáneas son lineales por tramos en V_M y se resuelven en forma exacta. Con
A = V_M,t−1 + G^U_t + G^X:

- si H_M,t = 0, nadie compra M en la reventa y V_M,t = A;
- si H_M,t = 1, V_M,t = A / (1 + k_M) cuando con ese valor k_M·V_M,t ≤ D_M,t, y
  V_M,t = A − D_M,t cuando no.

Con circ > 0 y A = V_M,t−1 + O_t / p^g_M, vale la primera de estas tres que cumpla su
condición:

1. V_M,t = A / (1 + k_M), si k_M·V_M,t − C_t ≤ D_M,t;
2. V_M,t = (A − D_M,t) / (1 + circ·k_M), si circ·k_M·V_M,t ≤ O_t / p^g_M;
3. V_M,t = A − D_M,t − O_t / p^g_M.

## 10. El estado inicial, los cambios de parámetros y cómo se prende una provincia

El estado inicial, que es el período 0, es el de Levey (2025): todas las variables en cero,
también p y D, salvo p^f = 3 y D^f = D^g = 1. Las cinco variables derivadas del final de la
sección 4 se calculan para el período 0 con esos valores y con los parámetros con que empieza
la corrida: Y = 2, U = 0, E = a, w_f = 1/3 y w_g = 1 / p^g.

Los parámetros pueden cambiar durante una corrida. Un cambio fijado para el período t rige
desde ese período inclusive. Una corrida también puede arrancar del último período de otra,
con todas sus variables: ese período pasa a ser su período 0, y las cinco variables derivadas
se vuelven a calcular con los parámetros con que empieza la corrida nueva (E y w_g cambian
sólo si cambian a o p^g). El modelo no cambia variables del estado en medio de una corrida;
la única corrida del paquete que lo hace, G5, está descrita en `LEEME.md`.

La provincia usuaria prendida no hace nada mientras τ = 0 y la caja esté vacía. En el primer
período con τ > 0 cobra; gasta desde el siguiente.

La provincia emisora se prende en un período t en que su precio de reventa del período
anterior es cero. En ese período arranca con V_M,t−1 = 0, p^f_M,t−1 = ρ₀·p^g_M y los
desequilibrios de t − 1 en cero. Entonces p^f_M,t = ρ₀·p^g_M.

## 11. El piso numérico y cuándo se corta una corrida

p^f_M no baja de 10⁻¹²·p^g_M, o sea ρ no baja de 10⁻¹². Si ρ pasa 1000 períodos seguidos en
ese piso, la corrida termina en el milésimo, que queda como su último período: la M no tiene
valor de reposo. No es un error del programa.

Los criterios con que `replica.py` decide que una corrida llegó al reposo, o que no llega,
están en `LEEME.md`.

## 12. El reposo

En reposo no cambian los pesos del sector privado, la M en circulación ni los precios. De
esas condiciones salen las fórmulas con las que `replica.py` compara cada simulación. Todas
suponen que el límite del gasto nacional alcanza para menos horas que las que la Nación
tendría que comprar con pleno empleo, g^l < θ·a, salvo la primera.

**Sin escasez de pesos** (sin límite, o g^l ≥ θ·a) y con salario privado flexible:

    E = a;  U = 0;  p^f = p^g;  V = (a / p^g)·(1 − θ) / k

**Con escasez y salario privado flexible** (φ⁺ > 0): el salario baja hasta que todas las
horas se venden.

    E = a;  U = 0;  p^f = p^g·[θ / (1 − θ)]·(a − g^l) / g^l

**Con escasez y salario privado rígido** (φ⁺ = 0): el precio privado queda donde estaba, y
el reposo depende de ese precio.

    E = g^l·[1 + (p^f / p^g)·(1 − θ) / θ];  U = a − E;  V = (g^l / p^g)·(1 − θ) / (θ·k)

Si se parte del reposo sin escasez, p^f = p^g, y entonces

    E₀ = g^l / θ;  U₀ = a − E₀

Las fórmulas que siguen son para ese caso: salario rígido y p^f = p^g.

**Provincia usuaria.** Las horas que contrata la provincia son p^f·D^P = τ·E.

    x = 0:  E = E₀                   la provincia no agrega horas: cambia quién las compra
    x = 1:  E = E₀ / (1 − τ)
    U = a − E

**Provincia emisora, n = 0.** Sea S lo que absorbe la obligación y Q lo que entrega la
provincia, las dos en horas:

    S = T̄·p^g_M (obligación fija)  o  θ_P·E₀ (proporcional);   Q = U₀ + G^X·p^g_M

En todos los casos E = E₀, U = U₀ y e = ρ·p^g_M / p^f.

    Si S > Q:   ρ = 1;  H^U = U₀;  H^D = S − Q;  V_M = (U₀ / p^g_M + G^X) / k_M

    Si S < Q:
      fija, se ofrecen todos:      no hay reposo. V_M crece Q / p^g_M − T̄ por período y ρ cae al piso.
      fija, con descuento:         ρ = (T̄ − G^X)·p^g_M / U₀;  H^U = (T̄ − G^X)·p^g_M;  H^D = 0;  V_M = T̄ / k_M
                                   (si G^X ≥ T̄, tampoco hay reposo: ρ cae al piso)
      proporcional:                ρ = S / Q;  H^U = U₀;  H^D = 0;  V_M = (U₀ / p^g_M + G^X) / k_M

    Si S = Q, el valor de la M queda indeterminado: depende de aquel con que arranca.

**Provincia emisora, n = 1**, cuando se ofrecen todos. El programa le saca horas a la
economía en pesos, porque su ingreso paga el impuesto nacional:

    fija, con T̄·p^g_M > U₀:   U = T̄·p^g_M;  E = a − U;  ρ = 1 − U₀ / (T̄·p^g_M);  H^U = U;  H^D = 0;  V_M = T̄ / k_M
    fija, si no:               no hay reposo. E = E₀, U = U₀, ρ cae al piso y V_M crece U₀ / p^g_M − T̄ por período.
    proporcional:              E = E₀ / (1 + θ_P);  U = a − E;  ρ = θ_P·E / U;  H^U = U;  H^D = 0;  V_M = U / (p^g_M·k_M)

Con obligación fija, la simulación llega a ese reposo sólo si el valor de la M se ajusta
despacio; con un ajuste más rápido oscila sin llegar (paso `estabilidad` de `LEEME.md`).

**Con circ > 0**, obligación fija y n = 0. La paridad pide una obligación menor:

    Si T̄·p^g_M > (1 − circ)·U₀:   ρ = 1;  H^U = (1 − circ)·U₀;  H^C = circ·U₀;
                                   H^D = T̄·p^g_M − (1 − circ)·U₀;  V_M = U₀ / (p^g_M·k_M)

**Salario privado flexible con la provincia emisora** (φ⁺ > 0, obligación fija, n = 0, sin
la variante del piso): las horas vuelven a venderse todas por pesos, el programa queda sin
horas que contratar y los contribuyentes consiguen toda la M trabajando para la provincia.

    E = a;  U = 0;  p^f = p^g·[θ / (1 − θ)]·(a − g^l) / g^l;  ρ = 1;  e = p^g_M / p^f;  H^U = 0;  H^D = T̄·p^g_M

## 13. Equivalencias con la notación del artículo

El artículo escribe los precios como salarios por hora.

| En el artículo | En este documento y en el programa |
|---|---|
| w_f, salario privado | 1 / p^f; columna `wf` |
| w_g, salario que paga la Nación | 1 / p^g; columna `wg` |
| w_M, salario del programa | 1 / p^g_M |
| g, horas que compra la Nación como máximo | g^l; parámetro `gl` |
| T_N, recaudación de la Nación | T |
| φ, velocidad de ajuste del salario privado | φ⁻ y φ⁺ |
| ρ, valor del salario del programa frente al salario en pesos | ρ; columna `rho` |
| e, tipo de cambio en pesos por unidad | (1 − θ)·e con n = 0; e con n = 1 |
| θ_P, alícuota de la obligación proporcional sobre el ingreso en pesos | (1 − θ)·θ_P con n = 0; θ_P con n = 1; parámetro `thetaP` |
| X, moneda ofrecida en reventa que no encontró comprador | S^u_M; columna `SuM` |
| m, margen de la regla de la obligación | parámetro `regla_m` |
| c, fracción de la moneda ofrecida en reventa que se gasta en contratar horas del pool | parámetro `circ` |

La columna `e` es el precio de la M en pesos antes del impuesto nacional. El ingreso en pesos
lo paga; el ingreso en M, con n = 0, no. Por eso el tipo de cambio que deja lo mismo en la
mano es (1 − θ)·e con n = 0, y e con n = 1. `LEEME.md` lo llama `e_neto`. La alícuota de la
obligación proporcional se convierte con ese mismo tipo de cambio, y por eso la del artículo
es (1 − θ)·θ_P con n = 0: la corrida D9, con `thetaP` = 0,4 y θ = 0,2, es la de θ_P = 0,32.

Con ρ ≤ 1, (M9′) da D^ū_M = (H^D / p^g_M)·(1 − ρ), y (M6) es la ecuación de ajuste del valor
de la moneda que escribe el artículo:

    ρ_t = ρ_t−1·exp{φ_M·[w_M·H^D_t−1·(1 − ρ_t−1) − X_t−1]}

## Referencia

Levey, S. (2025). Modeling monopoly money: The Neochartalist theory of the price level. *PSL
Quarterly Review*, *78*(314), 309–332. https://doi.org/10.13133/2037-3643/18560
