#código de motores
#Holi, aqui te explico en comentarios como funciona este mugrero:
from AccelStepper import AccelStepper, DRIVER #cuando necesitamos una librería, usamos from, y si queremos tomar una funcion de ahí, usamos import. En este caso, estamos importando la clase AccelStepper y la constante DRIVER de la librería AccelStepper.py
import time #lo mismo pasa aqui.

motor = AccelStepper(DRIVER, 26, 27, 0, 0, True) #definimos el objeto motor
motor.set_max_speed(500) #definimos parámetros del motor, como velocidad máxima, aceleración y posición inicial
motor.set_acceleration(1000)
motor.set_current_position(0)

motor.move_to(2000) #la librería de accelstepper, tanto en arduino como aqui, funciona dando los pasos al motor fuera del loop
while motor.is_running(): #dentro del loop, se agrega la funcion run para correr el motor, y se repite hasta que el motor termine los pasos que dejaste
    motor.run() #importante mensionar que la función run() no es bloqueante, es decir, no detiene el programa hasta que el motor termine de moverse. Por eso se necesita el while para esperar a que termine.

time.sleep(1)

motor.move_to(0) #aqui hacemos lo mismo que arriba, solo que al reves.
while motor.is_running():
    motor.run()

#move_to se usa para coordenadas, para moverlo sin cordenadas, se usa move() y se le pasa la cantidad de pasos que queremos que se mueva. Por ejemplo, si queremos que se mueva 1000 pasos hacia adelante, usamos motor.move(1000). Si queremos que se mueva 1000 pasos hacia atrás, usamos motor.move(-1000).
#si queremos solo moverlo hasta que nosotros le digamos que se detenga, usamos motor.run() dentro de un while True, y cuando queramos que se detenga, usamos motor.stop(). Esto hace que el motor se detenga suavemente, desacelerando hasta detenerse. Si queremos que se detenga inmediatamente, usamos motor.disable_outputs().