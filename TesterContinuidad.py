from machine import Pin
import time

# Botones de doble contacto 
BOTON1 = Pin(14, Pin.PULL_UP)d
BOTON2 = Pin(27, Pin.PULL_UP)

# Relé / transistor que energiza el circuito de potencia y control
RELE_ENERGIZADO = Pin(26, Pin.OUT)

# Indicadores (LEDs)
LED_CONTINUIDAD   = Pin(25, Pin.OUT)   # Existe continuidad
LED_APROBADO      = Pin(33, Pin.OUT)   # Arnés APROBADO
LED_RECHAZADO     = Pin(32, Pin.OUT)   # Arnés RECHAZADO

# Puntos de prueba del arnés: cada punto tiene un pin de SALIDA (envía señal)
# y un pin de ENTRADA (lee si la señal llegó al otro extremo del arnés).
# Agrega o quita pares según la cantidad de conectores de tu arnés.
PUNTOS_PRUEBA = [
    {"nombre": "Punto 1", "salida": Pin(4,  Pin.OUT), "entrada": Pin(34, Pin.IN)},
    {"nombre": "Punto 2", "salida": Pin(5,  Pin.OUT), "entrada": Pin(35, Pin.IN)},
    {"nombre": "Punto 3", "salida": Pin(18, Pin.OUT), "entrada": Pin(36, Pin.IN)},
    {"nombre": "Punto 4", "salida": Pin(19, Pin.OUT), "entrada": Pin(39, Pin.IN)},
]

REGISTRO = []          # Guarda el historial de resultados en memoria
CONTADOR_ARNES = 0

# FUNCIONES DEL PROCESO

def apagar_indicadores():
    LED_CONTINUIDAD.value(0)
    LED_APROBADO.value(0)
    LED_RECHAZADO.value(0)


def energizar_circuito():
	RELE_ENERGIZADO.value(1)
    #print("Circuito de control y potencia ENERGIZADO.")

def desenergizar_circuito():
    RELE_ENERGIZADO.value(0)
    apagar_indicadores()
    print("Sistema DESENERGIZADO. Ya puede retirar el arnés.")


def esperar_doble_contacto():
    print("Esperando que el operador presione ambos contactos...")
    while True:
        if BOTON1.value() == 0 and BOTON2.value() == 0:
            time.sleep_ms(50)  # anti-rebote
            if BOTON1.value() == 0 and BOTON2.value() == 0:
                print("Ambos contactos presionados. Iniciando prueba.")
                return True
        time.sleep_ms(20)


def prueba_continuidad():
    print("INICIA prueba de continuidad")
    resultados = []
    hay_continuidad_general = False

    for punto in PUNTOS_PRUEBA:
        # Paso 6: aplicar señal eléctrica de prueba
        punto["salida"].value(1)
        time.sleep_ms(20)  # tiempo de estabilización de la señal

        # Paso 8-9: medir y recibir el resultado
        llego_senal = (punto["entrada"].value() == 1)

        # Apagar la señal de este punto antes de pasar al siguiente
        punto["salida"].value(0)

        if llego_senal:
            print(f"  {punto['nombre']}: OK (continuidad)")
        else:
            print(f"  {punto['nombre']}: ERROR (sin continuidad)")

        resultados.append({"nombre": punto["nombre"], "ok": llego_senal})

def evaluar_resultados(resultados):
    puntos_con_error = [r["nombre"] for r in resultados if not r["ok"]]
    aprobado = len(puntos_con_error) == 0

    if aprobado:
        LED_APROBADO.value(1)
        LED_RECHAZADO.value(0)
        print("Resultado: ARNÉS APROBADO")
    else:
        LED_APROBADO.value(0)
        LED_RECHAZADO.value(1)
        print("Resultado: ARNÉS RECHAZADO")
        print("Puntos con error:", ", ".join(puntos_con_error))

    return aprobado, puntos_con_error

def guardar_registro(aprobado, puntos_con_error):
    global CONTADOR_ARNES
    CONTADOR_ARNES += 1

    entrada = {
        "id": CONTADOR_ARNES,
        "tiempo_ms": time.ticks_ms(),
        "aprobado": aprobado,
        "errores": puntos_con_error,
    }
    REGISTRO.append(entrada)

def ciclo_prueba_arnes():
    print("\n Coloque el arnés y conecte cada terminal en su posición")
    # Pasos 1 y 2 son acciones físicas del operador, no requieren código.

    energizar_circuito()                       # Paso 3

    if not esperar_doble_contacto():            # Paso 4
        print("Prueba no iniciada (contactos no presionados).")
        desenergizar_circuito()
        return

    resultados = prueba_continuidad()            # Pasos 5-9
    aprobado, errores = evaluar_resultados(resultados)  # Pasos 10-11
    guardar_registro(aprobado, errores)           # Paso 12

    print("=== Prueba terminada ===")            # Paso 13
    time.sleep(100)                                 # Tiempo para que el operador vea el resultado

    desenergizar_circuito()                       # Paso 14
    print("Retire el arnés cuando guste.")         # Paso 15
    print("Sistema listo para el siguiente arnés.\n")  # Paso 16


def main():
    apagar_indicadores()
    RELE_ENERGIZADO.value(0)

    while True:
        ciclo_prueba_arnes()
        time.sleep(1)  # pequeña pausa antes de volver a esperar el próximo arnés


if __name__ == "__main__":
    main()