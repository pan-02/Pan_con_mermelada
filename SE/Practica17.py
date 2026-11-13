from machine import Pin, PWM, time_pulse_us
from time import sleep_ms, sleep_us

# Dirección fija: ambos motores giran siempre en el mismo sentido.
Pin(26, Pin.OUT).value(1)
Pin(27, Pin.OUT).value(0)
Pin(16, Pin.OUT).value(1)
Pin(17, Pin.OUT).value(0)

# La velocidad se controla con PWM en los pines de habilitación del driver.
vel_m1 = PWM(Pin(25), freq=1000)
vel_m2 = PWM(Pin(33), freq=1000)

trig = Pin(5, Pin.OUT)
echo = Pin(18, Pin.IN)



led_verde = Pin(21, Pin.OUT)
led_amarillo = Pin(22, Pin.OUT)
led_rojo = Pin(23, Pin.OUT)

# Rango de distancias (cm) en el que la mano cambia la velocidad:
# a 5 cm o menos los motores van al mínimo; a 40 cm o más, al máximo.
DIST_MIN = 5
DIST_MAX = 40


def medir_distancia():
    """Envía un pulso ultrasónico y calcula la distancia según lo que tarda en regresar el eco."""
    trig.value(0)
    sleep_us(2)
    trig.value(1)
    sleep_us(10)
    trig.value(0)
    tiempo = time_pulse_us(echo, 1, 30000)
    if tiempo < 0:
        return DIST_MAX          # si no hay eco, se considera que no hay nada cerca
    return tiempo * 0.0343 / 2   # velocidad del sonido: 0.0343 cm/µs, ida y vuelta


def semaforo(nivel):
    """Enciende un solo LED según el nivel de velocidad: rojo = lenta, amarillo = media, verde = rápida."""
    led_rojo.value(nivel < 0.33)
    led_amarillo.value(0.33 <= nivel < 0.66)
    led_verde.value(nivel >= 0.66)


while True:
    distancia = medir_distancia()

    # Convierte la distancia en un nivel de 0 a 1, limitado a los extremos del rango.
    nivel = (distancia - DIST_MIN) / (DIST_MAX - DIST_MIN)
    nivel = max(0, min(1, nivel))

    duty = int(nivel * 65535)
    vel_m1.duty_u16(duty)        # los 2 motores reciben la misma velocidad
    vel_m2.duty_u16(duty)
    semaforo(nivel)

    sleep_ms(50)