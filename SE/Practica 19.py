from machine import ADC,Pin
from time import sleep

adc=ADC(Pin(4))
adc.atten(ADC.ATTN_11DB)

t={230:'1',500:'2',800:'3',1100:'4',
   1400:'5',1700:'6',2000:'7',
   2500:'8',3000:'9',3500:'0'}

while 1:
    v=adc.read()
    for r,k in t.items():
        if abs(v-r)<120:
            print("Tecla:",k)
            sleep(.3)