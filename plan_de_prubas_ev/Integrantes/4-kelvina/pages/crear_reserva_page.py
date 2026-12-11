from __future__ import annotations

from datetime import date

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver

from .base_page import BasePage


class CrearReservaPage(BasePage):
	"""Acciones del formulario CU-02 y lectura de sus resúmenes."""

	URL_PATH = "Modulos/Reservas/CrearReserva.aspx"
	RESERVAS_PATH = "ConsultarReservas.aspx"

	def __init__(self, driver: WebDriver, base_url: str, timeout: int = 15) -> None:
		super().__init__(driver, base_url, timeout)
		self.client = self.by_id("ddlCliente")
		self.room = self.by_id("ddlHabitacion")
		self.check_in = self.by_id("txtFechaEntrada")
		self.check_out = self.by_id("txtFechaSalida")
		self.guests = self.by_id("txtHuespedes")
		self.discount = self.by_id("txtDescuento")
		self.observations = self.by_id("txtObservaciones")
		self.status = self.by_id("ddlEstado")
		self.selected_services = self.by_id("hdnServiciosSeleccionados")
		self.message = self.by_id("lblMensaje")
		self.save_button = self.by_id("btnGuardar")
		self.required_summary = (By.CSS_SELECTOR, ".form-required-summary")
		self.reservations_table = (By.ID, "tablaReservas")
		self.guest_hint = (By.ID, "hintHuespedes")
		self.date_picker_button = (By.CSS_SELECTOR, ".rango-fechas-boton")
		self.date_picker_cancel = (By.CSS_SELECTOR, ".rango-fechas-cancelar")
		self.date_picker_apply = (By.CSS_SELECTOR, ".rango-fechas-aplicar")

	def load(self) -> None:
		"""Abre Crear reserva y espera que se cargue el selector de clientes."""
		self.open(self.URL_PATH)
		self.visible(self.client)

	def select_client(self, value: str) -> None:
		"""Selecciona el cliente por su identificador de lista."""
		self.select_value(self.client, value)

	def select_room(self, value: str) -> None:
		"""Selecciona la habitación por su identificador de lista."""
		self.select_value(self.room, value)

	def select_status(self, value: str | None = None, text: str | None = None) -> None:
		"""Selecciona el estado por value o texto; exige una sola forma de selección."""
		if value is not None:
			self.select_value(self.status, value)
		elif text is not None:
			self.select_text(self.status, text)
		else:
			raise ValueError("Debe indicar value o text para el estado de la reserva.")

	def options(self, locator: tuple[str, str]) -> list[dict[str, str]]:
		"""Devuelve value y texto de las opciones de una lista desplegable."""
		select = self.find(locator)
		return [
			{
				"value": option.get_attribute("value") or "",
				"text": option.text.strip(),
			}
			for option in select.find_elements(By.TAG_NAME, "option")
		]

	def client_options(self) -> list[dict[str, str]]:
		"""Devuelve las opciones disponibles de cliente."""
		return self.options(self.client)

	def room_options(self) -> list[dict[str, str]]:
		"""Devuelve las opciones disponibles de habitación."""
		return self.options(self.room)

	def status_options(self) -> list[dict[str, str]]:
		"""Devuelve las opciones disponibles de estado de reserva."""
		return self.options(self.status)

	def set_dates(self, check_in: date, check_out: date) -> None:
		"""Establece fechas ISO y dispara eventos para actualizar el resumen."""
		self.set_input_value(self.check_in, check_in.isoformat())
		self.set_input_value(self.check_out, check_out.isoformat())

	def open_date_picker(self) -> None:
		"""Abre el selector personalizado de rangos de fecha."""
		self.click(self.date_picker_button)

	def cancel_date_picker(self) -> None:
		"""Descarta las fechas provisionales del selector personalizado."""
		self.click(self.date_picker_cancel)

	def apply_date_picker(self) -> None:
		"""Aplica al formulario el rango elegido en el selector."""
		self.click(self.date_picker_apply)

	def set_guests(self, value: int | str) -> None:
		"""Establece la cantidad de huéspedes y actualiza cálculos de interfaz."""
		self.set_value(self.guests, str(value), dispatch_change=True)

	def set_discount(self, value: int | str) -> None:
		"""Establece el descuento y actualiza el resumen del formulario."""
		self.set_value(self.discount, str(value), dispatch_change=True)

	def set_observations(self, value: str) -> None:
		"""Escribe las observaciones de la reserva."""
		self.set_value(self.observations, value)

	def service_cards(self) -> list:
		"""Devuelve las tarjetas de servicios visibles en el formulario."""
		return self.driver.find_elements(By.CSS_SELECTOR, ".servicio-card")

	def select_service(self, service_id: int | str) -> None:
		"""Marca o desmarca el servicio cuyo identificador se indica."""
		locator = (By.CSS_SELECTOR, f".servicio-card[data-id='{service_id}']")
		self.click(locator)

	def selected_service_ids(self) -> list[str]:
		"""Lee los servicios seleccionados desde el campo oculto de Web Forms."""
		value = self.value(self.selected_services)
		return [item.strip() for item in value.split(",") if item.strip()]

	def summary(self, item_id: str) -> str:
		"""Lee un elemento del resumen usando su ID de DOM."""
		return self.text((By.ID, item_id))

	def guest_hint_text(self) -> str:
		"""Lee la indicación de capacidad y recargo mostrada al usuario."""
		return self.text(self.guest_hint)

	def save(self) -> None:
		"""Guarda y espera una redirección, una validación o el resumen requerido."""
		self.click(self.save_button)
		self.wait.until(
			lambda driver: (
				self.is_on_reservations_page()
				or bool(
					driver.execute_script(
						"const element = document.querySelector(arguments[0]); "
						"return element && element.textContent.trim();",
						self.message[1],
					)
				)
				or bool(driver.find_elements(*self.required_summary))
			)
		)

	def error_message(self) -> str:
		"""Devuelve el mensaje de error del formulario, si existe."""
		if not self.exists(self.message):
			return ""
		return self.text(self.message)

	def required_summary_text(self) -> str:
		"""Devuelve el resumen de validaciones de campos obligatorios."""
		if not self.exists(self.required_summary):
			return ""
		return self.text(self.required_summary)

	def is_on_reservations_page(self) -> bool:
		"""Comprueba que se llegó a la consulta de reservas."""
		return (
			self.RESERVAS_PATH.lower() in self.driver.current_url.lower()
			or bool(self.driver.find_elements(*self.reservations_table))
		)
