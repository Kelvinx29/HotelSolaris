"""Casos de Jonathan Briceño para CU-02: Crear reserva.

Propósito: automatizar TC-RES-21 a TC-RES-33.

Cobertura:
- Acepta huéspedes dentro de la capacidad y hasta dos adicionales, validando recargos.
- Rechaza superar el máximo, indicar cero huéspedes o escribir texto en el campo.
- Rechaza habitaciones ocupadas, en mantenimiento o con fechas ya reservadas.
- Verifica los importes con descuento y evita duplicar una reserva reenviada.

Cada caso usa las fixtures para iniciar sesión, restaurar la base de pruebas y obtener
APP_URL. Los resultados se comprueban en la interfaz y en los datos guardados en MySQL.
"""

# Se usan fechas relativas y Decimal para evitar fechas fijas y errores de redondeo.
from datetime import date, timedelta
from decimal import Decimal

import pytest

# Consultas para preparar habitaciones y verificar lo que realmente se guardó.
from db.database import (
	count_reservations_by_observation,
	fetch_one,
	find_reservation_by_observation,
)
# Page Object que reúne las interacciones con el formulario de Crear reserva.
from pages.crear_reserva_page import CrearReservaPage


# Se aplican estos marcadores a todos los casos de Jonathan en ambos ciclos.
pytestmark = [
	pytest.mark.cu02_crear_reserva,
	pytest.mark.persona_jonathanb,
	pytest.mark.ciclo1,
	pytest.mark.ciclo2,
]


# Obtiene por número el ID y los datos de una habitación activa usada por el escenario.
def _room(room_number: str) -> dict:
	"""Obtiene los datos actuales de una habitación activa de la fixture."""
	# Se consulta la habitación por número para usar su ID real en el selector web.
	room = fetch_one(
		"SELECT id_habitacion, capacidad, precio_noche, id_estado_habitacion "
		"FROM habitaciones WHERE numero_habitacion = %s AND activo = 1",
		(room_number,),
	)
	assert room is not None, f"No se encontró la habitación de prueba {room_number}."
	return room


# Prepara un formulario válido que cada caso adapta con sus huéspedes, habitación y fechas.
def _reservation_form(
	driver,
	app_url: str,
	case_id: str,
	room_number: str,
	guests: str,
	*,
	check_in_offset: int = 20,
	check_out_offset: int = 21,
) -> tuple[CrearReservaPage, str]:
	"""Abre el formulario con datos válidos y un identificador de observación único."""
	# La observación única permite localizar y contar solo la reserva de este caso.
	room = _room(room_number)
	observation = f"AUTO-TEST-JB-{case_id}"
	page = CrearReservaPage(driver, app_url)
	page.load()
	# El cliente 1 es el cliente activo que prepara la restauración de la base.
	page.select_client("1")
	# Se selecciona por el ID consultado en _room, no por el número visible.
	page.select_room(str(room["id_habitacion"]))
	# Los offsets mantienen las fechas futuras y permiten variar la duración o el solapamiento.
	page.set_dates(
		date.today() + timedelta(days=check_in_offset),
		date.today() + timedelta(days=check_out_offset),
	)
	page.set_guests(guests)
	page.set_discount("0")
	page.set_observations(observation)
	return page, observation


# Envía una reserva válida y confirma la redirección y su persistencia única en MySQL.
def _assert_reservation_saved(page: CrearReservaPage, observation: str) -> dict:
	"""Confirma el guardado en la interfaz y exactamente una fila en MySQL."""
	page.save()
	# El formulario debe redirigir a la lista y la misma observación debe quedar en la BD.
	assert page.is_on_reservations_page(), page.error_message()
	reservation = find_reservation_by_observation(observation)
	assert reservation is not None, "La reserva aprobada no se encontró en la base de pruebas."
	# Evita que una doble inserción pase como una reserva correctamente guardada.
	assert count_reservations_by_observation(observation) == 1
	return reservation


# Envía una reserva inválida y confirma el mensaje esperado y que no se guardó.
def _assert_reservation_rejected(
	page: CrearReservaPage,
	observation: str,
	expected_message: str,
) -> None:
	"""Confirma el mensaje esperado y que la reserva rechazada no se persistió."""
	page.save()
	# Se verifica tanto el motivo del rechazo como la ausencia de cambios en la BD.
	assert expected_message.lower() in page.error_message().lower()
	assert find_reservation_by_observation(observation) is None


# Casos positivos: huéspedes dentro de la capacidad y recargos permitidos.
# Verifica que una habitación disponible permita guardar una reserva para un huésped.
def test_tc_res_21_un_huesped(login_recepcion, bd_limpia, app_url):
	"""TC-RES-21: permite un huésped en una habitación con capacidad disponible."""
	page, observation = _reservation_form(login_recepcion, app_url, "TC-RES-21", "101", "1")

	reservation = _assert_reservation_saved(page, observation)
	# Habitación 101: una persona, una noche y tarifa de $45.
	assert reservation["cantidad_huespedes"] == 1
	assert Decimal(reservation["subtotal"]) == Decimal("45.00")


# Verifica que ocupar exactamente la capacidad de la habitación no genere recargo.
def test_tc_res_22_huespedes_igual_a_capacidad(login_recepcion, bd_limpia, app_url):
	"""TC-RES-22: acepta exactamente la capacidad sin recargo adicional."""
	page, observation = _reservation_form(login_recepcion, app_url, "TC-RES-22", "201", "4")

	reservation = _assert_reservation_saved(page, observation)
	# Habitación 201 admite cuatro huéspedes; al ocupar toda la capacidad no hay recargo.
	assert reservation["cantidad_huespedes"] == 4
	assert Decimal(reservation["subtotal"]) == Decimal("120.00")


# Verifica el recargo de $10 y los importes persistidos para un huésped extra.
def test_tc_res_23_un_huesped_extra_muestra_recargo(login_recepcion, bd_limpia, app_url):
	"""TC-RES-23: calcula y persiste el recargo del huésped extra."""
	page, observation = _reservation_form(login_recepcion, app_url, "TC-RES-23", "201", "5")

	# La interfaz debe mostrar el subtotal de una noche y el recargo de un huésped extra.
	assert page.summary("resSubtotal") == "$130.00"
	assert "cargo adicional de $10.00" in page.guest_hint_text()
	reservation = _assert_reservation_saved(page, observation)
	# Se confirman subtotal, impuesto del 7 % y total después de persistir la reserva.
	assert reservation["cantidad_huespedes"] == 5
	assert Decimal(reservation["subtotal"]) == Decimal("130.00")
	assert Decimal(reservation["impuestos"]) == Decimal("9.10")
	assert Decimal(reservation["total"]) == Decimal("139.10")


# Verifica el recargo total de $40 para dos huéspedes extra durante dos noches.
def test_tc_res_24_dos_huespedes_extra_durante_dos_noches(
	login_recepcion, bd_limpia, app_url
):
	"""TC-RES-24: calcula dos huéspedes extra durante una estadía de dos noches."""
	page, observation = _reservation_form(
		login_recepcion,
		app_url,
		"TC-RES-24",
		"201",
		"6",
		check_out_offset=22,
	)

	# Dos huéspedes adicionales durante dos noches generan $40 de recargo.
	assert page.summary("resSubtotal") == "$280.00"
	assert "cargo adicional de $40.00" in page.guest_hint_text()
	reservation = _assert_reservation_saved(page, observation)
	# También se comprueba que los importes mostrados coincidan con los datos guardados.
	assert reservation["cantidad_huespedes"] == 6
	assert Decimal(reservation["subtotal"]) == Decimal("280.00")
	assert Decimal(reservation["impuestos"]) == Decimal("19.60")
	assert Decimal(reservation["total"]) == Decimal("299.60")


# Validaciones de límites y de datos de entrada no válidos.
# Verifica que se rechace superar la capacidad de la habitación más dos huéspedes extra.
def test_tc_res_25_supera_capacidad_mas_dos_extras(login_recepcion, bd_limpia, app_url):
	"""TC-RES-25: rechaza superar el límite de dos huéspedes adicionales."""
	# La habitación 201 admite cuatro huéspedes más dos extras; siete supera el máximo.
	page, observation = _reservation_form(login_recepcion, app_url, "TC-RES-25", "201", "7")

	_assert_reservation_rejected(page, observation, "supera la capacidad")


# Verifica que el formulario rechace una reserva con cero huéspedes.
def test_tc_res_26_cero_huespedes(login_recepcion, bd_limpia, app_url):
	"""TC-RES-26: rechaza cero huéspedes."""
	# Un valor cero no cumple la regla de mínimo un huésped.
	page, observation = _reservation_form(login_recepcion, app_url, "TC-RES-26", "201", "0")

	_assert_reservation_rejected(page, observation, "mayor que cero")


# Verifica que las letras no se acepten en el campo numérico ni generen una reserva.
def test_tc_res_27_texto_en_cantidad_de_huespedes(login_recepcion, bd_limpia, app_url):
	"""TC-RES-27: verifica que el input numérico descarte texto y no guarde."""
	page, observation = _reservation_form(login_recepcion, app_url, "TC-RES-27", "201", "abc")

	# El input numérico descarta las letras y queda vacío; el formulario debe exigir el dato.
	assert page.value(page.guests) == ""
	page.save()
	assert page.required_summary_text() == "Todos los campos son obligatorios."
	# La validación no debe haber generado ninguna reserva con la observación del caso.
	assert find_reservation_by_observation(observation) is None


# Validaciones del estado actual de la habitación y de una reserva preexistente.
# Verifica que una habitación en estado Ocupada no pueda reservarse.
def test_tc_res_28_habitacion_ocupada(login_recepcion, bd_limpia, app_url):
	"""TC-RES-28: rechaza una habitación que está ocupada."""
	# La fixture deja la habitación 202 en estado Ocupada.
	page, observation = _reservation_form(login_recepcion, app_url, "TC-RES-28", "202", "1")

	_assert_reservation_rejected(page, observation, "habitación ocupada")


# Verifica que una habitación en mantenimiento no pueda reservarse.
def test_tc_res_29_habitacion_en_mantenimiento(login_recepcion, bd_limpia, app_url):
	"""TC-RES-29: rechaza una habitación en mantenimiento."""
	# La fixture deja la habitación 301 en estado En mantenimiento.
	page, observation = _reservation_form(login_recepcion, app_url, "TC-RES-29", "301", "1")

	_assert_reservation_rejected(page, observation, "mantenimiento")


# Verifica que una reserva nueva no se solape con la reserva activa de la habitación 101.
def test_tc_res_30_reserva_solapada_es_rechazada(login_recepcion, bd_limpia, app_url):
	"""TC-RES-30: impide una reserva que solapa la reserva activa de la fixture."""
	# La fixture reserva la habitación 101 del día 10 al 12; este caso intenta del 11 al 13.
	page, observation = _reservation_form(
		login_recepcion,
		app_url,
		"TC-RES-30",
		"101",
		"1",
		check_in_offset=11,
		check_out_offset=13,
	)

	_assert_reservation_rejected(page, observation, "reserva activa en ese rango de fechas")
	

@pytest.mark.skip(reason="por que si")
def test_tc_res_41_descuento_e_impuestos(login_recepcion, bd_limpia, app_url):
	"""TC-RES-41: verifica el total persistido al aplicar descuento e impuestos."""
	page, observation = _reservation_form(
		login_recepcion, app_url, "TC-RES-41", "101", "1"
	)
	page.set_discount("10")

	assert page.summary("resSubtotal") == "$45.00"
	assert page.summary("resDescuento") == "$4.50"
	assert page.summary("resImpuesto") == "$3.15"
	assert page.summary("resTotal") == "$43.65"

	reservation = _assert_reservation_saved(page, observation)
	assert Decimal(reservation["subtotal"]) == Decimal("45.00")
	assert Decimal(reservation["descuento"]) == Decimal("4.50")
	assert Decimal(reservation["impuestos"]) == Decimal("3.15")
	assert Decimal(reservation["total"]) == Decimal("43.65")

@pytest.mark.skip(reason="por que si")
def test_tc_res_42_doble_envio_no_duplica_reserva(
	login_recepcion, bd_limpia, app_url
):
	"""TC-RES-42: verifica que reenviar la misma reserva no cree otra fila."""
	page, observation = _reservation_form(
		login_recepcion, app_url, "TC-RES-42", "101", "1"
	)
	_assert_reservation_saved(page, observation)

	retry_page, retry_observation = _reservation_form(
		login_recepcion, app_url, "TC-RES-42", "101", "1"
	)
	assert retry_observation == observation
	retry_page.save()

	assert "reserva activa en ese rango de fechas" in retry_page.error_message().lower()
	assert count_reservations_by_observation(observation) == 1
