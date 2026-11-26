from machine import Pin
from time import sleep

KEYS = [
    ['1','2','3','A'],
    ['4','5','6','B'],
    ['7','8','9','C'],
    ['*','0','#','D']
]

# Ajusta estos pines a los que tengas libres
row_pins = [Pin(p, Pin.OUT) for p in (15, 2, 4, 16)]
col_pins = [Pin(p, Pin.IN, Pin.PULL_UP) for p in (17, 5, 18, 19)]

def leer_tecla():
    for i, fila in enumerate(row_pins):
        for r in row_pins:
            r.value(1)
        fila.value(0)
        for j, col in enumerate(col_pins):
            if col.value() == 0:
                sleep(0.02)  # mini anti-rebote
                return KEYS[i][j]
    return None

while True:
    tecla = leer_tecla()
    if tecla:
        print("Tecla:", tecla)
        sleep(0.3)