# Pruebas automatizadas de Hotel Solaris

Suite de pruebas automatizadas para Hotel Solaris. Mantiene separados CU-02 **Crear reserva** para que sus ejecuciones y promedios no se mezclen.

Las pruebas usan Selenium para simular a un usuario de recepción y verifican tanto la respuesta de la interfaz como los datos persistidos. Los archivos Python incluyen docstrings con el objetivo de cada fixture, Page Object, helper y escenario; los comentarios de configuración explican los markers y las protecciones de la base.

## Alcance y estado

Los escenarios de CU-02 Crear reserva se distribuyen entre cuatro integrantes:

| Integrante | Archivo | Casos | Estado |
|---|---|---|---|
| Cristal Pinilla | `test_crear_reserva_cristalp_01_10.py` | `TC-RES-01` a `TC-RES-10` | Pendientes; C1 6/10, C2 10/10 |
| Jose Matos | `test_crear_reserva_josem_11_20.py` | `TC-RES-11` a `TC-RES-20` | Implementados; C1 8/10, C2 10/10 |
| Jonathan Briceño | `test_crear_reserva_jonathanb_21_30.py` | `TC-RES-21` a `TC-RES-30` | Implementados; C1 6/10, C2 10/10 |
| Kelvin Atencio | `test_crear_reserva_kelvina_31_40.py` | `TC-RES-31` a `TC-RES-40` | Implementados; C1 3/10, C2 10/10 |

Los 40 IDs se recopilan con pytest, pero **solo los veinte de Jonathan y Kelvin están implementados**. TC-RES-01 a TC-RES-20 siguen marcados `skip` para no presentar placeholders como aprobados. Los promedios actuales de Crear reserva son personales, no grupales. Los planes individuales están en [docs/plan_pruebas_jonathanb.md](docs/plan_pruebas_jonathanb.md) y [docs/plan_pruebas_kelvina.md](docs/plan_pruebas_kelvina.md).

CU-03 Registrar pago tiene una suite independiente de Jonathan en `tests/test_registrar_pago_jonathanb.py`, con diez casos TC-PAG y sus reportes. No sumar esos diez casos a los 40 escenarios de CU-02.

## Tecnologías

### Base

- Python 3.11.9 (versión fijada en `.python-version`).
- Entorno virtual `venv`.
- `pytest` como framework de pruebas.
- Selenium 4.
- Chrome o Edge.
- Selenium Manager para administrar los drivers sin configuración manual.

### Complementos

- `pytest-html` para reportes HTML de cada ciclo.
- `PyMySQL` para preparar y verificar datos en MySQL.
- `python-dotenv` para cargar configuración fuera del código.
- `pytest-xdist`, opcional para ejecución paralela cuando los datos estén aislados.

## Requisitos previos

1. Python 3.11.9 instalado.
2. Hotel Solaris ejecutándose localmente en Visual Studio/IIS Express.
3. MySQL o XAMPP iniciado.
4. Base local desechable creada y preparada; IIS Express y `.env` deben apuntar al mismo esquema.
5. Chrome o Edge instalado.
6. Un usuario de prueba con rol `Recepcionista`.
7. Un cliente activo y habitaciones de prueba con estados y capacidades conocidas.

La aplicación utiliza normalmente una conexión local similar a:

```text
Server=127.0.0.1;Port=3306;Database=sistema_hotelero_test;Uid=<usuario>;Pwd=<clave-local>;
```

La URL y las credenciales de las pruebas deben configurarse en `.env`, no en los archivos Python.

Para habilitar la restauración automática:

```text
DB_ALLOW_RESET=true
```

La fixture rechaza la operación cuando esta variable no está habilitada. La base configurada debe ser local y desechable; el restaurador elimina todas las reservas, pagos y detalles que encuentre en ese esquema.

## Instalación

Desde la carpeta `hotel-solaris-tests`, crear el entorno virtual.

### PowerShell

```powershell
py install 3.11.9
py -3.11.9 --version
py -3.11.9 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Si PowerShell bloquea la activación del entorno virtual, debe revisarse la política de ejecución de la máquina o utilizarse directamente el ejecutable de `.venv\Scripts`.

## Configuración

Copiar la plantilla de variables de entorno:

```powershell
Copy-Item .env.example .env
```

Editar `.env` con los datos del entorno local:

```text
APP_URL=http://localhost:xxxxx
BROWSER=auto
HEADLESS=false
TEST_USERNAME=usuario_recepcion_pruebas
TEST_PASSWORD=cambiar_esta_clave
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=sistema_hotelero_test
DB_USER=root
DB_PASSWORD=
DB_ALLOW_RESET=false
```

No se debe subir `.env` al repositorio. El archivo está excluido mediante `.gitignore`.

`DB_ALLOW_RESET` debe cambiarse a `true` únicamente cuando `DB_NAME` apunte a una base de datos exclusiva para pruebas. La fixture `bd_limpia` rechazará la restauración si esta protección no está habilitada.

## Selección del navegador

La variable `BROWSER` admite:

- `auto`: intenta utilizar Chrome primero y Edge como alternativa.
- `chrome`: fuerza Chrome.
- `edge`: fuerza Edge.

`HEADLESS` admite `true` o `false`:

- `false`: muestra la ventana del navegador, recomendado durante el desarrollo.
- `true`: ejecuta sin mostrar la ventana, útil para ejecuciones automatizadas.

Selenium Manager se encargará de resolver y administrar el driver correspondiente. No se debe descargar manualmente `chromedriver` ni `msedgedriver`.

## Estructura

```text
hotel-solaris-tests/
├── pages/                              # Page Objects de reserva, pagos y acceso
│   ├── base_page.py
│   ├── crear_reserva_page.py
│   ├── login_page.py
│   ├── registrar_pago_page.py
│   └── reservas_page.py
├── tests/                              # Casos automatizados y placeholders del grupo
│   ├── test_crear_reserva_cristalp_01_10.py
│   ├── test_crear_reserva_josem_11_20.py
│   ├── test_crear_reserva_jonathanb_21_30.py
│   ├── test_crear_reserva_kelvina_31_40.py
│   └── test_registrar_pago_jonathanb.py
├── db/
│   ├── restaurar.sql                   # Datos semilla; solo para BD desechable
│   └── README.md                       # Preparación segura de la base
├── reports/                            # Resultados históricos seleccionados para Git
├── screenshots/                        # Fallos históricos seleccionados para Git
├── docs/                               # Plan y guía de ejecución en otra laptop
├── tools/                              # Resumen CSV de ciclos de CU-02
├── conftest.py                         # Fixtures y evidencia de fallos
├── pytest.ini                          # Descubrimiento y markers de CU-02/CU-03
├── requirements.txt                    # Dependencias Python
├── .env.example                        # Plantilla sin credenciales reales
├── .python-version                     # Runtime Python requerido: 3.11.9
├── .gitignore
└── README.md
```

## Convenciones previstas

Las pantallas se modelarán mediante Page Objects, una clase por pantalla o responsabilidad principal:

- `LoginPage`: inicio de sesión.
- `CrearReservaPage`: formulario, fechas, huéspedes, descuento, estado, observaciones y servicios.
- `ReservasPage`: consulta de reservas y verificación de resultados.

Las pruebas deben:

- Utilizar fechas calculadas con `date.today()` y `timedelta`.
- Evitar fechas fijas salvo los casos que prueban explícitamente un año bisiesto.
- Usar datos conocidos y controlados.
- Verificar tanto los mensajes de validación como la ausencia o creación de la reserva.
- Guardar evidencia cuando una prueba falle.
- No depender del orden accidental de los registros.
- Mantener la base de datos en un estado conocido.

## Fixtures compartidas

`conftest.py` es el punto común para las siguientes fixtures:

- `driver`: crea y cierra Chrome o Edge.
- `login_recepcion`: inicia sesión con el usuario de recepción.
- `bd_limpia`: ejecuta `db/restaurar.sql` antes de los escenarios que modifican datos.
- Hook de fallo: guarda una captura de pantalla asociada al caso fallido.

La conexión a MySQL usa `DB_NAME`. IIS Express y las pruebas deben conectarse al mismo esquema local y desechable.

Los escenarios que creen o modifiquen reservas deben declarar `bd_limpia` junto con `login_recepcion`:

```python
def test_tc_res_01_crear_reserva_valida(login_recepcion, bd_limpia):
	...
```

## Base de datos

La base seleccionada es `DB_NAME` en `.env`; la conexión de IIS Express y la suite deben apuntar al mismo esquema de prueba. `db/restaurar.sql` no cambia de esquema con `USE`: se ejecuta en el seleccionado por la conexión. La restauración es destructiva y solo debe usarse en una base local desechable.

Los datos confirmados en los scripts incluidos son:

- Usuario de pruebas con rol `Recepcionista`, configurado mediante `.env`.
- Cliente activo y datos semilla definidos en los scripts de base de datos del proyecto.
- Habitaciones 101, 102, 201, 202 y 301.
- Estados de habitación `Disponible`, `Reservada`, `Ocupada` y `En mantenimiento`.
- Estados de reserva `Pendiente`, `Confirmada`, `Cancelada`, `En curso` y `Finalizada`.
- Servicios activos como `Desayuno`, `Estacionamiento` y `Servicio de lavandería`.

La restauración deja preparada una habitación ocupada, una habitación en mantenimiento y una reserva activa `AUTO-TEST-SOLAPAMIENTO` para probar cruces de fechas.

Debe existir información suficiente para cubrir:

- Usuario de recepción.
- Cliente activo.
- Habitaciones disponibles.
- Habitaciones ocupadas.
- Habitaciones en mantenimiento.
- Capacidades diferentes.
- Estados de reserva.
- Servicios activos.
- Reserva activa para probar solapamientos.

No se recomienda ejecutar pruebas en paralelo mientras se comparta la misma base de datos. `pytest-xdist` solo debe utilizarse cuando cada prueba tenga datos aislados y deje el entorno limpio.

## Markers

Los markers definidos en `pytest.ini` permiten filtrar por integrante o ciclo:

```text
persona_cristalp
persona_josem
persona_jonathanb
persona_kelvina
cu02_crear_reserva
cu03_registrar_pago
ciclo1
ciclo2
```

Usa `cu02_crear_reserva`.

## Ejecución

Desde esta carpeta y con IIS Express y MySQL iniciados, confirma primero que
`APP_URL` llegue a la aplicación y que el `.env` y la cadena de conexión local
de IIS Express apunten a la misma base de pruebas.

### Recopilar escenarios sin ejecutarlos

Este comando no inicia sesión ni restaura la base:

```powershell
python -m pytest --collect-only -q -k tc_res
```

Debe listar 40 IDs TC-RES; los placeholders aparecerán como pruebas recopiladas, pero al ejecutarse se omiten.

### Ejecutar los casos implementados de Crear reserva

Cada persona tiene diez escenarios. Se puede ejecutar una sola con su marker:

```powershell
New-Item -ItemType Directory -Force reports\re_ejecuciones | Out-Null
$env:DB_ALLOW_RESET = "true"
$env:PYTEST_CYCLE = "ciclo2"

python -m pytest tests/test_crear_reserva_jonathanb_21_30.py -m "cu02_crear_reserva and persona_jonathanb and ciclo2" --junitxml=reports/re_ejecuciones/cu02_jonathanb_ciclo2.xml --html=reports/re_ejecuciones/cu02_jonathanb_ciclo2.html --self-contained-html

python -m pytest tests/test_crear_reserva_kelvina_31_40.py -m "cu02_crear_reserva and persona_kelvina and ciclo2" --junitxml=reports/re_ejecuciones/cu02_kelvina_ciclo2.xml --html=reports/re_ejecuciones/cu02_kelvina_ciclo2.html --self-contained-html

$env:DB_ALLOW_RESET = "false"
```

### Ejecutar los 10 casos de Registrar pago

```powershell
New-Item -ItemType Directory -Force reports\re_ejecuciones | Out-Null
$env:DB_ALLOW_RESET = "true"
$env:PYTEST_CYCLE = "ciclo2"
python -m pytest tests/test_registrar_pago_jonathanb.py -m "cu03_registrar_pago and ciclo2" --junitxml=reports/re_ejecuciones/cu03_ciclo2.xml --html=reports/re_ejecuciones/cu03_ciclo2.html --self-contained-html
$env:DB_ALLOW_RESET = "false"
```

Las rutas de `re_ejecuciones/` son salidas nuevas y no pisan los reportes históricos versionados. El ciclo 1 guardado corresponde a la ejecución anterior a las correcciones; volver a correr el código corregido no reconstruye ese estado inicial.

### Ejecutar las pruebas de una persona

```powershell
python -m pytest -m "cu02_crear_reserva and persona_cristalp"
python -m pytest -m "cu02_crear_reserva and persona_josem"
python -m pytest -m "cu02_crear_reserva and persona_jonathanb"
python -m pytest -m "cu02_crear_reserva and persona_kelvina"
```

### Ejecutar un ciclo de una persona

```powershell
python -m pytest -m "cu02_crear_reserva and persona_jonathanb and ciclo1"
```

### Ejecutar un archivo concreto

```powershell
python -m pytest tests/test_crear_reserva_jonathanb_21_30.py
```

### Ejecutar un caso específico

Cuando los escenarios estén implementados con nombres individuales, se podrá ejecutar uno concreto con:

```powershell
python -m pytest tests/test_crear_reserva_jonathanb_21_30.py -k "tc_res_21"
```

## Ejecución paralela opcional

Para instalar soporte de ejecución paralela:

```powershell
pip install pytest-xdist
```

No se debe utilizar `-n auto` por defecto. Las pruebas pueden compartir clientes, habitaciones, servicios y reservas. El paralelismo solo debe habilitarse cuando los datos estén aislados:

```powershell
pytest -n 2
```

## Evidencias y resultados

Los archivos de ejecución nuevos quedan ignorados por Git. Se permiten en el repositorio únicamente los reportes históricos C1/C2 seleccionados, los resúmenes CSV de Jonathan y Kelvin y las capturas verificadas de fallos C1. `smoke.xml`, capturas de depuración, cachés y reportes temporales no forman parte de la evidencia final.

Para cada caso se debe registrar:

- ID del caso.
- Datos de entrada.
- Resultado esperado.
- Resultado obtenido.
- Estado: Aprobado o Fallido.
- Ruta de la captura o evidencia.
- Observación del defecto, si corresponde.

Un caso no debe marcarse como aprobado hasta haber sido ejecutado y verificado.

## Pendiente para completar el grupo

Antes de afirmar un promedio grupal de 40 pruebas, los responsables deben:

1. Implementar TC-RES-01–20, retirando `skip` solo cuando cada escenario tenga aserciones reales.
2. Ejecutar el mismo conjunto activo en ambos ciclos y guardar reportes completos.
3. Calcular el promedio grupal solo sobre los escenarios efectivamente ejecutados en ambos ciclos.

La guía reproducible para otra computadora está en [docs/ejecutar_en_otra_laptop.md](docs/ejecutar_en_otra_laptop.md).
