from machine import Pin
import time

pines_led = [13, 12, 14, 27, 26]
leds = [Pin(p, Pin.OUT) for p in pines_led]

boton_sube = Pin(25, Pin.IN, pull=Pin.PULL_UP)
boton_baja = Pin(33, Pin.IN, pull=Pin.PULL_UP)

conteo = 0

while True:
    if boton_sube.value() == 0 and conteo < len(leds):
        conteo += 1
        time.sleep(0.2)
    if boton_baja.value() == 0 and conteo > 0:
        conteo -= 1
        time.sleep(0.2)

    for i in range(len(leds)):
        leds[i].value(1 if i < conteo else 0)