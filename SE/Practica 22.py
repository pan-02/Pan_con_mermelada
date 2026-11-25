from machine import Pin,ADC
from time import sleep

adc=ADC(Pin(15)); adc.atten(ADC.ATTN_11DB)
p=[Pin(i,Pin.OUT) for i in (2,4,16,17)]
s=[[1,0,0,1],[1,0,0,0],[1,1,0,0],[0,1,0,0],
   [0,1,1,0],[0,0,1,0],[0,0,1,1],[0,0,0,1]]

t={230:'1',500:'2',800:'3',1100:'4',1400:'5',
   1700:'6',2000:'7',2500:'8',3000:'9',
   3500:'0',4095:'#'}

n=''

while 1:
    v=adc.read()
    for r,k in t.items():
        if abs(v-r)<120:
            if k=='#':
                a=int(n)
                pasos=int(a*2048/360)
                for _ in range(pasos):
                    for x in s:
                        for i in range(4): p[i].value(x[i])
                        sleep(.002)
                print("Angulo:",a)
                n=''
            else:n+=k
            sleep(.3)