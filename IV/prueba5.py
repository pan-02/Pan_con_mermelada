from machine import Pin
import time

#DECLARACIÓN DE PINES
TRIGGER_PIN = 4
ECHO_PIN = 5
DISTANCIA_VACIO_CM = 20
DISTANCIA_LLENO_CM = 5

trigger = Pin(TRIGGER_PIN, Pin.OUT)
echo = Pin(ECHO_PIN, Pin.IN)

def medir_distancia_cm():
    trigger.value(0)
    time.sleep_us(2)
    trigger.value(1)
    time.sleep_us(10)
    trigger.value(0)

    duracion_us = time.ticks_us()
    duracion_echo = 0

    while echo.value() == 0:
        if time.ticks_diff(time.ticks_us(), duracion_us) > 30000:
            return None

    inicio_echo = time.ticks_us()

    while echo.value() == 1:
        if time.ticks_diff(time.ticks_us(), inicio_echo) > 30000:
            return None

    duracion_echo = time.ticks_diff(time.ticks_us(), inicio_echo)
    distancia = duracion_echo / 58.0

    if distancia < 2.0 or distancia > DISTANCIA_VACIO_CM + 5.0:
        return None

    return distancia

def porcentaje_llenado():
    distancia = medir_distancia_cm()
    if distancia is None:
        return None
    porcentaje = (DISTANCIA_VACIO_CM - distancia) / (DISTANCIA_VACIO_CM - DISTANCIA_LLENO_CM) * 100
    return max(0, min(100, porcentaje))  # Limita el porcentaje entre 0 y 100

def bomba(encendida):
    if encendida:
        Pin(2, Pin.OUT).value(1)  # Enciende la bomba
        #Pin(2, Pin.OUT).value(0)  # Asegura que el pin esté en alto
    else:
        Pin(2, Pin.OUT).value(0)  # Apaga la bomba
        #Pin(2, Pin.OUT).value(1)  # Asegura que el pin esté en bajo


while True:
    dato = input()
    if dato == "AUTOMATICO":
        distancia = medir_distancia_cm()
        if distancia is not None:
            porcentaje = porcentaje_llenado()
            print(porcentaje)
            if distancia <= DISTANCIA_LLENO_CM:
                bomba(True)
            elif distancia == DISTANCIA_LLENO_CM:
                bomba(False)
    
    elif dato == "MANUAL":
        porcentaje = porcentaje_llenado()
        print(porcentaje)

    elif dato == "APAGADO":
        bomba(False)


