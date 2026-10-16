from machine import Pin
import time

rojo     = Pin(25, Pin.OUT)
amarillo = Pin(26, Pin.OUT)
verde    = Pin(27, Pin.OUT)

def parpadear(led, segundos):
    led.on()
    time.sleep(segundos)
    led.off()
    time.sleep(segundos)

secuencia = [(rojo, 2), (amarillo, 1), (verde, 2)]

while True:
    for led, t in secuencia:
        parpadear(led, t)
        