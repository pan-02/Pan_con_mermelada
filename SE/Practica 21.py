from machine import *
from time import sleep
from i2c_lcd import I2cLcd

s=PWM(Pin(36),freq=50)
i2c=I2C(0,scl=Pin(39),sda=Pin(21))
lcd=I2cLcd(i2c,0x27,2,16)

t={230:'1',500:'2',800:'3',1100:'4',1400:'5',1700:'6',
   2000:'7',2500:'8',3000:'9',3500:'0',4095:'#'}
adc=ADC(Pin(17)); adc.atten(ADC.ATTN_11DB)

n=''

while 1:
    v=adc.read()
    for r,k in t.items():
        if abs(v-r)<120:
            if k=='#':
                a=int(n)
                s.duty(int(26+a/180*102))
                lcd.clear()
                lcd.putstr("Angulo:"+str(a))
                n=''
            else:n+=k
            sleep(.3)