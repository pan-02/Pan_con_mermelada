print("hola mundo")
class TesterContinuidad:
	"""Representa un comprobador básico de continuidad."""

	def __init__(self, pin_entrada, pin_salida):
		self.pin_entrada = pin_entrada
		self.pin_salida = pin_salida

	def probar(self, lectura):
		"""Devuelve True si la lectura indica continuidad."""
		return bool(lectura)
