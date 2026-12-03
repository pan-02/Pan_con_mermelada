# CODIGO_TESTER v2 - ESP32 (MicroPython)
#
# PROTOCOLO CON LABVIEW (serial 115200). Todas las líneas terminan en \n y los
# campos van separados por tabulador (\t).
#
#   LabVIEW -> ESP32 : "INICIO"   hace todas las pruebas (también re-habilita
#                                 el sistema si estaba en estado APAGADO)
#                      "DETALLE"  pide los datos medidos de la última prueba
#                      "APAGADO"  bloquea la prueba eléctrica hasta el próximo
#                                 INICIO; apaga salidas y deja LEDs en espera
#
#   ESP32 -> LabVIEW tras INICIO (una línea por prueba, al terminarla):
#       CONTINUIDAD <TAB> BUENO | MALO
#       CORTOS      <TAB> BUENO | MALO
#       CRUCES      <TAB> BUENO | MALO
#       RESISTENCIA <TAB> BUENO | MALO | OMITIDO | ERROR
#       CAIDA       <TAB> BUENO | MALO | OMITIDO | ERROR
#       CABLES      <TAB> 1 <TAB> 1 <TAB> 0 ...   (8 valores; 1 = el cable pasó TODO)
#     o, si la seguridad no está activa o se soltó a media prueba:
#       SEGURIDAD   <TAB> MALO
#
#   ESP32 -> LabVIEW tras DETALLE (una sola línea):
#       DATOS <TAB> [64 valores: matriz 8x8, fila = salida activada,
#                    columna = entrada que recibió señal (1/0)]
#                   [8 valores: resistencia de cada cable, en ohms]
#                   [8 valores: caída de voltaje de cada cable, en volts]
#     (sin hardware analógico, resistencia y caída van como -1)
#
# IMPORTANTE: no agregar otros print(). Todo lo que se imprime le llega a
# LabVIEW como si fuera una línea del protocolo.

import time
import sys
import select
from machine import Pin, PWM, SoftI2C

# ======================== AJUSTES (cambiar aquí) ========================
HARDWARE_ANALOGICO = False  # poner True cuando estén conectados los 2 ADS1115
PIN_SDA = 2                 # I2C por software (pines libres)
PIN_SCL = 15
V_FUENTE = 3.3              # voltaje de la fuente de prueba en la salida (V)
R_CARGA = 10.0              # resistencia de carga al final de cada cable (ohms)
R_MAX_OHM = 0.5             # resistencia máxima aceptable por cable (EJEMPLO)
CAIDA_MAX_V = 0.15          # caída máxima aceptable con carga, en V (EJEMPLO)
T_ESTABILIZAR_MS = 10       # espera después de activar una salida
R_ABIERTO = 9999.0          # valor que se reporta si el cable está abierto
ESPERA_ENTRE_LINEAS_MS = 100  # pausa después de cada línea enviada a LabVIEW;
                               # debe ser mayor al Wait del bucle de LabVIEW
                               # (50 ms) para que no se le peguen dos etiquetas
                               # en una sola lectura del puerto
# ========================================================================

# ---------- Puntos de prueba (8 cables: salida -> arnés -> entrada) ----------
# Las entradas llevan pull-down interno para que un cable desconectado se lea
# como 0 y no como un valor flotante. Los pines 36 y 39 son "solo entrada" y
# no tienen resistencia interna, por eso van sin "pull" (llevan resistencia
# externa en el hardware).
PUNTOS_PRUEBA = [
    {"nombre": "Punto 1", "salida": Pin(32, Pin.OUT), "entrada": Pin(39, Pin.IN)},
    {"nombre": "Punto 2", "salida": Pin(33, Pin.OUT), "entrada": Pin(36, Pin.IN)},
    {"nombre": "Punto 3", "salida": Pin(25, Pin.OUT), "entrada": Pin(21, Pin.IN)},
    {"nombre": "Punto 4", "salida": Pin(26, Pin.OUT), "entrada": Pin(19,  Pin.IN)},
    {"nombre": "Punto 5", "salida": Pin(27, Pin.OUT), "entrada": Pin(18, Pin.IN)},
    {"nombre": "Punto 6", "salida": Pin(14, Pin.OUT), "entrada": Pin(5, Pin.IN)},
    {"nombre": "Punto 7", "salida": Pin(13, Pin.OUT), "entrada": Pin(7, Pin.IN)},
    {"nombre": "Punto 8", "salida": Pin(4,  Pin.OUT), "entrada": Pin(16, Pin.IN)},
]
N = len(PUNTOS_PRUEBA)

# ---------- Botones de seguridad ----------
# Los pines 34 y 35 son "solo entrada" y NO tienen pull-up interno: necesitan
# una resistencia pull-up externa (10k a 3.3V).
SEGURIDAD_1 = Pin(34, Pin.IN)
SEGURIDAD_2 = Pin(35, Pin.IN)

# ---------- Indicadores de estado ----------
LED_VERDE = Pin(23, Pin.OUT)  # encendido mientras se ejecuta una prueba
LED_ROJO = Pin(22, Pin.OUT)   # encendido cuando NO se está probando (en espera)

# Buzzer pasivo: necesita PWM para sonar
buzzer = PWM(Pin(12), freq=1000, duty=0)

# ---------- Medición analógica (2 x ADS1115) ----------
# 0x48 -> cables 1 a 4 (canales AIN0..AIN3)
# 0x49 -> cables 5 a 8 (canales AIN0..AIN3)
# Cada canal mide el voltaje al final del cable, respecto a GND.
i2c = None
if HARDWARE_ANALOGICO:
    i2c = SoftI2C(scl=Pin(PIN_SCL), sda=Pin(PIN_SDA))

# ---------- Estado ----------
buffer_entrada = ""
ultimo_detalle = None     # (matriz, resistencias, caidas) de la última prueba completa
prueba_habilitada = True  # False mientras esté en estado APAGADO: bloquea la prueba eléctrica


class SeguridadAbortada(Exception):
    pass


# =========================== Utilidades ===========================
def pitido(frecuencia, duracion_ms):
    buzzer.freq(frecuencia)
    buzzer.duty(512)   # ~50% de ciclo útil = tono audible
    time.sleep_ms(duracion_ms)
    buzzer.duty(0)     # silencio


def seguridad_activa():
    """True solo si los DOS botones están presionados al mismo tiempo."""
    return SEGURIDAD_1.value() == 0 and SEGURIDAD_2.value() == 0


def apagar_salidas():
    for punto in PUNTOS_PRUEBA:
        punto["salida"].value(0)


def estado(ok):
    return "BUENO" if ok else "MALO"


def enviar(nombre, valor):
    # print agrega "\r\n" al final; el Trim Whitespace de LabVIEW lo limpia
    print(nombre + "\t" + valor)
    time.sleep_ms(ESPERA_ENTRE_LINEAS_MS)  # da tiempo a que LabVIEW lea esta
                                            # línea antes de que llegue la siguiente


def enviar_cables(malo):
    print("CABLES\t" + "\t".join("0" if m else "1" for m in malo))
    time.sleep_ms(ESPERA_ENTRE_LINEAS_MS)


# ======================= Pruebas digitales =======================
def escanear_matriz():
    """Activa UNA salida a la vez y lee las 8 entradas.
    matriz[i][j] = 1 si al activar la salida i llega señal a la entrada j.
    Levanta SeguridadAbortada si se suelta un botón de seguridad."""
    matriz = []
    for punto in PUNTOS_PRUEBA:
        punto["salida"].value(1)
        time.sleep_ms(T_ESTABILIZAR_MS)
        if not seguridad_activa():
            apagar_salidas()
            raise SeguridadAbortada()
        matriz.append([p["entrada"].value() for p in PUNTOS_PRUEBA])
        punto["salida"].value(0)
    return matriz


def buscar_cortos_y_cruces(matriz):
    """Devuelve (cortos, cruces), listas de pares (i, j) con índices 0..7.
    - Corto: la salida i llega a su entrada i y TAMBIÉN a la entrada j.
    - Cruce: la salida i NO llega a su entrada i, pero sí llega a la j."""
    cortos = []
    cruces = []
    for i in range(N):
        for j in range(N):
            if i != j and matriz[i][j] == 1:
                if matriz[i][i] == 1:
                    cortos.append((i, j))
                else:
                    cruces.append((i, j))
    return cortos, cruces


# ======================= Pruebas analógicas =======================
def leer_voltaje(cable):
    """Lee el voltaje (V) al final del cable 0..7 con el ADS1115 que toque."""
    direccion = 0x48 if cable < 4 else 0x49
    canal = cable % 4
    # Config: inicia conversión única, AINx contra GND, rango +-4.096 V,
    # 128 muestras/s, comparador desactivado.
    config = 0x8000 | ((0x4 + canal) << 12) | 0x0200 | 0x0100 | 0x0080 | 0x0003
    i2c.writeto_mem(direccion, 0x01, bytes([config >> 8, config & 0xFF]))
    time.sleep_ms(10)   # una conversión a 128 SPS tarda ~8 ms
    datos = i2c.readfrom_mem(direccion, 0x00, 2)
    crudo = int.from_bytes(datos, "big")
    if crudo > 32767:
        crudo -= 65536
    return crudo * 4.096 / 32768


def medir_analogico():
    """Mide cada cable con su carga. Devuelve (resistencias_ohm, caidas_v).
    Con una sola carga, resistencia y caída salen de la misma medición.
    Levanta OSError si el ADS1115 no responde, o SeguridadAbortada."""
    resistencias = []
    caidas = []
    for i, punto in enumerate(PUNTOS_PRUEBA):
        punto["salida"].value(1)
        try:
            time.sleep_ms(T_ESTABILIZAR_MS)
            v = leer_voltaje(i)
        finally:
            punto["salida"].value(0)   # siempre se apaga, aunque falle el I2C

        if not seguridad_activa():
            apagar_salidas()
            raise SeguridadAbortada()

        caida = max(0.0, V_FUENTE - v)
        corriente = v / R_CARGA
        if corriente < 0.001:          # casi sin corriente = cable abierto
            resistencia = R_ABIERTO
        else:
            resistencia = caida / corriente
        resistencias.append(resistencia)
        caidas.append(caida)
    return resistencias, caidas


# ======================== Secuencia completa ========================
def ejecutar_prueba():
    global ultimo_detalle
    LED_ROJO.value(0)
    LED_VERDE.value(1)
    pitido(1200, 120)          # pitido de inicio

    try:
        # --- Pruebas digitales (una sola pasada de escaneo) ---
        matriz = escanear_matriz()
        continuidad = [matriz[i][i] for i in range(N)]
        cortos, cruces = buscar_cortos_y_cruces(matriz)

        malo = [c == 0 for c in continuidad]   # True = ese cable tiene falla
        for i, j in cortos + cruces:
            malo[i] = True
            malo[j] = True

        enviar("CONTINUIDAD", estado(all(continuidad)))
        enviar("CORTOS", estado(not cortos))
        enviar("CRUCES", estado(not cruces))

        # --- Pruebas analógicas ---
        resistencias = [-1.0] * N
        caidas = [-1.0] * N
        if not HARDWARE_ANALOGICO:
            enviar("RESISTENCIA", "OMITIDO")
            enviar("CAIDA", "OMITIDO")
        else:
            try:
                resistencias, caidas = medir_analogico()
            except OSError:        # el ADS1115 no respondió
                apagar_salidas()
                enviar("RESISTENCIA", "ERROR")
                enviar("CAIDA", "ERROR")
                malo = [True] * N  # ante la duda, nunca dar BUENO
            else:
                r_mal = [r > R_MAX_OHM for r in resistencias]
                c_mal = [c > CAIDA_MAX_V for c in caidas]
                enviar("RESISTENCIA", estado(not any(r_mal)))
                enviar("CAIDA", estado(not any(c_mal)))
                for i in range(N):
                    if r_mal[i] or c_mal[i]:
                        malo[i] = True

        enviar_cables(malo)
        ultimo_detalle = (matriz, resistencias, caidas)

    except SeguridadAbortada:
        apagar_salidas()
        enviar("SEGURIDAD", "MALO")

    pitido(700, 200)           # pitido de fin
    LED_VERDE.value(0)
    LED_ROJO.value(1)


def enviar_detalle():
    if ultimo_detalle is None:
        enviar("DATOS", "SIN_PRUEBA")
        return
    matriz, resistencias, caidas = ultimo_detalle
    valores = []
    for fila in matriz:
        valores.extend(str(v) for v in fila)
    valores.extend("%.4f" % r for r in resistencias)
    valores.extend("%.4f" % c for c in caidas)
    print("DATOS\t" + "\t".join(valores))


# ======================== Comunicación serial ========================
def revisar_comandos():
    """Lee sin bloquear lo que haya llegado por serial. Devuelve "INICIO",
    "DETALLE" o "APAGADO" cuando completa una línea con ese texto; si no,
    None."""
    global buffer_entrada
    while select.select([sys.stdin], [], [], 0)[0]:
        caracter = sys.stdin.read(1)
        if caracter == "\n":
            comando = buffer_entrada.strip()   # quita espacios y el \r sobrante
            buffer_entrada = ""
            if comando in ("INICIO", "DETALLE", "APAGADO"):
                return comando
        else:
            buffer_entrada += caracter
            if len(buffer_entrada) > 32:       # basura sin salto de línea
                buffer_entrada = ""
    return None


# ---------- Estado inicial ----------
apagar_salidas()
LED_VERDE.value(0)
LED_ROJO.value(1)   # en espera: rojo encendido

# ---------- Ciclo principal ----------
while True:
    comando = revisar_comandos()
    if comando == "APAGADO":
        prueba_habilitada = False   # bloquea la prueba eléctrica hasta el próximo INICIO
        apagar_salidas()
        LED_VERDE.value(0)
        LED_ROJO.value(1)
    elif comando == "INICIO":
        prueba_habilitada = True    # INICIO siempre re-habilita el sistema
        if prueba_habilitada and seguridad_activa():
            ejecutar_prueba()
        else:
            enviar("SEGURIDAD", "MALO")
    elif comando == "DETALLE":
        enviar_detalle()
    time.sleep_ms(10)