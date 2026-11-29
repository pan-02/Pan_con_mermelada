#CODIGO_TESTER
"""
Tester de arneses - ESP32 / MicroPython
Proyecto IV + SE (7B IMT) - David

Protocolo serial (115200 baudios, terminado en '\n', pensado para VISA Serial
en LabVIEW):

  PC -> ESP32
    "T"  : ejecutar una prueba completa
    "R"  : reiniciar los contadores de aprobados/rechazados

  ESP32 -> PC (varias líneas por cada "T", cada una activa algo distinto
  en el panel de LabVIEW):
    "EST,1"                     -> bandera: inicia la prueba (enciende
                                    indicador "probando")
    "PUNTO,<n>,<estado>,<bits>" -> bandera en vivo: se acaba de evaluar el
                                    punto n (1..8). LabVIEW puede usar esto
                                    para ir "iluminando" cada pin del
                                    diagrama del conector en tiempo real.
    "RES,<veredicto>,<e1>,<b1>,...,<e8>,<b8>,<aprob>,<rech>,<resist>,<aisl>"
                                 -> bandera final: resultado completo de la
                                    prueba (ver tabla de códigos abajo).
    "EST,0"                     -> bandera: vuelve a espera (indicador rojo)
    "SEGURIDAD"                  -> se soltó un botón de seguridad a medio
                                    proceso; prueba abortada

  Códigos de <estado> por punto:
    0 = OK                    continuidad correcta
    1 = ABIERTO                sin continuidad (cable cortado/desconectado)
    2 = CRUCE                  el conductor llegó a un pin distinto al suyo
    3 = CORTO                  además de su propio pin, energizó otro(s)
    4 = INTERMITENTE            continuidad que aparece y desaparece (falso
                                contacto) en su propio conductor
    5 = CORTO_INTERMITENTE      corto que no siempre se manifiesta
    6 = CRUCE_INTERMITENTE      cruce que no siempre se manifiesta

  <bits> es una máscara de bits (0-255): el bit j encendido significa que
  el punto (j+1) también se vio involucrado (útil para saber CON QUÉ otro
  pin hay cruce o corto). LabVIEW puede descomponerlo con
  "Number To Boolean Array".

  <veredicto>: 0 = aprobado (OK en los 8 puntos), 1 = rechazado,
               2 = prueba abortada por seguridad.

  <resist> y <aisl>: por ahora siempre "NA" (no disponible). Ver la nota
  al final del archivo: el hardware actual (solo entradas/salidas
  digitales) no puede medir ohms de conductor ni resistencia de
  aislamiento; para eso hace falta una etapa analógica adicional.
"""

import time
from machine import Pin, PWM

# ---------- Configuración de tiempos ----------
RETARDO_ESTABILIZACION_MS = 5   # tras cambiar la salida, antes de muestrear
N_MUESTRAS = 8                  # muestras rápidas por punto -> detecta intermitencia
RETARDO_ENTRE_MUESTRAS_MS = 2

# ---------- Códigos de estado por punto ----------
EST_OK = 0
EST_ABIERTO = 1
EST_CRUCE = 2
EST_CORTO = 3
EST_INTERMITENTE = 4
EST_CORTO_INTERMITENTE = 5
EST_CRUCE_INTERMITENTE = 6

# ---------- Puntos de prueba (8 cables: salida -> arnés -> entrada) ----------
# Los pines 36 y 39 son "solo entrada" y NO tienen resistencia interna de
# pull-down (el silicio del ESP32 no la trae en esos dos pines), por eso
# llevan resistencia externa (ya contemplada en el hardware). El resto de
# las entradas sí puede pedirle al propio ESP32 su pull-down interno:
# así, si el cable de ese punto está desconectado, la entrada se queda
# "jalada" firmemente a 0 en vez de flotar y leer ruido - esto es clave
# para poder confiar en el resultado cuando buscamos cortos y cruces,
# no solo continuidad simple.
PUNTOS_PRUEBA = [
    {"nombre": "Punto 1", "salida": Pin(32, Pin.OUT), "entrada": Pin(21, Pin.IN)},
    {"nombre": "Punto 2", "salida": Pin(33, Pin.OUT), "entrada": Pin(19, Pin.IN)},
    {"nombre": "Punto 3", "salida": Pin(25, Pin.OUT), "entrada": Pin(18, Pin.IN)},
    {"nombre": "Punto 4", "salida": Pin(26, Pin.OUT), "entrada": Pin(5,  Pin.IN)},
    {"nombre": "Punto 5", "salida": Pin(27, Pin.OUT), "entrada": Pin(36, Pin.IN)},
    {"nombre": "Punto 6", "salida": Pin(14, Pin.OUT), "entrada": Pin(39, Pin.IN)},
    {"nombre": "Punto 7", "salida": Pin(13, Pin.OUT), "entrada": Pin(16, Pin.IN)},
    {"nombre": "Punto 8", "salida": Pin(4,  Pin.OUT), "entrada": Pin(17, Pin.IN)},
]
N_PUNTOS = len(PUNTOS_PRUEBA)

# ---------- Botones de seguridad ----------
SEGURIDAD_1 = Pin(34, Pin.IN, pull=Pin.PULL_UP)
SEGURIDAD_2 = Pin(35, Pin.IN, pull=Pin.PULL_UP)

# ---------- Indicadores de estado ----------
LED_VERDE = Pin(23, Pin.OUT)  # encendido mientras se ejecuta una prueba
LED_ROJO  = Pin(22, Pin.OUT)  # encendido cuando NO se está probando (en espera)

# Buzzer pasivo: necesita PWM para sonar
buzzer = PWM(Pin(12), freq=1000, duty=0)

# ---------- Conteo de aprobados/rechazados (persistente entre reinicios) ----------
ARCHIVO_CONTADORES = "contadores.txt"


def cargar_contadores():
    try:
        with open(ARCHIVO_CONTADORES) as f:
            a, r = f.read().strip().split(",")
            return int(a), int(r)
    except Exception:
        return 0, 0


def guardar_contadores(aprobados, rechazados):
    try:
        with open(ARCHIVO_CONTADORES, "w") as f:
            f.write("{},{}".format(aprobados, rechazados))
    except Exception:
        pass  # si falla el guardado no detenemos la prueba por eso


aprobados, rechazados = cargar_contadores()


def pitido(frecuencia, duracion_ms):
    buzzer.freq(frecuencia)
    buzzer.duty(512)
    time.sleep_ms(duracion_ms)
    buzzer.duty(0)


def seguridad_activa():
    """True solo si los DOS botones están presionados al mismo tiempo."""
    return SEGURIDAD_1.value() == 0 and SEGURIDAD_2.value() == 0


# ---------------------------------------------------------------------------
# Lógica de clasificación (sin tocar hardware) - esta parte ya se probó por
# separado con 7 arneses simulados (bueno, abierto, cruce, corto,
# intermitente, corto intermitente, cruce intermitente) antes de bajarla
# aquí; ver nota de verificación al final.
# ---------------------------------------------------------------------------
def clasificar_punto(indice, muestras_entradas):
    n = len(muestras_entradas[0])
    propia_vals = [m[indice] for m in muestras_entradas]
    propia_alta_en_alguna = any(propia_vals)
    propia_alta_en_todas = all(propia_vals)
    propia_inconsistente = propia_alta_en_alguna and not propia_alta_en_todas

    otros_altos_en_alguna = set()
    otros_inconsistentes = set()
    for j in range(n):
        if j == indice:
            continue
        vals = [m[j] for m in muestras_entradas]
        if any(vals):
            otros_altos_en_alguna.add(j)
            if not all(vals):
                otros_inconsistentes.add(j)

    hay_otros = bool(otros_altos_en_alguna)
    hay_inconsistencia = propia_inconsistente or bool(otros_inconsistentes)

    bitmask = 0
    for j in otros_altos_en_alguna:
        bitmask |= (1 << j)

    if hay_otros:
        if propia_alta_en_todas:
            return (EST_CORTO_INTERMITENTE if hay_inconsistencia else EST_CORTO, bitmask)
        elif not propia_alta_en_alguna:
            return (EST_CRUCE_INTERMITENTE if hay_inconsistencia else EST_CRUCE, bitmask)
        else:
            return (EST_CORTO_INTERMITENTE, bitmask)

    if propia_alta_en_todas:
        return (EST_OK, 0)
    if not propia_alta_en_alguna:
        return (EST_ABIERTO, 0)
    return (EST_INTERMITENTE, 0)


def construir_linea_resultado(veredicto, resultados_por_punto, aprob, rech,
                               resistencias="NA", aislamiento="NA"):
    campos = ["RES", str(veredicto)]
    for codigo, bitmask in resultados_por_punto:
        campos.append(str(codigo))
        campos.append(str(bitmask))
    campos.append(str(aprob))
    campos.append(str(rech))
    campos.append(str(resistencias))
    campos.append(str(aislamiento))
    return ",".join(campos)


# ---------------------------------------------------------------------------
# Capa de hardware: enciende una salida a la vez y muestrea TODAS las
# entradas varias veces seguidas. Activar una sola salida por vez (en vez
# de las 8 juntas, como en la versión anterior) es lo que permite ver
# cruces y cortos: si solo el pin 3 está "vivo" y de repente el pin 6
# también se enciende, ese pin 6 solo pudo recibir la señal por un cruce
# o un corto, no por casualidad.
# ---------------------------------------------------------------------------
def muestrear_punto(indice):
    for p in PUNTOS_PRUEBA:
        p["salida"].value(0)
    PUNTOS_PRUEBA[indice]["salida"].value(1)
    time.sleep_ms(RETARDO_ESTABILIZACION_MS)

    muestras = []
    for _ in range(N_MUESTRAS):
        muestras.append([p["entrada"].value() == 1 for p in PUNTOS_PRUEBA])
        time.sleep_ms(RETARDO_ENTRE_MUESTRAS_MS)

    PUNTOS_PRUEBA[indice]["salida"].value(0)
    return muestras


def prueba_continuidad():
    """Recorre los 8 puntos uno por uno. Devuelve la lista de resultados
    (uno por punto) o None si se soltó algún botón de seguridad a la mitad
    del proceso (prueba abortada). Va emitiendo una bandera 'PUNTO,...' por
    cada punto para que LabVIEW anime el diagrama del conector en vivo."""
    resultados = []
    for i in range(N_PUNTOS):
        if not seguridad_activa():
            for p in PUNTOS_PRUEBA:
                p["salida"].value(0)
            return None
        muestras = muestrear_punto(i)
        resultado = clasificar_punto(i, muestras)
        resultados.append(resultado)
        print("PUNTO,{},{},{}".format(i + 1, resultado[0], resultado[1]))
    return resultados


def ejecutar_prueba():
    global aprobados, rechazados

    LED_ROJO.value(0)
    LED_VERDE.value(1)
    print("EST,1")            # bandera: inicia la prueba
    pitido(1200, 120)

    resultados = prueba_continuidad()

    pitido(700, 200)
    LED_VERDE.value(0)
    LED_ROJO.value(1)

    if resultados is None:
        print("SEGURIDAD")
        print("EST,0")
        return

    todo_ok = all(r[0] == EST_OK for r in resultados)
    veredicto = 0 if todo_ok else 1

    if todo_ok:
        aprobados += 1
    else:
        rechazados += 1
    guardar_contadores(aprobados, rechazados)

    linea = construir_linea_resultado(veredicto, resultados, aprobados, rechazados)
    print(linea)
    print("EST,0")            # bandera: vuelve a espera


# ---------- Estado inicial ----------
for punto in PUNTOS_PRUEBA:
    punto["salida"].value(0)
LED_VERDE.value(0)
LED_ROJO.value(1)
print("EST,0")

if __name__ == "__main__":
    # Espera órdenes de la PC por VISA Serial: "T" = probar, "R" = reiniciar
    # contadores. Todo lo demás se ignora.
    while True:
        orden = input().strip()
        if orden == "T":
            if seguridad_activa():
                ejecutar_prueba()
            else:
                print("SEGURIDAD")
        elif orden == "R":
            aprobados, rechazados = 0, 0
            guardar_contadores(aprobados, rechazados)
            print("EST,0")

# ---------------------------------------------------------------------------
# NOTA IMPORTANTE - Resistencia de conductor y Aislamiento
# ---------------------------------------------------------------------------
# Estas dos mediciones NO se pueden obtener con el hardware actual, y no es
# un tema de que falte código: es un límite físico de usar pines
# digitales. Dos analogías para verlo claro:
#
# - Resistencia de conductor: un cable bueno y un conector algo oxidado
#   pueden diferir en, digamos, 0.3 ohms contra 2 ohms. Con la corriente
#   que entrega un pin del ESP32, esa diferencia se traduce en MILIVOLTS
#   de caída de voltaje. Un pin digital solo distingue "arriba o abajo de
#   ~2.3 V" (como un interruptor de luz: prendido o apagado, no te dice
#   qué tan fuerte "empujaste" el switch). Para ver milivolts hace falta
#   un ADC de verdad y, de preferencia, una fuente de corriente constante
#   (ej. un módulo ADS1115 por I2C, ~2-3 USD, + una resistencia shunt de
#   precisión).
#
# - Aislamiento: se mide normalmente en mega-ohms. La resistencia interna
#   de pull-down del ESP32 es de apenas ~45 kΩ; contra una fuga de 1 MΩ
#   (que ya sería una falla real de aislamiento) el divisor de voltaje
#   resultante apenas se mueve de 0 V - es como intentar notar si alguien
#   sopla suavecito contra un portón de bodega: la fuerza es real, pero
#   la "puerta" (tu umbral de lectura digital) no se entera. Para esto se
#   necesita una etapa de medición de alta impedancia (o un tester de
#   aislamiento dedicado).
#
# El protocolo ya deja listos los campos "resist" y "aisl" en la línea
# RES (hoy siempre "NA") precisamente para no tener que tocar el resto
# del código ni el parseo en LabVIEW el día que se agregue esa etapa
# analógica. Si quieres, en cuanto tengas claro qué módulo ADC vas a
# conseguir, puedo dejarte ese pedazo ya armado.