from machine import Pin
import time


# Configuracion de pines
TRIGGER_PIN = 18
ECHO_PIN = 19
RELAY_PIN = 23

# Medidas que debes ajustar para tu tanque
DISTANCIA_VACIO_CM = 30.0
DISTANCIA_LLENO_CM = 5.0

# Histéresis: evita encendidos y apagados constantes
DISTANCIA_ENCENDER_CM = 20.0
DISTANCIA_APAGAR_CM = 8.0

# Tiempo máximo permitido para llenar el tanque
TIEMPO_MAXIMO_MS = 60000
INTERVALO_LECTURA_MS = 500

trigger = Pin(TRIGGER_PIN, Pin.OUT)
echo = Pin(ECHO_PIN, Pin.IN)
bomba = Pin(RELAY_PIN, Pin.OUT)

bomba_activa_baja = True
bomba_encendida = False
inicio_llenado = None


def configurar_bomba(encendida):
    global bomba_encendida
    if bomba_activa_baja:
        bomba.value(0 if encendida else 1)
    else:
        bomba.value(1 if encendida else 0)
    bomba_encendida = encendida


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


def obtener_distancia_promedio(muestras=5):
    lecturas = []

    for _ in range(muestras):
        distancia = medir_distancia_cm()
        if distancia is not None:
            lecturas.append(distancia)
        time.sleep_ms(20)

    if not lecturas:
        return None

    lecturas.sort()
    return lecturas[len(lecturas) // 2]


def calcular_porcentaje(distancia):
    recorrido = DISTANCIA_VACIO_CM - DISTANCIA_LLENO_CM
    porcentaje = (DISTANCIA_VACIO_CM - distancia) * 100.0 / recorrido
    return max(0.0, min(100.0, porcentaje))


configurar_bomba(False)

while True:
    distancia = obtener_distancia_promedio()

    if distancia is None:
        configurar_bomba(False)
        inicio_llenado = None
        print("Sensor sin lectura")
    else:
        nivel = calcular_porcentaje(distancia)
        print("Distancia: %.1f cm | Nivel: %.1f %% " % (distancia, nivel))

        if not bomba_encendida and distancia >= DISTANCIA_ENCENDER_CM:
            configurar_bomba(True)
            inicio_llenado = time.ticks_ms()
            print("Bomba encendida")

        elif bomba_encendida and distancia <= DISTANCIA_APAGAR_CM:
            configurar_bomba(False)
            inicio_llenado = None
            print("Tanque lleno")

        if bomba_encendida and inicio_llenado is not None:
            tiempo_llenado = time.ticks_diff(time.ticks_ms(), inicio_llenado)
            if tiempo_llenado >= TIEMPO_MAXIMO_MS:
                configurar_bomba(False)
                inicio_llenado = None
                print("Detencion por seguridad")

    time.sleep_ms(INTERVALO_LECTURA_MS)