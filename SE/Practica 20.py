from machine import Pin, PWM, ADC
from time import sleep

m1 = PWM(Pin(17), freq=1000)
m2 = PWM(Pin(16), freq=1000)
from machine import Pin, PWM
from time import sleep

# Mapa del teclado matricial 4x4
KEYS = [
    ['1','2','3','A'],
    ['4','5','6','B'],
    ['7','8','9','C'],
    ['*','0','#','D']
]

# Filas como salida y columnas como entrada con pull-up (igual que el código 1)
row_pins = [Pin(p, Pin.OUT) for p in (13, 12, 14, 27)]
col_pins = [Pin(p, Pin.IN, Pin.PULL_UP) for p in (26, 25, 33, 32)]

# Motores con PWM: los pines 25 y 26 ya los usa el teclado, por eso cambié a 18 y 19
m1 = PWM(Pin(18), freq=1000)
m2 = PWM(Pin(19), freq=1000)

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

dato = ""  # Aquí se van acumulando los dígitos de la velocidad

while True:
    tecla = leer_tecla()

    if tecla:
        if tecla == '#':
            # '#' confirma: convierte lo escrito en porcentaje (0-100)
            if dato:
                p = min(int(dato), 100)
                duty = int(p * 1023 / 100)  # Convierte el porcentaje a ciclo de trabajo
                m1.duty(duty)
                m2.duty(duty)
                print("Velocidad:", p, "%")
            dato = ""
        elif tecla == '*':
            # '*' borra lo escrito por si te equivocas
            dato = ""
        elif tecla.isdigit():
            # Solo se guardan números; las letras A-D se ignoran
            dato += tecla

        sleep(0.3)  # Evita leer la misma pulsación varias veces
adc = ADC(Pin(34))
adc.atten(ADC.ATTN_11DB)

teclas = {
    230:'1', 500:'2', 800:'3',
    1100:'4',1400:'5',1700:'6',
    2000:'7',2500:'8',3000:'9',
    3500:'0',4095:'#'
}

dato = ""

while True:
    v = adc.read()

    for ref, t in teclas.items():
        if abs(v-ref) < 120:

            if t == '#':
                p = int(dato)
                duty = int(p*1023/100)
                m1.duty(duty)
                m2.duty(duty)
                print("Velocidad:", p, "%")
                dato = ""
            else:
                dato += t

            sleep(0.3)
            break