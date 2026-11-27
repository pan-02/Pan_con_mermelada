#CODIGO_TESTER
import time
from machine import Pin, PWM

# ---------- Puntos de prueba (8 cables: salida -> arnés -> entrada) ----------
# Los pines 36 y 39 son "solo entrada" y no tienen resistencia interna de
# ESP32, por eso van sin "pull": llevan resistencia externa (ya contemplada
# en el hardware).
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

# ---------- Botones de seguridad ----------
# OJO: el pin 4 original de SEGURIDAD_2 ahora es la Salida del Punto 8,
# por eso el segundo botón se movió al pin 15 (libre, sin chocar con el arnés).
SEGURIDAD_1 = Pin(34,  Pin.IN, pull=Pin.PULL_UP)
SEGURIDAD_2 = Pin(35, Pin.IN, pull=Pin.PULL_UP)

# ---------- Indicadores de estado ----------
LED_VERDE = Pin(23, Pin.OUT)  # encendido mientras se ejecuta una prueba
LED_ROJO  = Pin(22, Pin.OUT)  # encendido cuando NO se está probando (en espera)

# Buzzer pasivo: necesita PWM para sonar (a diferencia de uno activo, que
# suena solo con encenderlo/apagarlo)
buzzer = PWM(Pin(12), freq=1000, duty=0)


def pitido(frecuencia, duracion_ms):
    buzzer.freq(frecuencia)
    buzzer.duty(512)   # ~50% de ciclo útil = tono audible
    time.sleep_ms(duracion_ms)
    buzzer.duty(0)      # silencio


def seguridad_activa():
    """True solo si los DOS botones están presionados al mismo tiempo."""
    return SEGURIDAD_1.value() == 0 and SEGURIDAD_2.value() == 0


def prueba_continuidad():
    """Devuelve la lista de puntos fallidos, o None si se soltó algún
    botón de seguridad a la mitad del proceso (prueba abortada)."""
    for punto in PUNTOS_PRUEBA:
        punto["salida"].value(1)   # activa todas las salidas
    time.sleep(0.1)                 # pausa para estabilizar

    if not seguridad_activa():      # se soltó un botón durante la prueba
        for punto in PUNTOS_PRUEBA:
            punto["salida"].value(0)
        return None

    fallos = []  # números de punto sin continuidad
    for i, punto in enumerate(PUNTOS_PRUEBA):
        ok = punto["entrada"].value() == 1  # 1 = llegó la señal = hay continuidad
        if not ok:
            fallos.append(i + 1)

    for punto in PUNTOS_PRUEBA:
        punto["salida"].value(0)   # deja las salidas apagadas
    return fallos


def ejecutar_prueba():
    LED_ROJO.value(0)
    LED_VERDE.value(1)
    pitido(1200, 120)          # pitido de inicio

    fallos = prueba_continuidad()

    pitido(700, 200)           # pitido de fin
    LED_VERDE.value(0)
    LED_ROJO.value(1)
    return fallos


# ---------- Estado inicial ----------
for punto in PUNTOS_PRUEBA:
    punto["salida"].value(0)
LED_VERDE.value(0)
LED_ROJO.value(1)   # en espera: rojo encendido

# Espera la orden "T" de la PC y responde OK, FAIL:puntos o SEGURIDAD
while True:
    orden = input().strip()
    if orden == "T":
        if seguridad_activa():
            fallos = ejecutar_prueba()
            if fallos is None:
                print("SEGURIDAD")   # se soltó un botón a medio proceso
            else:
                print("OK" if not fallos else "FAIL:" + ",".join(map(str, fallos)))
        else:
            print("SEGURIDAD")