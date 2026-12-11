# Plan de Pruebas Automatizadas — Crear reserva (SISTEMA HOTELERO)

## Alcance

- **Caso de uso:** CU-02 — Crear reserva.
- **Alcance del grupo:** cuatro integrantes prueban el mismo caso de uso; 10 escenarios por persona, 40 en total.
- **Responsable de esta sección:** Persona 4 — Kelvin Atencio (`kelvina`).
- **Escenarios:** `TC-RES-31` a `TC-RES-40`: descuentos, estados de reserva y servicios.
- **Precondición general:** iniciar sesión con un usuario de recepción y usar datos de prueba conocidos; habitación 101 disponible (capacidad 1, tarifa $45.00), cliente activo y servicios activos.
- **Fechas:** se calculan con `date.today()` (+30 y +31 días) para obtener una noche y evitar la reserva semilla de solapamiento, que ocupa la habitación 101 del día +10 al +12.
- **Repositorio:** [https://github.com/inselse/HotelSolaris](https://github.com/inselse/HotelSolaris), carpeta `hotel-solaris-tests/`.
- **Herramientas:** Python 3.11.9, pytest, Selenium 4, Page Objects, IIS Express y MySQL local.
- **Archivo:** `tests/test_crear_reserva_kelvina_31_40.py`. No se modificaron `conftest.py`, `pages/`, `db/database.py`, `pytest.ini` ni `requirements.txt`.

Para la verificación se usó una instancia MySQL aislada en el puerto 3307 con la base desechable `sistema_hotelero_test` y una copia local de la aplicación apuntando a ese esquema. La fixture `bd_limpia` ejecuta `db/restaurar.sql` antes de cada escenario y restaura los datos semilla; esta configuración es destructiva y no debe reutilizarse contra una base real.

## Persona 4 — Descuentos, estados y servicios

| ID | Ítem de prueba | Prerrequisitos | Datos de entrada | Resultado esperado | Resultado obtenido | Estado (Aprobado/Fallido) | % Aprobación Ciclo de Prueba Automatizada 1 | % Aprobación Ciclo de Prueba Automatizada 2 | Evidencia/captura |
|---|---|---|---|---|---|---|---|---:|---:|---|
| TC-RES-31 | Descuento de 0 % | Habitación 101 disponible; cliente activo | 1 huésped; 1 noche; descuento `0`; estado Pendiente | Subtotal $45.00, descuento $0.00, impuesto $3.15 y total $48.15, tanto en el resumen como en la base. | C1: el resumen fue correcto, pero al guardar se rechazó por solapamiento con la reserva semilla. C2: reserva creada con los cuatro importes esperados. | Aprobado (C2) | 0 % | 100 % | Reportes JUnit; [captura C1](../evidencias/test_crear_reserva_kelvina_31_40_test_tc_res_31_descuento_cero_ciclo1.png) |
| TC-RES-32 | Descuento mínimo de 1 % | Habitación 101 disponible | Descuento `1`; 1 noche | Descuento $0.45 sobre la tarifa; total $47.70; el importe persistido coincide. | C1: rechazada al guardar por el mismo solapamiento. C2: descuento $0.45 y total $47.70 guardados. | Aprobado (C2) | 0 % | 100 % | Reportes JUnit; [captura C1](../evidencias/test_crear_reserva_kelvina_31_40_test_tc_res_32_descuento_uno_ciclo1.png) |
| TC-RES-33 | Descuento máximo de dos dígitos (99 %) | Habitación 101 disponible | Descuento `99`; 1 noche | Descuento $44.55; total $3.60; la base conserva ambos importes. | C1: rechazada al guardar por el mismo solapamiento. C2: descuento $44.55 y total $3.60 guardados. | Aprobado (C2) | 0 % | 100 % | Reportes JUnit; [captura C1](../evidencias/test_crear_reserva_kelvina_31_40_test_tc_res_33_descuento_99_ciclo1.png) |
| TC-RES-34 | Descuento no numérico y negativo | Formulario completo salvo el descuento | Intentar `-1` y luego `abc` en el descuento; guardar | La interfaz impide el signo y las letras; al guardar sin descuento muestra «Todos los campos son obligatorios.» y no crea la reserva. | C1 y C2: el campo rechazó ambos valores, mostró la validación y no se persistió ninguna reserva. | Aprobado | 100 % | 100 % | Reportes JUnit |
| TC-RES-35 | Estado Pendiente | Habitación 101 disponible | Estado `Pendiente` (id 1) | Se guarda la reserva con `id_estado_reserva = 1`. | C1: rechazada al guardar por solapamiento. C2: reserva creada en estado Pendiente. | Aprobado (C2) | 0 % | 100 % | Reportes JUnit; [captura C1](../evidencias/test_crear_reserva_kelvina_31_40_test_tc_res_35_estado_pendiente_ciclo1.png) |
| TC-RES-36 | Estado Confirmada | Habitación 101 disponible | Estado `Confirmada` (id 2) | Se guarda la reserva con `id_estado_reserva = 2`. | C1: rechazada al guardar por solapamiento. C2: reserva creada en estado Confirmada. | Aprobado (C2) | 0 % | 100 % | Reportes JUnit; [captura C1](../evidencias/test_crear_reserva_kelvina_31_40_test_tc_res_36_estado_confirmada_ciclo1.png) |
| TC-RES-37 | Estado Cancelada | Habitación 101 disponible | Estado `Cancelada` (id 3) | Se permite crear directamente la reserva y se guarda con `id_estado_reserva = 3`. | C1: rechazada al guardar por solapamiento. C2: reserva creada en estado Cancelada. | Aprobado (C2) | 0 % | 100 % | Reportes JUnit; [captura C1](../evidencias/test_crear_reserva_kelvina_31_40_test_tc_res_37_estado_cancelada_ciclo1.png) |
| TC-RES-38 | Estado En curso | Habitación 101 disponible | Estado `En curso` (id 4) | Se rechaza la creación directa con el mensaje «El estado En curso o Finalizada se asigna desde Check-In / Check-Out.» y no se crea la reserva. | C1 y C2: rechazo con el mensaje esperado; no se creó ninguna reserva. | Aprobado | 100 % | 100 % | Reportes JUnit |
| TC-RES-39 | Estado Finalizada | Habitación 101 disponible | Estado `Finalizada` (id 5) | Se rechaza la creación directa con el mismo mensaje y no se crea la reserva. | C1 y C2: rechazo con el mensaje esperado; no se creó ninguna reserva. | Aprobado | 100 % | 100 % | Reportes JUnit |
| TC-RES-40 | Dos servicios activos | Habitación 101 disponible; al menos dos servicios activos | Desayuno ($8.00) y Estacionamiento ($5.00); 1 noche | Servicios $13.00, subtotal $58.00, impuesto $4.06 y total $62.06; se guardan dos filas en `detalle_servicios`. | C1: importes correctos en pantalla, pero rechazada al guardar por solapamiento. C2: reserva y dos detalles guardados con los importes esperados. | Aprobado (C2) | 0 % | 100 % | Reportes JUnit; [captura C1](../evidencias/test_crear_reserva_kelvina_31_40_test_tc_res_40_dos_servicios_activos_ciclo1.png) |

Los importes se calcularon con la tarifa semilla de la habitación 101 ($45.00 por noche) y el impuesto del 7 %.

## Criterio y promedio de aprobación

Para cada escenario ejecutado se registra **100 %** si se aprueba y **0 %** si falla. Los casos omitidos o no ejecutados quedan pendientes y no participan en el promedio:

`Promedio del ciclo = casos aprobados / (casos aprobados + casos fallidos) × 100`

`Delta = promedio del ciclo 2 - promedio del ciclo 1` (puntos porcentuales).

Con 10 pruebas binarias, el promedio individual cambia en saltos de 10 puntos porcentuales. El objetivo grupal de mejora de 3–5 % se mide sobre el conjunto integrado de 40 escenarios de CU-02, no sobre los 10 de una persona; no se debe alterar ni ponderar el resultado para aparentar ese delta.

## Metodología de los ciclos

- **Ciclo 1:** se ejecutaron los 10 escenarios contra el binario `HotelSolaris.Web.dll` incluido en el repositorio. Ese build conserva el defecto por el cual `Page_Load` restablecía la fecha de entrada a la fecha actual en cada postback. Al completar el formulario, la estadía quedaba desde hoy hasta el día +31 y chocaba con la reserva semilla de la habitación 101 (día +10 al +12). El defecto es de la aplicación, no de los escenarios: los casos que no llegan a persistir una reserva (TC-RES-34, TC-RES-38 y TC-RES-39) aprueban en ambos ciclos.
- **Ciclo 2:** se recompiló la aplicación desde el código fuente corregido (`Page_Load` solo asigna la fecha cuando `Not IsPostBack`) y se repitieron exactamente los mismos 10 escenarios. Los siete casos que intentaban guardar una reserva pasaron a aprobar.
- **Aislamiento:** IIS Express en `http://localhost:55999`, MySQL temporal en el puerto 3307 y base `sistema_hotelero_test`. No se usó la base real del equipo.

## Ejecución realizada

| Fecha | Actividad | Responsable | Evidencia |
|---|---|---|---|
| 9 dic. 2026 | Preparar MySQL aislado, IIS Express y `.env` local | Kelvin Atencio | Configuración local; no incluir credenciales |
| 9 dic. 2026 | Implementar TC-RES-31 a TC-RES-40 con verificaciones de interfaz y base | Kelvin Atencio | `tests/test_crear_reserva_kelvina_31_40.py` |
| 9 dic. 2026 | Ejecutar la suite contra el binario versionado (ciclo 1) | Kelvin Atencio | [ciclo1_kelvina.xml](../reports/Ciclo_1/ciclo1_kelvina.xml) |
| 9 dic. 2026 | Recompilar la aplicación desde el código fuente corregido | Kelvin Atencio | Salida de MSBuild |
| 9 dic. 2026 | Repetir los mismos 10 escenarios (ciclo 2) | Kelvin Atencio | [ciclo2_kelvina.xml](../reports/Ciclo_2/ciclo2_kelvina.xml) |
| 9 dic. 2026 | Calcular el resumen personal y el delta | Kelvin Atencio | [resumen_kelvina.csv](../reports/Ciclo_1/resumen_kelvina.csv) |

## Resultados de los ciclos

- **Ciclo 1:** 3 aprobados de 10 ejecutados = **30 %**.
- **Ciclo 2:** 10 aprobados de 10 ejecutados = **100 %**.
- **Delta personal:** **+70 puntos porcentuales**.
- **Causa de los fallos iniciales:** el reinicio de la fecha de entrada en cada postback generaba una estadía de 31 noches desde hoy y la rechazaba el control de solapamiento de la base de datos.
- **Casos que ya aprobaban en C1:** TC-RES-34, TC-RES-38 y TC-RES-39 validan rechazos antes de guardar, por lo que no dependían de la fecha.

El resumen personal no sustituye el promedio general de CU-02: ese cálculo requiere los 40 escenarios del grupo.

## Ejecución y cálculo de resultados

Desde `hotel-solaris-tests`, con IIS Express y MySQL iniciados y `.env` apuntando a la base desechable:

```powershell
New-Item -ItemType Directory -Force reports\re_ejecuciones | Out-Null
$env:DB_ALLOW_RESET = "true"

$env:PYTEST_CYCLE = "ciclo1"
python -m pytest tests/test_crear_reserva_kelvina_31_40.py -m "cu02_crear_reserva and persona_kelvina and ciclo1" --junitxml=reports/re_ejecuciones/kelvina_ciclo1.xml --html=reports/re_ejecuciones/kelvina_ciclo1.html --self-contained-html

$env:PYTEST_CYCLE = "ciclo2"
python -m pytest tests/test_crear_reserva_kelvina_31_40.py -m "cu02_crear_reserva and persona_kelvina and ciclo2" --junitxml=reports/re_ejecuciones/kelvina_ciclo2.xml --html=reports/re_ejecuciones/kelvina_ciclo2.html --self-contained-html

python tools/resumen_ciclos.py reports/re_ejecuciones/kelvina_ciclo1.xml reports/re_ejecuciones/kelvina_ciclo2.xml --csv reports/re_ejecuciones/resumen_kelvina.csv
$env:DB_ALLOW_RESET = "false"
```

Los reportes históricos versionados son `reports/ciclo1_kelvina.xml` y `reports/ciclo2_kelvina.xml`. Las rutas de `re_ejecuciones/` son salidas nuevas y no reemplazan la evidencia archivada.

## Evidencia y cierre individual

- Capturas de código de TC-RES-31 a TC-RES-40.
- Reportes JUnit de ambos ciclos y resumen CSV.
- Siete capturas del ciclo 1 en `screenshots/`.
- URL del repositorio indicada en el alcance.
- **Conclusión de Kelvin:** el primer ciclo confirmó que el formulario perdía la fecha de entrada en cada postback, un defecto que solo se observa al combinar varios campos y guardar. Tras recompilar el código corregido, los diez escenarios aprobaron. Las verificaciones combinan la interfaz y MySQL, de modo que una reserva no se considera exitosa solo porque la pantalla muestre un mensaje; además, los casos de rechazo comprueban explícitamente que no quedó ninguna fila persistida.
