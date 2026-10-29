from machine import Pin
import time

# Puntos de prueba: cada salida se conecta por el arnés a su entrada
PUNTOS_PRUEBA = [
    {"nombre": "Punto 1", "salida": Pin(4,  Pin.OUT), "entrada": Pin(34, Pin.IN)},
    {"nombre": "Punto 2", "salida": Pin(5,  Pin.OUT), "entrada": Pin(35, Pin.IN)},
    {"nombre": "Punto 3", "salida": Pin(18, Pin.OUT), "entrada": Pin(36, Pin.IN)},
    {"nombre": "Punto 4", "salida": Pin(19, Pin.OUT), "entrada": Pin(39, Pin.IN)},
]

# Indicadores físicos de continuidad
LED_CONTINUIDAD = [
    {"nombre": "LED Punto 1", "VERDE": Pin(13, Pin.OUT), "ROJO": Pin(12, Pin.OUT)},
    {"nombre": "LED Punto 2", "VERDE": Pin(14, Pin.OUT), "ROJO": Pin(27, Pin.OUT)},
    {"nombre": "LED Punto 3", "VERDE": Pin(26, Pin.OUT), "ROJO": Pin(25, Pin.OUT)},
    {"nombre": "LED Punto 4", "VERDE": Pin(33, Pin.OUT), "ROJO": Pin(32, Pin.OUT)},
]

# Botones de seguridad (movidos de 14 y 27, que ya usan los LEDs del Punto 2)
SEGURIDAD_1 = Pin(21, Pin.IN, pull=Pin.PULL_UP)
SEGURIDAD_2 = Pin(22, Pin.IN, pull=Pin.PULL_UP)

def prueba_continuidad():
    fallos = []                                   # números de punto sin continuidad

    for punto in PUNTOS_PRUEBA:
        punto["salida"].value(1)                  # activa todas las salidas
    time.sleep(0.1)                               # pausa para estabilizar

    for i, punto in enumerate(PUNTOS_PRUEBA):
        ok = punto["entrada"].value() == 1        # 1 = llegó la señal = hay continuidad
        LED_CONTINUIDAD[i]["VERDE"].value(1 if ok else 0)
        LED_CONTINUIDAD[i]["ROJO"].value(0 if ok else 1)
        if not ok:
            fallos.append(i + 1)                  # guarda el punto que falló

    for punto in PUNTOS_PRUEBA:
        punto["salida"].value(0)                  # deja las salidas apagadas
    return fallos

# Estado inicial: todo apagado
for punto in PUNTOS_PRUEBA:
    punto["salida"].value(0)

# Espera la orden "T" de la PC, prueba y responde OK o FAIL:puntos
while True:
    if input().strip() == "T" and SEGURIDAD_1.value() == 0 and SEGURIDAD_2.value() == 0:
        fallos = prueba_continuidad()
        print("OK" if not fallos else "FAIL:" + ",".join(map(str, fallos)))