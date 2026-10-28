import tkinter as tk
import serial, time

# Abre el puerto del ESP32 (revisa tu COM en el Administrador de dispositivos)
esp = serial.Serial("COM3", 115200, timeout=3)
time.sleep(2)  # el ESP32 se reinicia al abrir el puerto

buenos = malos = 0
ESPERA = 5  # segundos entre arnés y arnés

root = tk.Tk()
root.title("Tester de continuidad")
estado = tk.Label(root, text="LISTO", font=("Arial", 48), width=18, bg="gray")
conteo = tk.Label(root, text="Buenos: 0   Malos: 0", font=("Arial", 20))
boton = tk.Button(root, text="PROBAR ARNÉS", font=("Arial", 20))
for w in (estado, conteo, boton):
    w.pack(pady=10)

def esperar(seg):
    # Cuenta regresiva para preparar el siguiente arnés
    if seg > 0:
        estado.config(text=f"Prepara el siguiente: {seg}", bg="gold")
        root.after(1000, esperar, seg - 1)
    else:
        estado.config(text="LISTO", bg="gray")
        boton.config(state="normal")

def probar():
    global buenos, malos
    boton.config(state="disabled")
    esp.reset_input_buffer()
    esp.write(b"T\n")                       # pide la prueba al ESP32
    r = esp.readline().decode().strip()     # lee OK o FAIL:cables
    if r == "OK":
        buenos += 1
        estado.config(text="ARNÉS BUENO", bg="green")
    else:
        malos += 1
        estado.config(text=f"ARNÉS MALO ({r})", bg="red")
    conteo.config(text=f"Buenos: {buenos}   Malos: {malos}")
    root.after(1500, esperar, ESPERA)       # muestra resultado y luego espera

boton.config(command=probar)
root.bind("<Return>", lambda e: boton["state"] == "normal" and probar())
root.mainloop()