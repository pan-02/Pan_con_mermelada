import bluetooth
from micropython import const
from utime import sleep_ms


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
_DIRECTIONS = ("UP", "DOWN", "LEFT", "RIGHT")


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


def procesar_comando(comando, control):
    if comando == "STATUS":
        control.enviar_estado_actual()
    elif comando == "STOP":
        print("Detener movimiento")
        control.enviar_estado("apagado")
    elif comando in _DIRECTIONS:
        print("Movimiento solicitado:", comando)
        control.enviar_estado("funcionando")
    else:
        print("Comando BLE desconocido:", comando)
        control.enviar_estado("error")


control = BLEControl()

while True:
    comando = control.recibir_comando()
    if comando is not None:
        procesar_comando(comando, control)
    sleep_ms(10)
