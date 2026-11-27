"""
Control de 3 motores a pasos (DRV8825) para el robot paralelo (delta de 3 brazos)
+ comunicacion Bluetooth BLE tipo UART, compatible con el HTML de control que ya tienes.

Por ahora solo esta implementado SUBIR / BAJAR, con los 3 motores sincronizados
a la misma velocidad (los 3 brazos giran igual -> la plataforma sube/baja recta).
LEFT/RIGHT se reconocen por BLE pero no mueven nada todavia: requieren la
cinematica inversa del delta, que queda fuera de alcance por ahora.
"""

import bluetooth
from micropython import const
from machine import Pin, PWM
from utime import sleep_ms

# ======================= CONFIGURACION DE HARDWARE =======================
# AJUSTA estos numeros de GPIO segun tu cableado real a los 3 DRV8825.
PINES_STEP = (26, 25, 32)   # STEP: Motor 1, Motor 2, Motor 3
PINES_DIR  = (27, 33, 21)   # DIR:  Motor 1, Motor 2, Motor 3
PIN_ENABLE = 22             # nENABLE compartido por los 3 drivers (activo en bajo)

# Si al probar un motor gira al reves de lo esperado, cambia su posicion a True
# aqui (sin tocar el resto del codigo ni la logica de subir/bajar).
INVERTIR_DIR = (False, False, False)

# Velocidad de los 3 motores al subir/bajar, en pasos/segundo.
# Arranque SIN rampa de aceleracion (se eligio asi para ahorrar tiempo de
# desarrollo): si un motor pierde pasos o no arranca, lo primero que hay que
# bajar es este numero. 400 pasos/s = 2 rev/s con el driver en paso completo
# (200 pasos/rev, tipico en NEMA17).
PASOS_POR_SEGUNDO = 400
# ===========================================================================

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


class MotoresDelta:
    """
    Mueve los 3 motores sincronizados usando PWM de hardware (periferico LEDC
    del ESP32) en los 3 pines STEP, los 3 a la misma frecuencia.

    Por que asi y no con un bucle o temporizador por software: los 3 motores
    de un delta tienen que girar exactamente igual para que la plataforma
    suba/baje recta (como una mesa sobre 3 patas iguales: si una pata se
    mueve mas rapido que las otras, la mesa se inclina). El LEDC genera los
    pulsos de STEP por hardware sin que la CPU tenga que intervenir pulso a
    pulso, asi los 3 quedan sincronizados entre si y el loop principal queda
    libre para seguir atendiendo el Bluetooth sin bloqueos.
    """

    def __init__(self):
        self._enable = Pin(PIN_ENABLE, Pin.OUT)
        self._enable.value(0)  # 0 = drivers habilitados. Se deja siempre
                                # habilitado (no se apaga al detenerse) para
                                # que los motores mantengan el par de
                                # sujecion y el delta no caiga por su propio
                                # peso mientras esta quieto.

        self._dir_pins = [Pin(p, Pin.OUT) for p in PINES_DIR]

        self._step_pwm = []
        for pin_num in PINES_STEP:
            pwm = PWM(Pin(pin_num), freq=PASOS_POR_SEGUNDO)
            pwm.duty_u16(0)  # arranca detenido
            self._step_pwm.append(pwm)

        self._moviendo = False

    def _aplicar_direccion(self, subir):
        for pin, invertir in zip(self._dir_pins, INVERTIR_DIR):
            valor = subir != invertir  # XOR logico
            pin.value(1 if valor else 0)

    def subir(self):
        self._aplicar_direccion(True)
        self._arrancar()

    def bajar(self):
        self._aplicar_direccion(False)
        self._arrancar()

    def _arrancar(self):
        for pwm in self._step_pwm:
            pwm.duty_u16(32768)  # 50% de ciclo util -> pulsos de STEP activos
        self._moviendo = True

    def detener(self):
        for pwm in self._step_pwm:
            pwm.duty_u16(0)
        self._moviendo = False

    def esta_moviendo(self):
        return self._moviendo


class BLEControl:
    def __init__(self):
        self._ble = bluetooth.BLE()
        self._ble.active(True)
        ((self._tx_handle, self._rx_handle),) = self._ble.gatts_register_services(
            (_UART_SERVICE,)
        )
        self._connection_handle = None
        self._pending_command = None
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
            self._pending_command = b"STOP"
            print("Cliente Bluetooth desconectado")
            self._advertise()
        elif event == _IRQ_GATTS_WRITE and data[1] == self._rx_handle:
            self._pending_command = self._ble.gatts_read(self._rx_handle)

    def recibir_comando(self):
        raw_command = self._pending_command
        self._pending_command = None
        if raw_command is None:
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
            self._ble.gatts_notify(
                self._connection_handle, self._tx_handle, payload
            )
        except OSError as error:
            print("No se pudo enviar el estado por BLE:", error)

    def enviar_estado_actual(self):
        self.enviar_estado(self._status)


def procesar_comando(comando, control, motores):
    if comando == "STATUS":
        control.enviar_estado_actual()
    elif comando == "STOP":
        motores.detener()
        control.enviar_estado("apagado")
    elif comando == "UP":
        motores.subir()
        control.enviar_estado("subiendo")
    elif comando == "DOWN":
        motores.bajar()
        control.enviar_estado("bajando")
    elif comando in ("LEFT", "RIGHT"):
        # Movimiento lateral todavia no implementado (requiere la cinematica
        # inversa del delta). Se responde el estado pero no se mueve nada.
        control.enviar_estado("no_disponible")
    else:
        print("Comando BLE desconocido:", comando)
        control.enviar_estado("error")


control = BLEControl()
motores = MotoresDelta()

while True:
    comando = control.recibir_comando()
    if comando is not None:
        procesar_comando(comando, control, motores)
    sleep_ms(10)