from machine import Pin
import time

#definir nombres de pines

PUNTOS_PRUEBA = [
    {"nombre": "Punto 1", "salida": Pin(4,  Pin.OUT), "entrada": Pin(34, Pin.IN)},
    {"nombre": "Punto 2", "salida": Pin(5,  Pin.OUT), "entrada": Pin(35, Pin.IN)},
    {"nombre": "Punto 3", "salida": Pin(18, Pin.OUT), "entrada": Pin(36, Pin.IN)},
    {"nombre": "Punto 4", "salida": Pin(19, Pin.OUT), "entrada": Pin(39, Pin.IN)},
]

LED_CONTINUIDAD = [
    {"nombre": "LED Punto 1", "VERDE": Pin(13, Pin.OUT), "ROJO": Pin(12, Pin.OUT)},
    {"nombre": "LED Punto 2", "VERDE": Pin(14, Pin.OUT), "ROJO": Pin(27, Pin.OUT)},
    {"nombre": "LED Punto 3", "VERDE": Pin(26, Pin.OUT), "ROJO": Pin(25, Pin.OUT)},
    {"nombre": "LED Punto 4", "VERDE": Pin(33, Pin.OUT), "ROJO": Pin(32, Pin.OUT)},
] #Indicadores de continuidad

SEGURIDAD_1 = Pin(14, Pin.IN, pull=Pin.PULL_UP) #Boton de seguridad
SEGURIDAD_2 = Pin(27, Pin.IN, pull=Pin.PULL_UP) #Boton de seguridad

#definicion de rutinas
    #rutina de mensaje de inicio
def mensaje_inicio():
    print("Iniciando prueba de continuidad...")

    #rutina de prueba
def prueba_continuidad():
    for punto in PUNTOS_PRUEBA:
        punto["salida"].value(0) # Asegurarse de que todos los pines de salida estén apagados al inicio
        time.sleep(0.1)  # Pequeña pausa para estabilizar el sistema
        punto["salida"].value(1)  # Activar el pin de salida del

    for punto in PUNTOS_PRUEBA:
        if punto["entrada"].value() == 1:
            LED_CONTINUIDAD[PUNTOS_PRUEBA.index(punto)]["VERDE"].value(1)  # Encender el LED correspondiente
            LED_CONTINUIDAD[PUNTOS_PRUEBA.index(punto)]["ROJO"].value(0)   # Apagar el LED correspondiente
        else:
            LED_CONTINUIDAD[PUNTOS_PRUEBA.index(punto)]["VERDE"].value(0)  # Apagar el LED correspondiente
            LED_CONTINUIDAD[PUNTOS_PRUEBA.index(punto)]["ROJO"].value(1)   # Encender el LED correspondiente
    
    #rutina de mensaje final
def mensaje_final():
    print("Prueba de continuidad finalizada.")
#Bucle de código principal - orden de ejecución de rutinas
while True:
    for punto in PUNTOS_PRUEBA:
        punto["salida"].value(0)
        punto["entrada"].value(0)
    
    time.sleep(0.1)
    mensaje_inicio()
    prueba_continuidad()
    mensaje_final()
