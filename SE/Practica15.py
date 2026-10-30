import time
from machine import Pin

# Cada motor usa 2 pines del driver (L298N): el sentido de giro depende
# de cuál de los dos pines está en 1 y cuál en 0.
m1_a = Pin(26, Pin.OUT)
m1_b = Pin(27, Pin.OUT)
m2_a = Pin(14, Pin.OUT)
m2_b = Pin(12, Pin.OUT)

# Botones con resistencia pull-up interna: valen 1 en reposo y 0 al presionarlos,
# así no se necesitan resistencias externas.
btn_izq = Pin(32, Pin.IN, Pin.PULL_UP)
btn_der = Pin(33, Pin.IN, Pin.PULL_UP)


def mover(a, b):
    """Aplica el mismo estado a los 2 motores: (1,0) izquierda, (0,1) derecha, (0,0) paro."""
    m1_a.value(a)
    m1_b.value(b)
    m2_a.value(a)
    m2_b.value(b)


while True:
    if btn_izq.value() == 0 and btn_der.value() == 1:
        mover(1, 0)
        time.sleep(0.25)
                                 # giro izquierdo mientras se mantiene el botón
    elif btn_der.value() == 0 and btn_izq.value() == 1:
        mover(0, 1)
        time.sleep(0.25) 

    elif btn_izq.value() == 0 and btn_der.value() == 0:
        mover(0, 0)
        time.sleep(0.25)
               # giro derecho mientras se mantiene el botón      # sin botón presionado, los motores se detienen     # pausa corta para evitar rebotes del botón
    