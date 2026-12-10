"""Casos TC-RES-11 a TC-RES-20: fechas y duración de la estadía.

Responsable: José Matos.
Implementación utilizando la infraestructura compartida del repositorio:
CrearReservaPage, ReservasPage y db.database.
"""

from __future__ import annotations

import calendar
from datetime import date, timedelta

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement

from db.database import (
	count_reservations_by_observation,
	fetch_one,
	find_reservation_by_observation,
)
from pages.crear_reserva_page import CrearReservaPage
from pages.reservas_page import ReservasPage

class _ReservaValida:
	"""Datos válidos base del formulario (cliente Carlos Mendez, habitación 102, estado Pendiente)."""

	client_value = "1"
	room_value = "2"
	status_value = "1"
	guests = "1"
	discount = "0"

	def __init__(self, observations: str) -> None:
		self.observations = observations


def valid_reservation_data(observations: str) -> _ReservaValida:
	return _ReservaValida(observations)


pytestmark = [
	pytest.mark.cu02_crear_reserva,
	pytest.mark.persona_josem,
	pytest.mark.ciclo1,
	pytest.mark.ciclo2,
]

MESES_ES = {
	"enero": 1,
	"febrero": 2,
	"marzo": 3,
	"abril": 4,
	"mayo": 5,
	"junio": 6,
	"julio": 7,
	"agosto": 8,
	"septiembre": 9,
	"setiembre": 9,
	"octubre": 10,
	"noviembre": 11,
	"diciembre": 12,
}


def _money_to_float(value: str) -> float:
	return float(value.strip().replace("$", "").replace(",", ""))


def _room_tariff(page: CrearReservaPage, room_value: str) -> float:
	select_el = page.find(page.room)
	for option in select_el.find_elements(By.TAG_NAME, "option"):
		if (option.get_attribute("value") or "") == room_value:
			return float(option.get_attribute("data-precio") or "0")
	return 0.0


def _set_form_text(driver: WebDriver, page: CrearReservaPage, locator: tuple[str, str], value: str) -> None:
	"""Asigna valor a inputs/textareas de forma confiable tanto en modo con ventana como headless."""
	element = page.find(locator)
	driver.execute_script(
		"arguments[0].value = arguments[1];"
		"arguments[0].dispatchEvent(new Event('input', {bubbles: true}));"
		"arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
		element,
		value,
	)


def _fill_base_fields(driver: WebDriver, page: CrearReservaPage, observation: str) -> float:
	"""Completa los campos válidos base de la reserva (excepto fechas) y retorna la tarifa T."""
	data = valid_reservation_data(observations=observation)
	page.select_client(data.client_value)
	page.select_room(data.room_value)
	tariff = _room_tariff(page, data.room_value)
	_set_form_text(driver, page, page.guests, data.guests)
	_set_form_text(driver, page, page.discount, data.discount)
	_set_form_text(driver, page, page.observations, data.observations)
	page.select_status(value=data.status_value)
	return tariff


def _open_calendar_popover(driver: WebDriver, page: CrearReservaPage) -> None:
	popover = driver.find_element(By.CSS_SELECTOR, ".rango-fechas-popover")
	if "visible" not in (popover.get_attribute("class") or ""):
		btn = page.find(page.date_picker_button)
		driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
		driver.execute_script("arguments[0].click();", btn)
		page.wait.until(
			lambda d: "visible"
			in (d.find_element(By.CSS_SELECTOR, ".rango-fechas-popover").get_attribute("class") or "")
		)


def _close_calendar_popover(driver: WebDriver) -> None:
	driver.execute_script(
		"document.querySelectorAll('.rango-fechas-popover').forEach(p => p.classList.remove('visible'));"
	)


def _visible_calendar_year_month(driver: WebDriver) -> tuple[int, int]:
	label = driver.find_element(By.CSS_SELECTOR, ".rango-fechas-mes").text.strip().lower()
	parts = [part for part in label.replace("de", " ").split() if part]
	return int(parts[-1]), MESES_ES[parts[0]]


def _navigate_calendar_to(driver: WebDriver, page: CrearReservaPage, year: int, month: int) -> None:
	_open_calendar_popover(driver, page)
	target = year * 12 + month
	for _ in range(60):
		cur_year, cur_month = _visible_calendar_year_month(driver)
		current = cur_year * 12 + cur_month
		if current == target:
			return
		if current < target:
			next_btn = driver.find_element(By.CSS_SELECTOR, ".rango-fechas-next")
			driver.execute_script("arguments[0].click();", next_btn)
		else:
			prev_btn = driver.find_element(By.CSS_SELECTOR, ".rango-fechas-prev")
			driver.execute_script("arguments[0].click();", prev_btn)
	raise AssertionError(f"No se pudo navegar al mes {month}/{year} en el calendario.")


def _day_cell(driver: WebDriver, day: int) -> WebElement:
	for cell in driver.find_elements(By.CSS_SELECTOR, "button.rango-fechas-dia"):
		if cell.text.strip() == str(day):
			return cell
	raise AssertionError(f"No se encontró el día {day} en el calendario.")


def _click_calendar_date(driver: WebDriver, page: CrearReservaPage, target_date: date) -> None:
	_navigate_calendar_to(driver, page, target_date.year, target_date.month)
	cell = _day_cell(driver, target_date.day)
	driver.execute_script("arguments[0].click();", cell)


def _apply_calendar(driver: WebDriver, page: CrearReservaPage) -> None:
	btn = page.find(page.date_picker_apply)
	driver.execute_script("arguments[0].click();", btn)


def _cancel_calendar(driver: WebDriver, page: CrearReservaPage) -> None:
	btn = page.find(page.date_picker_cancel)
	driver.execute_script("arguments[0].click();", btn)


def _select_range_in_calendar(
	driver: WebDriver, page: CrearReservaPage, check_in: date, check_out: date
) -> None:
	"""Selecciona un rango de fechas desde el calendario interactivo y lo aplica."""
	_open_calendar_popover(driver, page)
	today = date.today()
	if check_in == today:
		# Con data-solo-hoy="true", hoy ya queda preseleccionado como inicio del borrador
		_click_calendar_date(driver, page, check_out)
	else:
		# 1er clic cierra el borrador inicial con hoy; 2do y 3er clic fijan entrada y salida
		_click_calendar_date(driver, page, check_in)
		_click_calendar_date(driver, page, check_in)
		_click_calendar_date(driver, page, check_out)
	_apply_calendar(driver, page)
	_close_calendar_popover(driver)


def _save_form(driver: WebDriver, page: CrearReservaPage) -> None:
	_close_calendar_popover(driver)
	btn = page.find(page.save_button)
	driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
	driver.execute_script("arguments[0].click();", btn)


def _validation_feedback(driver: WebDriver, page: CrearReservaPage) -> str:
	required_msgs = driver.find_elements(By.CSS_SELECTOR, ".form-required-summary")
	if required_msgs and required_msgs[0].text.strip():
		return required_msgs[0].text.strip()
	return page.error_message()


def _next_month_crossing_range(reference: date) -> tuple[date, date]:
	"""Calcula dinámicamente el día 30 de un mes futuro y el día 2 del mes siguiente."""
	year, month = reference.year, reference.month
	while True:
		month += 1
		if month > 12:
			year += 1
			month = 1
		if calendar.monthrange(year, month)[1] >= 30:
			start = date(year, month, 30)
			if start > reference:
				next_year, next_month = (year + 1, 1) if month == 12 else (year, month + 1)
				return start, date(next_year, next_month, 2)


def _next_leap_february_range(reference: date) -> tuple[date, date]:
	"""Obtiene el rango 28/02 -> 01/03 del próximo año bisiesto futuro (ej. 2028)."""
	year = reference.year
	while True:
		if calendar.isleap(year):
			start = date(year, 2, 28)
			if start > reference:
				return start, date(year, 3, 1)
		year += 1


def _reservation_detail(id_reserva: int) -> dict | None:
	return fetch_one(
		"SELECT cantidad_noches, tarifa_noche, subtotal_habitacion "
		"FROM detalle_reserva WHERE id_reserva = %s",
		(id_reserva,),
	)


def test_tc_res_11_entrada_hoy_salida_manana(login_recepcion: WebDriver, app_url: str, bd_limpia) -> None:
	"""TC-RES-11: Entrada hoy y salida mañana -> Se acepta el rango y el resumen muestra 1 noche."""
	today = date.today()
	tomorrow = today + timedelta(days=1)
	observation = "AUTO-TEST-TC-RES-11"

	page = CrearReservaPage(login_recepcion, app_url)
	page.load()
	tariff = _fill_base_fields(login_recepcion, page, observation)
	_select_range_in_calendar(login_recepcion, page, today, tomorrow)

	assert int(page.summary("resNoches")) == 1
	assert _money_to_float(page.summary("resSubtotal")) == pytest.approx(1 * tariff, abs=0.01)

	_save_form(login_recepcion, page)
	page.wait_for_page("ConsultarReservas")
	assert page.is_on_reservations_page() or "consultarreservas" in login_recepcion.current_url.lower()

	reservas_page = ReservasPage(login_recepcion, app_url)
	assert reservas_page.contains_reservation("Carlos Mendez", "102")

	saved = find_reservation_by_observation(observation)
	assert saved is not None
	assert saved["fecha_entrada"] == today
	assert saved["fecha_salida"] == tomorrow


def test_tc_res_12_fecha_entrada_pasada(login_recepcion: WebDriver, app_url: str, bd_limpia) -> None:
	"""TC-RES-12: Intento de seleccionar una fecha pasada -> Deshabilitada o se corrige a hoy."""
	today = date.today()
	yesterday = today - timedelta(days=1)

	page = CrearReservaPage(login_recepcion, app_url)
	page.load()
	_open_calendar_popover(login_recepcion, page)

	prev_btn = login_recepcion.find_element(By.CSS_SELECTOR, ".rango-fechas-prev")
	assert (not prev_btn.is_enabled()) or (prev_btn.get_attribute("disabled") is not None)

	if yesterday.month == today.month:
		cell = _day_cell(login_recepcion, yesterday.day)
		classes = cell.get_attribute("class") or ""
		assert (
			"deshabilitado" in classes
			or cell.get_attribute("aria-disabled") == "true"
			or cell.get_attribute("disabled") is not None
		)

	# Si se intenta asignar ayer al campo de entrada, rejectPastInput lo corrige a hoy
	page.set_input_value(page.check_in, yesterday.isoformat())
	assert page.value(page.check_in) == today.isoformat()


def test_tc_res_13_entrada_y_salida_mismo_dia(login_recepcion: WebDriver, app_url: str, bd_limpia) -> None:
	"""TC-RES-13: Entrada y salida el mismo día -> No permite aplicar/guardar (mínimo 1 noche)."""
	today = date.today()
	observation = "AUTO-TEST-TC-RES-13"

	page = CrearReservaPage(login_recepcion, app_url)
	page.load()
	_fill_base_fields(login_recepcion, page, observation)

	_open_calendar_popover(login_recepcion, page)
	_click_calendar_date(login_recepcion, page, today)
	_apply_calendar(login_recepcion, page)

	assert page.value(page.check_out) == ""

	_save_form(login_recepcion, page)
	assert "crearreserva" in login_recepcion.current_url.lower()
	assert _validation_feedback(login_recepcion, page) != ""
	assert count_reservations_by_observation(observation) == 0


def test_tc_res_14_salida_anterior_a_entrada(login_recepcion: WebDriver, app_url: str, bd_limpia) -> None:
	"""TC-RES-14: Elegir primero fecha futura y luego anterior -> Ordena cronológicamente."""
	today = date.today()
	later_date = today + timedelta(days=4)
	earlier_date = today + timedelta(days=2)

	page = CrearReservaPage(login_recepcion, app_url)
	page.load()
	_fill_base_fields(login_recepcion, page, "AUTO-TEST-TC-RES-14")

	_open_calendar_popover(login_recepcion, page)
	_click_calendar_date(login_recepcion, page, later_date)
	_click_calendar_date(login_recepcion, page, later_date)
	_click_calendar_date(login_recepcion, page, earlier_date)
	_apply_calendar(login_recepcion, page)
	_close_calendar_popover(login_recepcion)

	applied_in = date.fromisoformat(page.value(page.check_in))
	applied_out = date.fromisoformat(page.value(page.check_out))

	assert applied_in < applied_out
	assert applied_in == earlier_date
	assert applied_out == later_date
	assert int(page.summary("resNoches")) == 2


def test_tc_res_15_estadia_dos_noches(login_recepcion: WebDriver, app_url: str, bd_limpia) -> None:
	"""TC-RES-15: Estadía de dos noches -> Resumen muestra 2 noches y subtotal = 2 × T."""
	today = date.today()
	check_out = today + timedelta(days=2)
	observation = "AUTO-TEST-TC-RES-15"

	page = CrearReservaPage(login_recepcion, app_url)
	page.load()
	tariff = _fill_base_fields(login_recepcion, page, observation)
	_select_range_in_calendar(login_recepcion, page, today, check_out)

	assert int(page.summary("resNoches")) == 2
	assert _money_to_float(page.summary("resSubtotal")) == pytest.approx(2 * tariff, abs=0.01)

	_save_form(login_recepcion, page)
	page.wait_for_page("ConsultarReservas")

	saved = find_reservation_by_observation(observation)
	assert saved is not None
	detail = _reservation_detail(int(saved["id_reserva"]))
	assert detail is not None and int(detail["cantidad_noches"]) == 2
	assert float(detail["subtotal_habitacion"]) == pytest.approx(2 * tariff, abs=0.01)


def test_tc_res_16_estadia_varias_noches(login_recepcion: WebDriver, app_url: str, bd_limpia) -> None:
	"""TC-RES-16: Estadía de 5 noches -> Resumen muestra 5 noches y calcula subtotal con esa duración."""
	today = date.today()
	check_out = today + timedelta(days=5)
	observation = "AUTO-TEST-TC-RES-16"

	page = CrearReservaPage(login_recepcion, app_url)
	page.load()
	tariff = _fill_base_fields(login_recepcion, page, observation)
	_select_range_in_calendar(login_recepcion, page, today, check_out)

	assert int(page.summary("resNoches")) == 5
	assert _money_to_float(page.summary("resSubtotal")) == pytest.approx(5 * tariff, abs=0.01)

	_save_form(login_recepcion, page)
	page.wait_for_page("ConsultarReservas")

	saved = find_reservation_by_observation(observation)
	assert saved is not None
	detail = _reservation_detail(int(saved["id_reserva"]))
	assert detail is not None and int(detail["cantidad_noches"]) == 5
	assert float(detail["subtotal_habitacion"]) == pytest.approx(5 * tariff, abs=0.01)


def test_tc_res_17_rango_cruza_fin_de_mes(login_recepcion: WebDriver, app_url: str, bd_limpia) -> None:
	"""TC-RES-17: Entrada día 30 de mes futuro y salida día 2 del siguiente -> Cuenta noches entre meses."""
	check_in, check_out = _next_month_crossing_range(date.today())
	expected_nights = (check_out - check_in).days
	observation = "AUTO-TEST-TC-RES-17"

	page = CrearReservaPage(login_recepcion, app_url)
	page.load()
	tariff = _fill_base_fields(login_recepcion, page, observation)
	_select_range_in_calendar(login_recepcion, page, check_in, check_out)

	assert int(page.summary("resNoches")) == expected_nights
	assert _money_to_float(page.summary("resSubtotal")) == pytest.approx(
		expected_nights * tariff, abs=0.01
	)

	_save_form(login_recepcion, page)
	page.wait_for_page("ConsultarReservas")

	saved = find_reservation_by_observation(observation)
	assert saved is not None
	assert saved["fecha_entrada"] == check_in, (
		f"La fecha de entrada guardada ({saved['fecha_entrada']}) no coincide con la seleccionada ({check_in})."
	)
	assert saved["fecha_salida"] == check_out
	detail = _reservation_detail(int(saved["id_reserva"]))
	assert detail is not None and int(detail["cantidad_noches"]) == expected_nights


def test_tc_res_18_rango_anio_bisiesto(login_recepcion: WebDriver, app_url: str, bd_limpia) -> None:
	"""TC-RES-18: Entrada 28/02/2028 y salida 01/03/2028 -> Acepta el rango y calcula 2 noches."""
	check_in, check_out = _next_leap_february_range(date.today())
	assert check_in == date(2028, 2, 28) and check_out == date(2028, 3, 1)
	observation = "AUTO-TEST-TC-RES-18"

	page = CrearReservaPage(login_recepcion, app_url)
	page.load()
	tariff = _fill_base_fields(login_recepcion, page, observation)
	_select_range_in_calendar(login_recepcion, page, check_in, check_out)

	assert int(page.summary("resNoches")) == 2
	assert _money_to_float(page.summary("resSubtotal")) == pytest.approx(2 * tariff, abs=0.01)

	_save_form(login_recepcion, page)
	page.wait_for_page("ConsultarReservas")

	saved = find_reservation_by_observation(observation)
	assert saved is not None
	assert saved["fecha_entrada"] == check_in, (
		f"Se esperaba fecha_entrada={check_in} pero se guardó {saved['fecha_entrada']}."
	)
	assert saved["fecha_salida"] == check_out
	detail = _reservation_detail(int(saved["id_reserva"]))
	assert detail is not None and int(detail["cantidad_noches"]) == 2


def test_tc_res_19_cancelar_seleccion_fechas(login_recepcion: WebDriver, app_url: str, bd_limpia) -> None:
	"""TC-RES-19: Elegir fechas en el calendario y pulsar Cancelar -> Selección provisional no se aplica."""
	today = date.today()
	provisional_out = today + timedelta(days=3)

	page = CrearReservaPage(login_recepcion, app_url)
	page.load()
	initial_summary_btn = login_recepcion.find_element(By.CSS_SELECTOR, ".rango-fechas-resumen").text.strip()
	initial_check_out = page.value(page.check_out)

	_open_calendar_popover(login_recepcion, page)
	_click_calendar_date(login_recepcion, page, provisional_out)
	_cancel_calendar(login_recepcion, page)

	assert page.value(page.check_out) == initial_check_out
	assert (
		login_recepcion.find_element(By.CSS_SELECTOR, ".rango-fechas-resumen").text.strip()
		== initial_summary_btn
	)


def test_tc_res_20_guardar_sin_rango_completo(login_recepcion: WebDriver, app_url: str, bd_limpia) -> None:
	"""TC-RES-20: Abrir calendario, elegir solo una fecha y guardar -> Pide completar fechas y no crea."""
	single_date = date.today() + timedelta(days=2)
	observation = "AUTO-TEST-TC-RES-20"

	page = CrearReservaPage(login_recepcion, app_url)
	page.load()
	_fill_base_fields(login_recepcion, page, observation)

	_open_calendar_popover(login_recepcion, page)
	_click_calendar_date(login_recepcion, page, single_date)
	_click_calendar_date(login_recepcion, page, single_date)
	_apply_calendar(login_recepcion, page)
	_save_form(login_recepcion, page)

	assert "crearreserva" in login_recepcion.current_url.lower()
	assert _validation_feedback(login_recepcion, page) != ""
	assert count_reservations_by_observation(observation) == 0
