# Plan de pruebas — CU-04 Realizar Check-In

**Responsable:** Kelvin Atencio  
**Proyecto:** Hotel Solaris  
**Versión del plan:** 1.0 · 10 de diciembre de 2026  
**Estado:** diseño listo; ejecución pendiente. Ningún caso se declara aprobado o fallido sin ejecutar.

## 1. Introducción

Este plan define las verificaciones funcionales del registro de entrada de una reserva en Hotel Solaris. Se elaboró a partir del documento de casos de uso entregado y de la implementación en `CheckIn.aspx.vb`, `CheckInOutService.vb` y `CheckInOutRepositorio.vb` del repositorio. El documento adjunto describe **Crear reserva (CU-02)** y distribuye TC-RES-31 a TC-RES-40 a Kelvin; esas instrucciones son contexto de equipo y no definen los escenarios de este plan, que cubren **Check-In (CU-04)**.

## 2. Objetivos

- Comprobar que solo una reserva elegible puede iniciar Check-In.
- Verificar los controles de identidad, estado, fecha y saldo.
- Comprobar el horario normal y la ventana de llegada anticipada con recargo.
- Verificar que el estado de la reserva, la habitación, el registro de auditoría y el eventual voucher sean coherentes.
- Detectar duplicados, fallos parciales y resultados incorrectos en la ruta de pago del recargo.

## 3. Alcance

**Incluye:** listado de reservas para llegada; confirmación; reglas horarias; persistencia de estado y hora/usuario; ocupación de habitación; cargo anticipado del 25 %; navegación a Pagos con concepto `RCCI-{id}`; mensajes de validación y control de repetición.

**Fuera de alcance:** crear/modificar reservas; registrar el pago en sí (se prueba en CU-03); Check-Out; pruebas de carga, seguridad especializada y compatibilidad exhaustiva de navegadores.

## 4. Referencias y comportamiento esperado del código

- Pantalla: `HotelSolaris.Web/Modulos/Operaciones/CheckIn.aspx.vb`.
- Servicio: `HotelSolaris.Negocio/Servicios/CheckInOutService.vb`.
- Repositorio: `HotelSolaris.Datos/Repositorios/CheckInOutRepositorio.vb`.
- Actor autorizado: usuario con rol Recepción.
- Elegibilidad: el listado incluye estados Pendiente o Confirmada; el servicio valida existencia y usuario, saldo pendiente igual a cero, fecha de entrada hoy y hora no anterior a las 13:00.
- De 13:00 a antes de 15:00, se aplica servicio de recargo del 25 % del subtotal (una sola vez según el detalle existente), se registra la entrada y se redirige a `RegistrarPago.aspx` con voucher RCCI.
- Desde 15:00 hasta el final del día, se completa el registro sin recargo. El repositorio cambia la reserva a En curso, registra hora y usuario, y marca la habitación como Ocupada dentro de una transacción.
- Las condiciones de error se muestran en la pantalla y se vuelven a cargar las listas/métricas.

**Observación de riesgo a validar:** el servicio registra el Check-In antes de redirigir al pago del recargo anticipado. Confirmar si la regla de negocio acepta que la reserva quede En curso y la habitación Ocupada mientras el recargo todavía está pendiente. El código visible no condiciona ese cambio al pago posterior.

## 5. Estrategia y técnicas de diseño

- Pruebas funcionales de caja negra y comprobaciones de persistencia en base de datos.
- Partición de equivalencia: estados elegibles/no elegibles; saldo liquidado/pendiente; fecha de hoy/otra fecha; ventana horaria anticipada/normal/fuera de horario.
- Análisis de valores límite horario: antes de 13:00, 13:00, inmediatamente antes de 15:00, 15:00 y final del día.
- Prueba de transición: Pendiente o Confirmada → En curso; habitación disponible → Ocupada.
- Prueba de repetición e idempotencia para evitar doble Check-In y doble recargo.
- Prueba de manejo de excepción/transacción para confirmar que una falla no deja datos parciales.

## 6. Entorno, datos y preparación

- Aplicación Hotel Solaris ejecutándose con la base de pruebas aislada del equipo.
- Navegador de escritorio compatible con la aplicación; usuario de prueba de Recepción.
- Reloj del servidor alineado con la zona horaria configurada en la aplicación y MySQL.
- Datos controlados: reservas Pendiente y Confirmada con entrada hoy; reservas con entrada pasada/futura; una reserva con saldo pendiente y otra liquidada; habitación asociada en estado disponible; reserva inexistente o con estado En curso/Cancelada.
- Para probar horas exactas se requiere un reloj de prueba controlable o una preparación de datos/servicio que permita fijar el instante; registrar la hora real del servidor en la evidencia.
- Guardar antes/después: `reservas.id_estado_reserva`, `fecha_hora_checkin`, `id_usuario_checkin`; `habitaciones.id_estado_habitacion`; filas de `detalle_servicios`; y mensaje/URL observados.
- Restaurar la base de pruebas antes de cada caso. Nunca ejecutar restauración sobre una base real.

## 7. Casos de prueba

| ID | Escenario / prerrequisito | Datos y pasos resumidos | Resultado esperado | Resultado obtenido | Estado | Evidencia |
|---|---|---|---|---|---|---|
| TC-CI-01 | Check-In normal; reserva Confirmada, entrada hoy, saldo 0; hora 15:00 o posterior | Iniciar sesión como Recepción, localizar la reserva, confirmar Check-In | Mensaje de éxito; reserva pasa a En curso con hora/usuario; habitación pasa a Ocupada; sin cargo RCCI | Pendiente de ejecución | Pendiente | Captura, URL y consulta antes/después |
| TC-CI-02 | Estado Pendiente elegible; hora normal | Repetir el flujo con reserva Pendiente liquidada | Mismo resultado de éxito; estado En curso y habitación Ocupada | Pendiente de ejecución | Pendiente | Captura y consulta antes/después |
| TC-CI-03 | Límite inferior permitido; saldo 0; hora 13:00 | Confirmar Check-In exactamente a las 13:00 | Check-In registrado; cargo RCCI = 25 % del subtotal; navegación a Pagos con `RCCI-{id}` | Pendiente de ejecución | Pendiente | Captura, detalle_servicios y URL |
| TC-CI-04 | Límite superior de recargo; saldo 0; hora inmediatamente antes de 15:00 | Confirmar Check-In a las 14:59:59 | Cargo RCCI del 25 % (si no estaba aplicado) y redirección a Pagos | Pendiente de ejecución | Pendiente | Captura, detalle_servicios y URL |
| TC-CI-05 | Límite inicio de horario normal; saldo 0; hora 15:00 | Confirmar Check-In exactamente a las 15:00 | Sin cargo RCCI; mensaje de éxito normal; reserva En curso y habitación Ocupada | Pendiente de ejecución | Pendiente | Captura y consulta de detalle |
| TC-CI-06 | Llegada demasiado temprana; reserva válida hoy; hora 12:59:59 | Intentar confirmar Check-In | Rechazo con mensaje de regla horaria; sin cambio de estado/habitación, sin cargo ni auditoría de éxito | Pendiente de ejecución | Pendiente | Captura y comparación antes/después |
| TC-CI-07 | Saldo pendiente positivo | Intentar Check-In de reserva de hoy antes de las 13:00 y con saldo > 0 | Rechazo por saldo pendiente y sin modificación. Registrar si el mensaje de saldo prevalece sobre el mensaje horario | Pendiente de ejecución | Pendiente | Captura, pagos y estado antes/después |
| TC-CI-08 | Fecha de entrada distinta de hoy | Intentar operación para reserva futura y luego pasada (si aparece en la lista) | Rechazo indicando que el día no corresponde; no cambia reserva/habitación ni agrega cargo | Pendiente de ejecución | Pendiente | Captura y consultas antes/después |
| TC-CI-09 | Sin reserva seleccionada / ID ausente o no numérico | Confirmar sin selección o alterar el campo oculto en entorno de prueba | Validación “Debe seleccionar una reserva válida”; lista vuelve a cargarse; no hay cambios | Pendiente de ejecución | Pendiente | Captura de mensaje y estado |
| TC-CI-10 | Reserva inexistente o ID positivo que no existe | Enviar ID inexistente por el flujo controlado de pruebas | Rechazo “La reserva no existe”; no hay cambios | Pendiente de ejecución | Pendiente | Mensaje y consulta por ID |
| TC-CI-11 | Reserva en estado En curso/Cancelada/Finalizada o Check-In duplicado | Repetir confirmación después del éxito, o usar reserva no elegible | No se permite una segunda transición; el estado/habitación no se duplican y no se agrega segundo RCCI | Pendiente de ejecución | Pendiente | Dos intentos, estado y conteo de cargos |
| TC-CI-12 | Fallo al actualizar habitación después de actualizar reserva | Simular error transitorio de BD en entorno aislado durante la transacción | Rollback completo: ni reserva En curso ni habitación parcialmente ocupada | Pendiente de ejecución | Pendiente | Log controlado y consultas antes/después |
| TC-CI-13 | Recargo early ya existente en detalle de servicios | Preparar reserva para franja 13:00–14:59 con RCCI ya asociado; ejecutar Check-In | No crear un segundo detalle RCCI; voucher estable; monto no se duplica | Pendiente de ejecución | Pendiente | Conteo e importe antes/después |
| TC-CI-14 | Acceso sin sesión o rol distinto de Recepción | Abrir pantalla e intentar envío directo de confirmación | Acceso denegado/redirección; sin cambios persistidos | Pendiente de ejecución | Pendiente | Captura y consulta de estado |

### Criterio para completar resultados

Por cada caso ejecutado, completar las columnas de resultado y estado como **Aprobado** solo si todos los resultados esperados se verifican; usar **Fallido** si hay una desviación; conservar **Pendiente** si no se ejecutó. Adjuntar evidencia sin credenciales ni datos personales reales. Para TC-CI-04, fijar el instante de forma que esté antes de 15:00 y documentar la precisión disponible del reloj.

## 8. Criterios de entrada y salida

**Entrada:** versión identificada de la aplicación; entorno y base desechable disponibles; fixtures de datos revisadas; usuario de recepción funcional; hora del servidor confirmada.  
**Salida:** todos los casos ejecutados o con motivo de bloqueo; resultados y evidencias completados; cero defectos críticos de transición o doble cargo; riesgos observados comunicados al equipo.

## 9. Severidad y reporte de defectos

- **Crítica:** reserva cambia de estado o habitación incorrectamente; doble cargo; inconsistencia persistente; acceso no autorizado con efecto.
- **Alta:** reserva válida no puede procesarse o se acepta una no elegible; cálculo/flujo de recargo incorrecto.
- **Media:** mensaje, métrica, listado o voucher incorrecto sin corrupción de estado.
- **Baja:** presentación o texto que no impide completar la operación.

Cada defecto debe incluir ID del caso, versión, hora/entorno, pasos, resultado esperado/obtenido, evidencia y estado de datos antes/después.

## 10. Riesgos, supuestos y límites

- El servicio usa `DateTime.Now`; el cambio de fecha y zona horaria del host afecta elegibilidad y límites.
- La lista recupera reservas Pendiente/Confirmada sin filtrar explícitamente por fecha; casos de fecha diferente pueden aparecer y fallar al confirmar. Validar el comportamiento real.
- El control de estado del UPDATE evita registrar dos veces una reserva que ya dejó los estados 1/2, pero los errores deben comprobarse de extremo a extremo.
- El recargo se asocia después de cambiar la reserva a En curso; definir con el equipo si el pago debe preceder a la ocupación o si el voucher pendiente es aceptable.
- Este documento diseña pruebas; no afirma que estas pruebas se hayan ejecutado ni que la aplicación haya superado los casos.

## 11. Trazabilidad

| Requisito / regla | Casos |
|---|---|
| Acceso de recepción | TC-CI-14 |
| Estados elegibles y transición a En curso | TC-CI-01, 02, 11 |
| Saldo liquidado | TC-CI-01 a 06; TC-CI-07 |
| Fecha de entrada | TC-CI-01 a 05, 08 |
| Límite horario y recargo anticipado | TC-CI-03 a 06, 13 |
| Habitación ocupada y atomicidad | TC-CI-01, 02, 06–12 |
| Selección/identificador inválido y no existente | TC-CI-09, 10 |
| Registro de auditoría | TC-CI-01, 02, 06–08 |

## Anexo A. Diagramas

- [Diagrama de casos de uso de Check-In](diagramas/Diagrama_Casos_de_Uso_CheckIn.png)
- [Diagrama de secuencia de Check-In](diagramas/Diagrama_Secuencia_CheckIn.png)
