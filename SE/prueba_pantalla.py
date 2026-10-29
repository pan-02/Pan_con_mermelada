import tkinter as tk
import serial, time

# Puerto del ESP32 (revisa tu COM en el Administrador de dispositivos)
esp = serial.Serial("COM3", 115200, timeout=3)
time.sleep(2)                                     # el ESP32 se reinicia al abrir el puerto

buenos = malos = 0
ESPERA = 5                                        # segundos entre arnés y arnés

root = tk.Tk()
root.title("Tester de continuidad")

estado = tk.Label(root, text="LISTO", font=("Arial", 40), width=20, bg="gray")
estado.pack(pady=10)

# Un indicador por punto, equivalente a los LEDs físicos
marco = tk.Frame(root)
marco.pack(pady=10)
indicadores = []
for i in range(4):
    lbl = tk.Label(marco, text=f"Punto {i+1}", font=("Arial", 16), width=10, height=3, bg="gray")
    lbl.grid(row=0, column=i, padx=5)
    indicadores.append(lbl)

conteo = tk.Label(root, text="Buenos: 0   Malos: 0", font=("Arial", 20))
conteo.pack(pady=10)
boton = tk.Button(root, text="PROBAR ARNÉS", font=("Arial", 20))
boton.pack(pady=10)

def esperar(seg):
    # Cuenta regresiva para preparar el siguiente arnés
    if seg > 0:
        estado.config(text=f"Prepara el siguiente: {seg}", bg="gold")
        root.after(1000, esperar, seg - 1)
    else:
        estado.config(text="LISTO", bg="gray")
        for lbl in indicadores:
            lbl.config(bg="gray")                 # limpia los indicadores
        boton.config(state="normal")

def probar():
    global buenos, malos
    boton.config(state="disabled")                # evita pruebas dobles
    esp.reset_input_buffer()
    esp.write(b"T\n")                             # pide la prueba al ESP32
    r = esp.readline().decode().strip()           # lee OK o FAIL:puntos

    if r != "OK" and not r.startswith("FAIL:"):   # sin respuesta válida
        estado.config(text="ERROR DE COMUNICACIÓN", bg="orange")
        boton.config(state="normal")
        return

    fallos = [int(n) for n in r[5:].split(",")] if r.startswith("FAIL:") else []

    for i, lbl in enumerate(indicadores):         # verde o rojo por punto
        lbl.config(bg="red" if (i + 1) in fallos else "green")

    if fallos:
        malos += 1
        estado.config(text="ARNÉS MALO", bg="red")
    else:
        buenos += 1
        estado.config(text="ARNÉS BUENO", bg="green")
    conteo.config(text=f"Buenos: {buenos}   Malos: {malos}")
    root.after(2000, esperar, ESPERA)             # muestra resultado y luego espera

boton.config(command=probar)
root.bind("<Return>", lambda e: boton["state"] == "normal" and probar())
root.mainloop()