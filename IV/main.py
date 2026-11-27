from machine import Pin
import time
import sys
import select

# --- Configuración ---
TRIGGER_PIN = 22
ECHO_PIN = 21
BOMBA_PIN = 2
BUZZER_PIN = 23
BOTON_BOMBA = 35

DISTANCIA_VACIO_CM = 20
DISTANCIA_LLENO_CM = 5
TIEMPO_MAXIMO_ECO_US = 30000
INTERVALO_MEDICION_MS = 500  # cada cuánto se mide y se manda el dato

buzzer_pin = Pin(BUZZER_PIN, Pin.OUT, value=0)
trigger = Pin(TRIGGER_PIN, Pin.OUT)
echo = Pin(ECHO_PIN, Pin.IN)
bomba_pin = Pin(BOMBA_PIN, Pin.OUT)  # se crea una sola vez, no en cada llamada
boton_bomba = Pin(BUZZER_PIN, Pin.IN_PULLUP)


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


def calcular_porcentaje(distancia):
    # Ya NO vuelve a medir: recibe la distancia que ya mediste una vez
    porcentaje = (DISTANCIA_VACIO_CM - distancia) / (DISTANCIA_VACIO_CM - DISTANCIA_LLENO_CM) * 100
    return max(0, min(100, porcentaje))


def bomba(encendida):
    bomba_pin.value(1 if encendida else 0)


# --- Lectura no bloqueante del puerto serial (no usa input()) ---
modo = "APAGADO"
buffer_entrada = ""


def revisar_comandos():
    global modo, buffer_entrada
    while select.select([sys.stdin], [], [], 0)[0]:
        caracter = sys.stdin.read(1)
        if caracter == "\n":
            comando = buffer_entrada.strip()  # limpia espacios y el \r sobrante
            if comando in ("AUTOMATICO", "MANUAL", "APAGADO") and comando != modo:
                modo = comando
                if modo != "AUTOMATICO":
                    bomba(False)  # reacciona de inmediato, no espera al siguiente ciclo
            buffer_entrada = ""
        else:
            buffer_entrada += caracter


# --- Ciclo principal ---
ultimo_tiempo = time.ticks_ms()

while True:
    revisar_comandos()  # nunca bloquea, revisa si llegó un comando nuevo

    if time.ticks_diff(time.ticks_ms(), ultimo_tiempo) >= INTERVALO_MEDICION_MS:
        ultimo_tiempo = time.ticks_ms()

        if modo == "AUTOMATICO":
            distancia = medir_distancia_cm()
            if distancia is not None:
                print(calcular_porcentaje(distancia))
                if distancia > DISTANCIA_LLENO_CM:
                    bomba(True)   # todavía no llega al nivel lleno: sigue llenando
                    buzzer_pin.value(0)
                else:
                    bomba(False)  # ya alcanzó el nivel lleno: apaga la bomba
                    buzzer_pin.value(1)

        elif modo == "MANUAL":
            distancia = medir_distancia_cm()
            if distancia is not None:
                print(calcular_porcentaje(distancia))
                if boton_bomba == 0:
                    bomba(True)
                else:
                    bomba(False)

        elif modo == "APAGADO":
            bomba(False)

    time.sleep_ms(20)  # pausa corta, solo para no saturar el CPU