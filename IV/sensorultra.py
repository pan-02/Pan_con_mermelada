# El sensor TRIG/ECHO no usa el protocolo I2C. GPIO22 y GPIO21 son los
# pines SCL/SDA habituales del ESP32, pero aquí se usan como GPIO normales.
from machine import Pin
import time


TRIGGER_PIN = 22
ECHO_PIN = 21
DISTANCIA_VACIO_CM = 20
DISTANCIA_LLENO_CM = 5
TIEMPO_MAXIMO_ECO_US = 30000

trigger = Pin(TRIGGER_PIN, Pin.OUT)
echo = Pin(ECHO_PIN, Pin.IN)


def medir_distancia_cm():
    trigger.value(0)
    time.sleep_us(2)
    trigger.value(1)
    time.sleep_us(10)
    trigger.value(0)

    inicio_espera = time.ticks_us()

    while echo.value() == 0:
        if time.ticks_diff(time.ticks_us(), inicio_espera) > TIEMPO_MAXIMO_ECO_US:
            return None

    inicio_echo = time.ticks_us()

    while echo.value() == 1:
        if time.ticks_diff(time.ticks_us(), inicio_echo) > TIEMPO_MAXIMO_ECO_US:
            return None

    duracion_echo = time.ticks_diff(time.ticks_us(), inicio_echo)
    distancia = duracion_echo / 58.0

    if distancia < 2.0 or distancia > DISTANCIA_VACIO_CM + 5.0:
        return None

    return distancia


while True:
    distancia = medir_distancia_cm()
    if distancia is None:
        print("Sin lectura del sensor")
    else:
        print("Distancia: %.1f cm" % distancia)
    time.sleep_ms(500)