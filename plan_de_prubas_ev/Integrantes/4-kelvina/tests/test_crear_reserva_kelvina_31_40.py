"""Casos TC-RES-31 a TC-RES-40: descuentos, estados y servicios.

Responsable: Kelvin Atencio.

Cada escenario reutiliza la infraestructura compartida (fixtures, Page Object y
consultas de base de datos) y comprueba dos cosas: lo que muestra la interfaz y
lo que realmente queda guardado en MySQL. Los casos que esperan un rechazo
verifican el mensaje del sistema y que no se haya creado ninguna reserva.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

import pytest
from selenium.webdriver.support.ui import Select

from db.database import (
	count_reservations_by_observation,
	fetch_all,
	fetch_one,
	find_reservation_by_observation,
)
from pages.crear_reserva_page import CrearReservaPage


pytestmark = [
	pytest.mark.cu02_crear_reserva,
	pytest.mark.persona_kelvina,
	pytest.mark.ciclo1,
	pytest.mark.ciclo2,
]


CENTAVO = Decimal("0.01")
TASA_IMPUESTO = Decimal("0.07")


def _money(value: Decimal | str) -> str:
	"""Formatea un importe como lo muestra el resumen de la reserva."""
	return f"${Decimal(str(value)):.2f}"


def _room(room_number: str = "101") -> dict:
	"""Obtiene los datos vigentes de la habitación semilla usada en los casos."""
	room = fetch_one(
		"SELECT id_habitacion, capacidad, precio_noche "
		"FROM habitaciones WHERE numero_habitacion = %s AND activo = 1",
		(room_number,),
	)
	assert room is not None, f"No se encontró la habitación de prueba {room_number}."
	return room


def _selected_status(page: CrearReservaPage) -> str:
	"""Devuelve el value de la opción de estado elegida en el formulario."""
	return Select(page.find(page.status)).first_selected_option.get_attribute("value") or ""


def _form(
	driver,
	app_url: str,
	case_id: str,
	*,
	discount: str = "0",
	status_value: str = "1",
	service_ids: tuple[int | str, ...] = (),
) -> tuple[CrearReservaPage, str]:
	"""Completa el formulario con datos válidos y devuelve el Page Object y la observación."""
	room = _room()
	observation = f"AUTO-TEST-KA-{case_id}"
	page = CrearReservaPage(driver, app_url)
	page.load()
	page.select_client("1")
	page.select_room(str(room["id_habitacion"]))
	# Fechas futuras que no chocan con la reserva semilla de solapamiento (+10 a +12).
	page.set_dates(
		date.today() + timedelta(days=30),
		date.today() + timedelta(days=31),
	)
	page.set_guests("1")
	page.set_discount(discount)
	page.set_observations(observation)
	page.select_status(value=status_value)
	for service_id in service_ids:
		page.select_service(service_id)
	return page, observation


def _assert_saved(page: CrearReservaPage, observation: str) -> dict:
	"""Confirma el guardado en la interfaz y una única fila en la base de pruebas."""
	page.save()
	assert page.is_on_reservations_page(), page.error_message()
	reservation = find_reservation_by_observation(observation)
	assert reservation is not None, "La reserva aprobada no se encontró en la base de pruebas."
	assert count_reservations_by_observation(observation) == 1
	return reservation


def _assert_rejected(page: CrearReservaPage, observation: str, expected_message: str) -> None:
	"""Confirma el mensaje esperado y que la reserva rechazada no se persistió."""
	page.save()
	assert expected_message.lower() in page.error_message().lower(), page.error_message()
	assert find_reservation_by_observation(observation) is None


def test_tc_res_31_descuento_cero(login_recepcion, bd_limpia, app_url):
	"""TC-RES-31: un descuento de 0 % no resta importe al total."""
	page, observation = _form(login_recepcion, app_url, "TC-RES-31", discount="0")

	assert page.summary("resNoches") == "1"
	assert page.summary("resSubtotal") == "$45.00"
	assert page.summary("resDescuento") == "$0.00"
	assert page.summary("resImpuesto") == "$3.15"
	assert page.summary("resTotal") == "$48.15"

	reservation = _assert_saved(page, observation)
	assert Decimal(reservation["descuento"]) == Decimal("0.00")
	assert Decimal(reservation["subtotal"]) == Decimal("45.00")
	assert Decimal(reservation["impuestos"]) == Decimal("3.15")
	assert Decimal(reservation["total"]) == Decimal("48.15")


def test_tc_res_32_descuento_uno(login_recepcion, bd_limpia, app_url):
	"""TC-RES-32: el descuento mínimo de 1 % se calcula sobre la tarifa de habitación."""
	page, observation = _form(login_recepcion, app_url, "TC-RES-32", discount="1")

	expected_discount = (Decimal("45.00") * Decimal("0.01")).quantize(CENTAVO)
	assert expected_discount == Decimal("0.45")
	assert page.summary("resDescuento") == "$0.45"
	assert page.summary("resSubtotal") == "$45.00"
	assert page.summary("resImpuesto") == "$3.15"
	assert page.summary("resTotal") == "$47.70"

	reservation = _assert_saved(page, observation)
	assert Decimal(reservation["descuento"]) == expected_discount
	assert Decimal(reservation["total"]) == Decimal("47.70")


def test_tc_res_33_descuento_99(login_recepcion, bd_limpia, app_url):
	"""TC-RES-33: acepta el descuento máximo de dos dígitos y refleja el cálculo."""
	page, observation = _form(login_recepcion, app_url, "TC-RES-33", discount="99")

	expected_discount = (Decimal("45.00") * Decimal("0.99")).quantize(CENTAVO)
	assert expected_discount == Decimal("44.55")
	assert page.summary("resDescuento") == "$44.55"
	assert page.summary("resSubtotal") == "$45.00"
	assert page.summary("resImpuesto") == "$3.15"
	assert page.summary("resTotal") == "$3.60"

	reservation = _assert_saved(page, observation)
	assert Decimal(reservation["descuento"]) == expected_discount
	assert Decimal(reservation["total"]) == Decimal("3.60")


def test_tc_res_34_descuento_no_numerico(login_recepcion, bd_limpia, app_url):
	"""TC-RES-34: la interfaz impide letras y signo negativo en el descuento."""
	page, observation = _form(login_recepcion, app_url, "TC-RES-34")

	page.set_discount("-1")
	assert "-" not in page.value(page.discount)
	page.set_discount("abc")
	assert page.value(page.discount) == ""

	page.save()
	assert page.required_summary_text() == "Todos los campos son obligatorios."
	assert find_reservation_by_observation(observation) is None
	assert count_reservations_by_observation(observation) == 0


def test_tc_res_35_estado_pendiente(login_recepcion, bd_limpia, app_url):
	"""TC-RES-35: guarda una reserva nueva con estado Pendiente."""
	page, observation = _form(login_recepcion, app_url, "TC-RES-35", status_value="1")

	assert _selected_status(page) == "1"
	reservation = _assert_saved(page, observation)
	assert reservation["id_estado_reserva"] == 1


def test_tc_res_36_estado_confirmada(login_recepcion, bd_limpia, app_url):
	"""TC-RES-36: guarda una reserva nueva con estado Confirmada."""
	page, observation = _form(login_recepcion, app_url, "TC-RES-36", status_value="2")

	assert _selected_status(page) == "2"
	reservation = _assert_saved(page, observation)
	assert reservation["id_estado_reserva"] == 2


def test_tc_res_37_estado_cancelada(login_recepcion, bd_limpia, app_url):
	"""TC-RES-37: permite crear directamente una reserva Cancelada desde el selector."""
	page, observation = _form(login_recepcion, app_url, "TC-RES-37", status_value="3")

	assert _selected_status(page) == "3"
	reservation = _assert_saved(page, observation)
	assert reservation["id_estado_reserva"] == 3


def test_tc_res_38_estado_en_curso(login_recepcion, bd_limpia, app_url):
	"""TC-RES-38: rechaza crear directamente una reserva En curso."""
	page, observation = _form(login_recepcion, app_url, "TC-RES-38", status_value="4")

	assert _selected_status(page) == "4"
	_assert_rejected(
		page,
		observation,
		"El estado En curso o Finalizada se asigna desde Check-In / Check-Out.",
	)


def test_tc_res_39_estado_finalizada(login_recepcion, bd_limpia, app_url):
	"""TC-RES-39: rechaza crear directamente una reserva Finalizada."""
	page, observation = _form(login_recepcion, app_url, "TC-RES-39", status_value="5")

	assert _selected_status(page) == "5"
	_assert_rejected(
		page,
		observation,
		"El estado En curso o Finalizada se asigna desde Check-In / Check-Out.",
	)


def test_tc_res_40_dos_servicios_activos(login_recepcion, bd_limpia, app_url):
	"""TC-RES-40: asocia dos servicios activos y guarda el mismo importe mostrado."""
	services = fetch_all(
		"SELECT id_servicio, nombre_servicio, precio "
		"FROM servicios WHERE activo = 1 ORDER BY id_servicio LIMIT 2"
	)
	assert len(services) == 2, "Se requieren al menos dos servicios activos."
	service_ids = [str(service["id_servicio"]) for service in services]
	services_total = sum(Decimal(str(service["precio"])) for service in services)
	subtotal = Decimal("45.00") + services_total
	tax = (subtotal * TASA_IMPUESTO).quantize(CENTAVO, rounding=ROUND_HALF_UP)
	total = subtotal + tax

	page, observation = _form(
		login_recepcion,
		app_url,
		"TC-RES-40",
		service_ids=tuple(service_ids),
	)

	assert set(page.selected_service_ids()) == set(service_ids)
	assert page.summary("resServicios") == _money(services_total)
	assert page.summary("resSubtotal") == _money(subtotal)
	assert page.summary("resImpuesto") == _money(tax)
	assert page.summary("resTotal") == _money(total)

	reservation = _assert_saved(page, observation)
	details = fetch_all(
		"SELECT id_servicio, cantidad, precio_unitario, subtotal "
		"FROM detalle_servicios WHERE id_reserva = %s ORDER BY id_servicio",
		(reservation["id_reserva"],),
	)
	assert len(details) == 2
	assert [str(detail["id_servicio"]) for detail in details] == service_ids
	assert sum(Decimal(str(detail["subtotal"])) for detail in details) == services_total

	# El importe persistido debe coincidir con el resumen que vio el recepcionista.
	assert Decimal(reservation["subtotal"]) == subtotal
	assert Decimal(reservation["impuestos"]) == tax
	assert Decimal(reservation["total"]) == total
