from machine import Pin, PWM, ADC
from time import sleep

m1 = PWM(Pin(17), freq=1000)
m2 = PWM(Pin(16), freq=1000)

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