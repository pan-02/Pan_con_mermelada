from machine import Pin, PWM
from time import sleep

# --- Teclado matricial ---
KEYS = [
    ['1','2','3','A'],
    ['4','5','6','B'],
    ['7','8','9','C'],
    ['*','0','#','D']
]

row_pins = [Pin(p, Pin.OUT) for p in (19,18,5,23)]
col_pins = [Pin(p, Pin.IN, Pin.PULL_UP) for p in (22,4,21,15)]

def leer_tecla():
    for i, fila in enumerate(row_pins):
        for r in row_pins:
            r.value(1)              # apaga todas las filas
        fila.value(0)               # activa solo la fila actual
            r.value(1)              # apaga todas las filas
        fila.value(0)               # activa solo la fila actual
        for j, col in enumerate(col_pins):
            if col.value() == 0:    # columna en 0 = tecla presionada
                sleep(0.02)         # antirrebote
            if col.value() == 0:    # columna en 0 = tecla presionada
                sleep(0.02)         # antirrebote
                return KEYS[i][j]
    return None

# --- Motores reductores con L293D ---
in1 = Pin(16, Pin.OUT)              # IN1 e IN3 (pines 2 y 10): sentido adelante
in2 = Pin(17, Pin.OUT)              # IN2 e IN4 (pines 7 y 15): sentido atrás
en = PWM(Pin(2), freq=1000)        # EN1 y EN2 (pines 1 y 9): PWM de velocidad

in1.value(1)                        # sentido fijo: adelante
in2.value(0)
en.duty(0)                          # los motores inician detenidos

n = ''                              # número que se va tecleando

while True:
    tecla = leer_tecla()
    if tecla:
        if tecla == '#':                          # confirma la velocidad tecleada
        if tecla == '#':                          # confirma la velocidad tecleada
            if n:
                vel = min(max(int(n), 0), 100)    # limita a 0-100 %
                en.duty(int(vel / 100 * 1023))    # aplica a ambos motores
                print("VELOCIDAD DE LOS MOTORES:", vel, "%")
            n = ''
        elif tecla == '*':                        # detiene ambos motores
            en.duty(0)
                vel = min(max(int(n), 0), 100)    # limita a 0-100 %
                en.duty(int(vel / 100 * 1023))    # aplica a ambos motores
                print("VELOCIDAD DE LOS MOTORES:", vel, "%")
            n = ''
        elif tecla == '*':                        # detiene ambos motores
            en.duty(0)
            n = ''
            print("MOTORES: ALTO")
        elif tecla.isdigit():                     # acumula los dígitos
            print("MOTORES: ALTO")
        elif tecla.isdigit():                     # acumula los dígitos
            n += tecla
            print("# VELOCIDAD:", n)
            print("# VELOCIDAD:", n)
        sleep(0.3)