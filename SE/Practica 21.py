from machine import Pin, PWM
from time import sleep

# --- Teclado matricial ---
KEYS = [
    ['1','2','3','A'],
    ['4','5','6','B'],
    ['7','8','9','C'],
    ['*','0','#','D']
]

row_pins = [Pin(p, Pin.OUT) for p in (19, 18, 5, 23)]
col_pins = [Pin(p, Pin.IN, Pin.PULL_UP) for p in (17, 4, 16, 15)]

def leer_tecla():
    for i, fila in enumerate(row_pins):
        for r in row_pins:
            r.value(1)
        fila.value(0)
        for j, col in enumerate(col_pins):
            if col.value() == 0:
                sleep(0.02)
                return KEYS[i][j]
    return None

# --- Servo ---
servo = PWM(Pin(13), freq=50)  # GPIO36 no sirve: es solo entrada

n = ''

while True:
    tecla = leer_tecla()
    if tecla:
        if tecla == '#':
            if n:
                a = min(max(int(n), 0), 180)  # limita a 0-180°
                servo.duty(int(26 + a/180*102))
                print("ANGULO DEL SERVOMOTOR:", a)
            n = ''
        elif tecla.isdigit():
            n += tecla
            print("# ANGULO:", n)
        sleep(0.3)