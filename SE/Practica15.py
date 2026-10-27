from machine import Pin
from time import sleep_ms

# Cada motor usa 2 pines del driver (L298N): el sentido de giro depende
# de cuál de los dos pines está en 1 y cuál en 0.
m1_a = Pin(26, Pin.OUT)
m1_b = Pin(27, Pin.OUT)
m2_a = Pin(16, Pin.OUT)
m2_b = Pin(17, Pin.OUT)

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
    if btn_izq.value() == 0:
        mover(1, 0)      # giro izquierdo mientras se mantiene el botón
    elif btn_der.value() == 0:
        mover(0, 1)      # giro derecho mientras se mantiene el botón
    else:
        mover(0, 0)      # sin botón presionado, los motores se detienen
    sleep_ms(20)         # pausa corta para evitar rebotes del botón