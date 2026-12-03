import bluetooth
from collections import deque
from machine import Pin, Timer
from micropython import const
from utime import sleep_ms, sleep_us, ticks_ms, ticks_diff

# ======================================================================
#  CONFIGURACIÓN (ajusta estos valores a tu robot)
# ======================================================================
STEP_PINS = (15,16, 5)           # Un STEP por driver
DIR_PINS = (4,17, 18)            # Un DIR por driver
EN_PIN = 13                        # EN compartido (activo en bajo)
INVERTIR = (False, True, True)   # True en el motor que gire al revés
PASOS_POR_GRADO = 1600 / 360     # 200 pasos/vuelta x 8 micropasos = 1600 pasos/vuelta ≈ 4.44 pasos/grado
                                 # (si hay engranes/reducción, multiplica por la relación)
TICK_HZ = 1000                   # Frecuencia FIJA del timer (nunca se reinicia)
LIMITES = ((-30, 30),) * 3         # Recorrido seguro (grados) de cada brazo
V_MAX = 400
V_MIN = 19
ACEL  = 200                    # Aceleración (pasos/s por segundo)
TIEMPO_SIN_ORDEN_MS = 400          # Parada automática si deja de llegar señal
VOLVER_A_REPOSO = False            # False: al soltar el botón los brazos se quedan donde están
                                   # True: al soltar regresan a la pose de reposo (0, 0, 0)

POSE_INICIAL = (0, 0, 0)
# Poses (grados) de cada brazo para cada flecha. Son de ejemplo: calíbralas.
# IMPORTANTE: cada par de poses debe estar "sesgado" hacia su propia dirección
# (no ser el negativo exacto del par opuesto), o en un ciclo repetido UP y DOWN
# terminan produciendo el mismo movimiento.
MARCHAS = {
    "UP":    [(5, -5, 5), (5, -5, 5)],
    "DOWN":  [(-5, 5, -5), (-5, 5, -5)],
    "LEFT":  [(5, 5, -5), (5, 5, -5)],
    "RIGHT": [(-5, -5, 5), (-5, -5, 5)],
}

# Modo cartesiano: el robot se desplaza por los ejes X (lateral) y Y (frontal) sin girar
# sobre sí mismo, y el eje Z sube o baja el cuerpo. Calibra las poses igual que las marchas.
EJES = {
    "Y+": [(5, -5, 5), (5, -5, 5)],      # Adelante
    "Y-": [(-5, 5, -5), (-5, 5, -5)],    # Atrás
    "X+": [(5, 0, -5), (5, 0, -5)],      # Derecha (paso lateral)
    "X-": [(-5, 0, 5), (-5, 0, 5)],      # Izquierda (paso lateral)
}
# Eje que mueve cada flecha cuando el modo cartesiano está activo
FLECHAS_CARTESIANO = {"UP": "Y+", "DOWN": "Y-", "RIGHT": "X+", "LEFT": "X-"}

# Eje Z (altura del cuerpo): sube o baja los tres brazos por igual y la altura se
# mantiene al soltar el botón. Se suma a todas las poses, también en modo normal.
Z_PASO = 5                 # Grados que cambia la altura en cada movimiento
Z_LIMITES = (-15, 15)      # Altura mínima y máxima (grados). Su valor máximo + la amplitud
                           # de la marcha debe caber dentro de LIMITES o la marcha se recorta
Z_SIGNO = (1, 1, 1)        # Sentido en que cada brazo sube el cuerpo (-1 si lo baja)
COMANDOS_Z = {"ZUP": 1, "ZDOWN": -1}

# ======================================================================
#  BLUETOOTH (servicio UART de Nordic, el que usa la página web)
# ======================================================================
_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)
_UART_UUID = bluetooth.UUID("6e400001-b5a3-f393-e0a9-e50e24dcca9e")
_UART_TX = bluetooth.UUID("6e400003-b5a3-f393-e0a9-e50e24dcca9e")
_UART_RX = bluetooth.UUID("6e400002-b5a3-f393-e0a9-e50e24dcca9e")
_UART_SERVICE = (
    _UART_UUID,
    (
        (_UART_TX, bluetooth.FLAG_NOTIFY),
        (_UART_RX, bluetooth.FLAG_WRITE | bluetooth.FLAG_WRITE_NO_RESPONSE),
    ),
)
_DEVICE_NAME = "Robot Arana 7B"


class BLEControl:
    def __init__(self):
        self._ble = bluetooth.BLE()
        self._ble.active(True)
        ((self._tx_handle, self._rx_handle),) = self._ble.gatts_register_services(
            (_UART_SERVICE,)
        )
        self._connection_handle = None
        self._cola = deque((), 8)      # Cola de comandos: evita que un STOP se pierda
        self._status = "encendido"
        self._ble.irq(self._irq)
        self._advertise()

    def _advertise(self):
        name = _DEVICE_NAME.encode()
        payload = bytearray((2, 0x01, 0x06, len(name) + 1, 0x09))
        payload.extend(name)
        self._ble.gap_advertise(100000, adv_data=payload)
        print("Anunciando BLE como", _DEVICE_NAME)

    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            self._connection_handle = data[0]
            print("Cliente Bluetooth conectado")
        elif event == _IRQ_CENTRAL_DISCONNECT:
            self._connection_handle = None
            self._cola.append(b"STOP")   # Si se desconecta, el robot se detiene
            print("Cliente Bluetooth desconectado")
            self._advertise()
        elif event == _IRQ_GATTS_WRITE and data[1] == self._rx_handle:
            self._cola.append(self._ble.gatts_read(self._rx_handle))

    def recibir_comando(self):
        try:
            raw_command = self._cola.popleft()
        except IndexError:
            return None
        try:
            return raw_command.decode("utf-8").strip().upper()
        except UnicodeError:
            self.enviar_estado("error")
            return None

    def enviar_estado(self, message):
        self._status = message
        if self._connection_handle is None:
            return
        payload = ("ESTADO:" + message).encode("utf-8")
        try:
            self._ble.gatts_notify(self._connection_handle, self._tx_handle, payload)
        except OSError as error:
            print("No se pudo enviar el estado por BLE:", error)

    def enviar_estado_actual(self):
        self.enviar_estado(self._status)

    def enviar_modo(self, modo):
        # Mensaje corto (el límite por defecto de BLE son 20 bytes)
        if self._connection_handle is None:
            return
        try:
            self._ble.gatts_notify(self._connection_handle, self._tx_handle, ("MODO:" + modo).encode())
        except OSError as error:
            print("No se pudo enviar el modo por BLE:", error)


# ======================================================================
#  CONTROL COORDINADO DE LOS 3 BRAZOS
# ======================================================================
class Brazos:
    def __init__(self):
        self.en = Pin(EN_PIN, Pin.OUT, value=0)    # Energizados: sostienen la posición
        self.step = [Pin(p, Pin.OUT, value=0) for p in STEP_PINS]
        self.dir = [Pin(p, Pin.OUT, value=0) for p in DIR_PINS]
        self.pos = [0, 0, 0]       # Posición de cada motor en pasos (0 = pose inicial)
        self.delta = [0, 0, 0]     # Pasos que debe dar cada motor en este movimiento
        self.signo = [1, 1, 1]
        self.acum = [0, 0, 0]      # Acumulador para repartir los pasos (Bresenham)
        self.dio_paso = [False, False, False]
        self.maestro = 0           # Pasos del motor que más recorre: marca el ritmo
        self.restantes = 0
        self.v = 0                 # Velocidad actual (pasos/s)
        self.fase = 0              # Acumulador de fase: decide cuándo toca dar un paso
        self.t = ticks_ms()
        self.timer = Timer(0)
        # El timer se inicia UNA sola vez y nunca se reinicia ni se detiene
        self.timer.init(freq=TICK_HZ, mode=Timer.PERIODIC, callback=self._tick)

    def ir_a(self, grados):
        # Convierte los ángulos pedidos a pasos, recortándolos a los límites de seguridad
        pasos = []
        for i in range(3):
            g = min(max(grados[i], LIMITES[i][0]), LIMITES[i][1])
            pasos.append(int(g * PASOS_POR_GRADO) - self.pos[i])
        for i in range(3):
            self.signo[i] = 1 if pasos[i] >= 0 else -1
            self.delta[i] = abs(pasos[i])
            self.dir[i].value(int((pasos[i] >= 0) != INVERTIR[i]))   # DIR antes de mover
        self.maestro = max(self.delta)
        if self.maestro == 0:
            return
        self.acum = [0, 0, 0]
        self.fase = 0
        self.v = V_MIN
        self.t = ticks_ms()
        self.restantes = self.maestro      # Se asigna al final: esto activa el movimiento

    def _tick(self, t):
        # Se ejecuta a TICK_HZ fijo. El acumulador de fase da un paso solo cuando
        # se completa un periodo a la velocidad v actual.
        if self.restantes <= 0:
            return
        self.fase += self.v
        if self.fase < TICK_HZ:
            return
        self.fase -= TICK_HZ
        # El motor "maestro" da un paso y los otros dan los suyos
        # proporcionalmente, así los tres llegan al mismo tiempo a su destino.
        for i in range(3):
            self.acum[i] += self.delta[i]
            if self.acum[i] >= self.maestro:
                self.acum[i] -= self.maestro
                self.dio_paso[i] = True
                self.step[i].value(1)
            else:
                self.dio_paso[i] = False
        sleep_us(3)                # El DRV8825 pide pulsos de al menos ~2 µs
        for i in range(3):
            if self.dio_paso[i]:
                self.step[i].value(0)
                self.pos[i] += self.signo[i]
        self.restantes -= 1

    def ocupado(self):
        return self.restantes > 0

    def actualizar(self):
        # Se llama cada ~10 ms: acelera al inicio y frena al acercarse al destino.
        # Solo cambia self.v; ya NO toca el timer.
        if self.restantes <= 0:
            self.v = 0
            return
        ahora = ticks_ms()
        dt = ticks_diff(ahora, self.t) / 1000
        self.t = ahora
        distancia_frenado = self.v * self.v / (2 * ACEL)
        if self.restantes <= distancia_frenado:
            self.v = max(V_MIN, self.v - ACEL * dt)
        else:
            self.v = min(V_MAX, self.v + ACEL * dt)


# ======================================================================
#  PROGRAMA PRINCIPAL
# ======================================================================
control = BLEControl()
brazos = Brazos()
modo = "NORMAL"               # NORMAL (avanza y gira) o CARTESIANO (ejes X/Y/Z)
marcha = None                 # Secuencia de poses en curso (None = detenido)
indice = 0                    # Siguiente pose de la secuencia
z_dir = 0                     # Eje Z en curso: 1 sube, -1 baja, 0 quieto
altura = 0                    # Altura del cuerpo (grados que se suman a todas las poses)
en_reposo = True              # True si los brazos están en la pose de reposo a esa altura
pose_actual = POSE_INICIAL    # Última pose ordenada (sin altura): el eje Z la conserva al subir o bajar
ultima_orden = ticks_ms()     # Último comando de movimiento recibido


def con_altura(pose):
    # El eje Z desplaza los tres brazos por igual: se suma la altura a cada pose
    return tuple(pose[i] + altura * Z_SIGNO[i] for i in range(3))


def procesar_comando(comando):
    global marcha, indice, ultima_orden, modo, z_dir
    if comando == "STATUS":
        control.enviar_estado_actual()
        control.enviar_modo(modo)
    elif comando == "STOP":
        marcha = None         # Termina el movimiento actual (regresa a reposo solo si VOLVER_A_REPOSO)
        z_dir = 0
        control.enviar_estado("apagado")
    elif comando in ("MODO:NORMAL", "MODO:CARTESIANO"):
        modo = comando[5:]
        marcha = None         # Al cambiar de modo se detiene (regresa a reposo solo si VOLVER_A_REPOSO)
        z_dir = 0
        control.enviar_modo(modo)
    elif comando in COMANDOS_Z:
        if modo == "CARTESIANO":              # El eje Z solo existe en modo cartesiano
            ultima_orden = ticks_ms()
            if z_dir == 0:
                control.enviar_estado("funcionando")
            marcha = None
            z_dir = COMANDOS_Z[comando]
    elif comando in MARCHAS:
        ultima_orden = ticks_ms()          # Cada repetición reinicia el temporizador de seguridad
        z_dir = 0
        if modo == "CARTESIANO":
            secuencia = EJES[FLECHAS_CARTESIANO[comando]]   # La flecha elige un eje X/Y
        else:
            secuencia = MARCHAS[comando]
        if marcha is not secuencia:
            marcha = secuencia
            indice = 0
            control.enviar_estado("funcionando")
    else:
        print("Comando BLE desconocido:", comando)
        control.enviar_estado("error")


while True:
    comando = control.recibir_comando()
    if comando is not None:
        procesar_comando(comando)

    # Si la página dejó de mandar señal mientras se movía, se detiene sola
    if (marcha is not None or z_dir != 0) and ticks_diff(ticks_ms(), ultima_orden) > TIEMPO_SIN_ORDEN_MS:
        marcha = None
        z_dir = 0
        control.enviar_estado("apagado")

    brazos.actualizar()
    if not brazos.ocupado():
        if marcha is not None:
            pose_actual = marcha[indice]
            brazos.ir_a(con_altura(pose_actual))           # Siguiente pose de la marcha
            indice = (indice + 1) % len(marcha)
            en_reposo = False
        elif z_dir != 0:
            nueva = max(Z_LIMITES[0], min(Z_LIMITES[1], altura + z_dir * Z_PASO))
            if nueva != altura:                            # Sube o baja un escalón de altura
                altura = nueva
                brazos.ir_a(con_altura(pose_actual))       # Conserva la pose actual a la nueva altura
        elif VOLVER_A_REPOSO and not en_reposo:
            pose_actual = POSE_INICIAL
            brazos.ir_a(con_altura(pose_actual))           # Regresa a reposo a la altura actual
            en_reposo = True
    sleep_ms(10)