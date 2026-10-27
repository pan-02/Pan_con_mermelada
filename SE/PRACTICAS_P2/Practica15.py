from machine import Pin
import time 

motor1A=   
motor_A= PWM(Pin(13), freq=1000)
motor1B=
motor_B= PWM(Pin(12), freq=1000)

motor_A.duty_u16(0)
motor_B.duty_u16(0)

While True:
    motor1A.value(1)
    motor1B.value(0)