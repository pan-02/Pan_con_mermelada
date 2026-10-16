from machine import Pin
import time

pines_led   = [25, 26, 27]
pines_boton = [18, 19, 21]

leds    = [Pin(p, Pin.OUT) for p in pines_led]
botones = [Pin(p, Pin.IN, Pin.PULL_UP) for p in pines_boton]

anterior = [1, 1, 1]    # 1 = botón suelto (por el pull-up)

while True:
    for i in range(3):
        actual = botones[i].value()
        if anterior[i] == 1 and actual == 0:      # acaba de presionarse
            leds[i].value(not leds[i].value())    # invierte el LED
            time.sleep_ms(50)                     # antirrebote
        anterior[i] = actual
    time.sleep_ms(10)
    