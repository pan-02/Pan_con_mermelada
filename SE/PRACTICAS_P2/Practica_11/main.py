from machine import Pin
import time

rojo     = Pin(13, Pin.OUT)
amarillo = Pin(12, Pin.OUT)
verde    = Pin(14, Pin.OUT)

def parpadear(led, segundos):
    led.on()
    time.sleep(segundos)
    led.off()

secuencia = [(rojo, 2), (amarillo, 2), (verde, 3)]

while True:
    for led, t in secuencia:
        parpadear(led, t)
        