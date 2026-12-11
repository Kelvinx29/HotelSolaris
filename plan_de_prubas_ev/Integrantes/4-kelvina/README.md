# Persona 4 — Kelvin Atencio

Paquete individual del proyecto **Hotel Solaris**. Cubre dos casos de uso desde la perspectiva de pruebas:

- **CU-02 Crear reserva:** 10 escenarios automatizados, `TC-RES-31` a `TC-RES-40`.
- **CU-04 Realizar Check-In:** plan de 14 escenarios (`TC-CI-01` a `TC-CI-14`), con ejecución pendiente.

## Contenido

| Carpeta | Qué contiene |
|---|---|
| `Plan/` | Plan de pruebas de Crear reserva y plan de Check-In con sus diagramas. |
| `tests/` | `test_crear_reserva_kelvina_31_40.py`, los 10 casos ejecutables. |
| `pages/` | `crear_reserva_page.py`, el Page Object usado por las pruebas. |
| `reports/Ciclo_1/` | Reporte JUnit y HTML del ciclo 1, resumen CSV y capturas de los fallos. |
| `reports/Ciclo_2/` | Reporte JUnit y HTML del ciclo 2. |
| `evidencias/` | Capturas de los fallos del ciclo 1 y respaldo de la demo (replay). |
| `codigo_aplicacion/` | Explicación de la corrección aplicada en `CrearReserva.aspx.vb`. |

## Resultados

| Ciclo | Casos aprobados | Porcentaje |
|---|---:|---:|
| Ciclo 1 | 3 de 10 | 30 % |
| Ciclo 2 | 10 de 10 | 100 % |

Delta personal: **+70 puntos porcentuales**. A nivel de grupo, CU-02 pasó de 27/40 (67.5 %) a 40/40 (100 %).

Los siete fallos del ciclo 1 tuvieron una sola causa: `Page_Load` restablecía la fecha de entrada en cada postback. El formulario terminaba con una estadía desde hoy hasta el día +31, que chocaba con la reserva semilla de la habitación 101. La corrección consistió en asignar la fecha solo cuando `Not IsPostBack`; después de recompilar, el ciclo 2 aprobó los 10 casos.

Los casos `TC-RES-34`, `TC-RES-38` y `TC-RES-39` validan rechazos antes de guardar, por eso ya aprobaban en el ciclo 1.

## Cómo reproducir

1. Seguir las instrucciones generales de `hotel-solaris-tests/README.md` para instalar Python, IIS Express y MySQL.
2. Usar una base desechable y `DB_ALLOW_RESET=true`; las pruebas restauran los datos semilla antes de cada caso.
3. Ejecutar desde `hotel-solaris-tests`:

```powershell
python -m pytest tests/test_crear_reserva_kelvina_31_40.py -m "cu02_crear_reserva and persona_kelvina and ciclo1" --junitxml=reports/ciclo1_kelvina.xml --html=reports/ciclo1_kelvina.html --self-contained-html
python -m pytest tests/test_crear_reserva_kelvina_31_40.py -m "cu02_crear_reserva and persona_kelvina and ciclo2" --junitxml=reports/ciclo2_kelvina.xml --html=reports/ciclo2_kelvina.html --self-contained-html
```

El plan de Check-In describe datos, pasos y evidencia esperada de cada caso, pero **no declara resultados**: al cierre de la entrega esos escenarios están pendientes de ejecución.

No se incluyen credenciales ni datos reales. Las capturas y reportes corresponden a la base de pruebas `sistema_hotelero_test`.
