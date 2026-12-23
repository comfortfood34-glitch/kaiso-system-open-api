# Kaiso System · Guía de integración

[English](../README.md) · [Português](pt.md) · [Contrato OpenAPI](openapi.json)

## Simula una venta

Con Python 3.10+, Node.js 22+ y OpenSSL 1.1.1+ instalados, ejecuta desde la raíz del proyecto:

```sh
python3 demo.py
```

Abre la dirección local indicada. Elige **Read menu** para consultar el producto de prueba. En **Submit an order**, pulsa **Run locally** dos veces. El número de pedido se mantiene. Cambia la cantidad sin modificar el identificador para comprobar el error 409. Para otra compra utiliza un identificador nuevo. Ctrl+C cierra la sesión y borra los datos.

Para reservar, consulta **Find a table** antes de **Reserve a table**. Utiliza datos ficticios. La página principal funciona sin conexión. Swagger en /swagger carga recursos externos y utiliza la clave de prueba `sandbox`.

## Integra desde el servidor

Copia [kaiso.py](../kaiso.py) o [kaiso.mjs](../kaiso.mjs). Consulta los ejemplos en [Python](../examples/checkout.py) y [Node](../examples/checkout.mjs). La demo configura las variables automáticamente.

| Método | Uso |
|---|---|
| menu(id) | Carta del restaurante |
| availability(date, guests) | Fecha local AAAA-MM-DD y número de comensales |
| reserve(data, token) | Reserva con consentimiento real e Idempotency-Key |
| order(data, token) | Pedido con X-Idempotency-Key |

Configura KAISO_ORIGIN con el origen HTTPS de confianza, sin ruta. Guarda KAISO_KEY en el servidor para las reservas. Conserva un UUID por operación. Ante un fallo, comprueba el estado antes de repetir el envío. Valida productos, precios, pago y horarios en un entorno de pruebas. La simulación no acredita la compatibilidad con producción.
