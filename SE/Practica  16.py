import time

from machine import Pin, PWM, ADC

# Pines de dirección: se dejan fijos para que ambos motores giren siempre en el mismo sentido.
Pin(12, Pin.OUT).value(1)
Pin(14, Pin.OUT).value(0)
Pin(27, Pin.OUT).value(1)
Pin(26, Pin.OUT).value(0)

# Los pines de habilitación (ENA y ENB del driver) reciben una señal PWM:
# entre más tiempo permanece encendida la señal, más rápido gira el motor.
vel_m1 = PWM(Pin(32), freq=1000)

# El potenciómetro entrega un voltaje variable; la atenuación de 11 dB permite leer todo el rango de 0 a 3.3 V.
pot = ADC(Pin(34))
pot.atten(ADC.ATTN_11DB)

while True:
    valor = pot.read_u16()      # lectura del potenciómetro, de 0 a 65535
    vel_m1.duty_u16(valor)      # el mismo valor se usa como velocidad de los 2 motores
    time.sleep(0.20)
