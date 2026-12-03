import tkinter as tk
from tkinter import messagebox
import serial, time, threading, queue

# Puerto del ESP32 (revisa tu COM en el Administrador de dispositivos)
PUERTO = "COM5"
try:
    esp = serial.Serial()
    esp.port = PUERTO
    esp.baudrate = 115200
    esp.timeout = 0.3
    esp.dtr = False
    esp.rts = False
    esp.open()
    time.sleep(2)  # el ESP32 se reinicia al abrir el puerto
except serial.SerialException as e:
  messagebox.showerror("Error de puerto", f"No se pudo abrir {PUERTO}:\n{e}")
  raise SystemExit

buenos = malos = 0
ESPERA = 5  # segundos entre arnés y arnés
TIMEOUT_TOTAL = 3  # segundos máximos esperando una respuesta válida
NUM_PUNTOS = 8
resultados = queue.Queue()  # el hilo de comunicación deja aquí la respuesta

root = tk.Tk()
root.title("Tester de continuidad")

estado = tk.Label(root, text="LISTO", font=("Arial", 40), width=20, bg="gray")
estado.pack(pady=10)

# Un indicador por punto, equivalente a los LEDs físicos (2 filas de 4)
marco = tk.Frame(root)
marco.pack(pady=10)
indicadores = []
for i in range(NUM_PUNTOS):
    fila, col = divmod(i, 4)
    lbl = tk.Label(marco, text=f"Punto {i+1}", font=("Arial", 16), width=10, height=3, bg="gray")
    lbl.grid(row=fila, column=col, padx=5, pady=5)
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
            lbl.config(bg="gray")  # limpia los indicadores
        boton.config(state="normal")


def leer_respuesta_valida():
    """Lee líneas del puerto hasta encontrar OK, FAIL:... o SEGURIDAD,
    ignorando cualquier otra cosa (como el eco de 'T' que manda el ESP32)."""
    fin = time.time() + TIMEOUT_TOTAL
    vistas = []  # para depuración: todo lo que sí llegó, aunque no sirva
    while time.time() < fin:
        cruda = esp.readline()
        if cruda:
            vistas.append(cruda)
        linea = cruda.decode(errors="ignore").strip()
        if linea == "OK" or linea.startswith("FAIL:") or linea == "SEGURIDAD":
            return linea

    # Si llegamos aquí, no hubo respuesta válida a tiempo: mostramos qué sí llegó
    if vistas:
        print("DEBUG - se recibieron bytes pero ninguno fue una respuesta válida:")
        for v in vistas:
            print("   ", repr(v))
    else:
        print(f"DEBUG - no llegó NINGÚN byte del ESP32 en {TIMEOUT_TOTAL} s")
    return ""  # no llegó nada válido a tiempo


def hilo_prueba():
    """Corre en un hilo aparte: aquí sí se vale bloquear, porque no es
    el hilo que dibuja la ventana."""
    try:
        esp.reset_input_buffer()
        esp.write(b"T\r\n")  # \r\n = igual que presionar Enter en una terminal
        r = leer_respuesta_valida()
        resultados.put(r)
    except Exception as e:
        # Si algo truena aquí, avisamos a la ventana en vez de dejarla esperando para siempre
        resultados.put(f"EXCEPCION:{e}")


def revisar_resultado():
    """Se llama cada 50 ms desde el hilo de la ventana (nunca bloquea)."""
    try:
        r = resultados.get_nowait()
    except queue.Empty:
        root.after(50, revisar_resultado)  # todavía no hay respuesta, sigue esperando
        return
    procesar_resultado(r)


def procesar_resultado(r):
    global buenos, malos

    if r.startswith("EXCEPCION:"):
        print("DEBUG -", r)
        estado.config(text="FALLÓ LA CONEXIÓN (ver consola)", bg="orange")
        boton.config(state="normal")
        return

    if r == "SEGURIDAD":
        estado.config(text="PRESIONA LOS 2 BOTONES", bg="orange")
        boton.config(state="normal")
        return

    if r != "OK" and not r.startswith("FAIL:"):  # sin respuesta válida
        estado.config(text="ERROR DE COMUNICACIÓN", bg="orange")
        boton.config(state="normal")
        return

    fallos = [int(n) for n in r[5:].split(",")] if r.startswith("FAIL:") else []

    for i, lbl in enumerate(indicadores):  # verde o rojo por punto
        lbl.config(bg="red" if (i + 1) in fallos else "green")

    if fallos:
        malos += 1
        estado.config(text="ARNÉS MALO", bg="red")
    else:
        buenos += 1
        estado.config(text="ARNÉS BUENO", bg="green")
    conteo.config(text=f"Buenos: {buenos}   Malos: {malos}")
    root.after(2000, esperar, ESPERA)  # muestra resultado y luego espera


def probar():
    boton.config(state="disabled")  # evita pruebas dobles
    estado.config(text="PROBANDO...", bg="gold")
    threading.Thread(target=hilo_prueba, daemon=True).start()
    root.after(50, revisar_resultado)


def al_cerrar():
    try:
        esp.close()
    finally:
        root.destroy()


boton.config(command=probar)
root.bind("<Return>", lambda e: boton["state"] == "normal" and probar())
root.protocol("WM_DELETE_WINDOW", al_cerrar)
root.mainloop()