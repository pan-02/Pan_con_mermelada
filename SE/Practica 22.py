from machine import Pin
from time import sleep, sleep_us

# Mapa del teclado matricial 4x4
KEYS = [
    ['1','2','3','A'],
    ['4','5','6','B'],
    ['7','8','9','C'],
    ['*','0','#','D']
]

# Teclado: filas como salida y columnas como entrada con pull-up
row_pins = [Pin(p, Pin.OUT) for p in (19, 18, 5, 23)]
col_pins = [Pin(p, Pin.IN, Pin.PULL_UP) for p in (22, 4, 21, 15)]

# Driver DRV8825 en pines que no usa el teclado
step = Pin(26, Pin.OUT)
dir_ = Pin(25, Pin.OUT)
en = Pin(27, Pin.OUT)

en.value(0)    # EN en 0 mantiene el driver habilitado
dir_.value(1)  # Sentido de giro (cámbialo a 0 para invertirlo)

PASOS_VUELTA = 200  # NEMA 17 en paso completo (3200 si usas 1/16)

def leer_tecla():
    # Activa una fila a la vez (en 0) y revisa si alguna columna se va a 0
    for i, fila in enumerate(row_pins):
        for r in row_pins:
            r.value(1)
        fila.value(0)
        for j, col in enumerate(col_pins):
            if col.value() == 0:
                sleep(0.02)  # anti-rebote
                return KEYS[i][j]
    return None

def mover(pasos):
    # Cada pulso en STEP hace que el motor avance un paso
    for _ in range(pasos):
        step.value(1)
        sleep_us(1000)
        step.value(0)
        sleep_us(1000)

dato = ""  # Aquí se acumulan los dígitos del ángulo

while True:
    tecla = leer_tecla()

    if tecla:
        if tecla == '#':
            # '#' confirma: convierte el ángulo escrito en pasos y mueve el motor
            if dato:
                angulo = int(dato)
                pasos = int(angulo * PASOS_VUELTA / 360)
                mover(pasos)
                print("Angulo:", angulo)
            dato = ""
        elif tecla == '*':
            # '*' borra lo escrito por si te equivocas
            dato = ""
        elif tecla.isdigit():
            # Solo se guardan números; las letras A-D se ignoran
            dato += tecla

        sleep(0.3)  # Evita leer la misma pulsación varias veces