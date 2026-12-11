# Cambio de aplicación relacionado con TC-RES-31 a TC-RES-40

## Defecto observado en el ciclo 1

El binario `HotelSolaris.Web.dll` que se usó en el ciclo 1 conservaba un defecto en `Modulos/Reservas/CrearReserva.aspx.vb`: la fecha de entrada se asignaba a `Date.Today` en cada carga de la página, incluidos los postbacks. Al enviar el formulario, la fecha volvía al día actual y la estadía quedaba desde hoy hasta el día +31. Esa estadía chocaba con la reserva semilla de la habitación 101 (día +10 al +12) y el sistema rechazaba el guardado.

Siete de los diez casos fallaron por esa causa. Los tres casos de rechazo (`TC-RES-34`, `TC-RES-38` y `TC-RES-39`) no llegaban a persistir y por eso aprobaban en ambos ciclos.

## Corrección aplicada en el código fuente

La asignación de la fecha se movió dentro del bloque `If Not IsPostBack`, de modo que solo ocurre en la primera carga:

```vb
Protected Sub Page_Load(ByVal sender As Object, ByVal e As EventArgs) Handles Me.Load
    If Not SeguridadPagina.ValidarAcceso(Me, SeguridadPagina.Recepcionista) Then Return
    If Not IsPostBack Then
        txtFechaEntrada.Text = Date.Today.ToString("yyyy-MM-dd")
        CargarUsuario()
        CargarCatalogos()
        txtFechaSalida.Text = String.Empty
    End If
End Sub
```

El código fuente corregido ya está en `main` del repositorio. El ciclo 2 se ejecutó contra una compilación de ese código y aprobó los 10 escenarios. No se versionan binarios recompilados en esta carpeta.
