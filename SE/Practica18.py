import tkinter as tk
 
# Ventana principal: es la ventana emergente donde se acomodan las etiquetas.
ventana = tk.Tk()
ventana.title("Práctica 18 - Etiquetas")
ventana.geometry("620x360")
ventana.config(bg="#f2f2f2")
 
# Cada elemento de la lista es la información que mostrará una etiqueta.
textos = [
    "Práctica 18", "Librería tkinter", "Lenguaje: Python",
    "Temperatura: 25 °C", "Humedad: 60 %", "Distancia: 30 cm",
    "Motor 1: Encendido", "Motor 2: Encendido", "Velocidad: 75 %",
    "LED verde: Activo", "LED amarillo: Apagado", "LED rojo: Apagado",
    "Botón izquierdo: Libre", "Botón derecho: Libre", "Sistema: En línea",
]
 
# Se crean las 15 etiquetas y se acomodan en una cuadrícula de 5 filas por 3 columnas.
for i, texto in enumerate(textos):
    etiqueta = tk.Label(
        ventana, text=texto, font=("Arial", 11),
        width=20, height=2, bg="#dbe9f6", relief="groove"
    )
    etiqueta.grid(row=i // 3, column=i % 3, padx=10, pady=8)
 
# Mantiene la ventana abierta y atenta a los eventos hasta que se cierre.
ventana.mainloop()
 