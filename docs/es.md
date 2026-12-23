[![Kaiso System · Cómo funciona el restaurante · KDS · WhatsApp · Karol](kaiso-es.svg)](operations.md)

# Kaiso System · Guía de integración

[English](../README.md) · [Português](pt.md) · [Contrato OpenAPI](openapi.json)

## Cómo funciona el restaurante

El KDS es la pantalla de cocina. Cuando el equipo cambia un pedido a en preparación o listo, Kaiso actualiza la cocina. Con WhatsApp conectado, Karol puede atender a los clientes y la plataforma puede enviar confirmaciones y avisos. El SDK consulta y actualiza estados. Kaiso gestiona la conexión del número y los eventos en tiempo real.

- Reservas — consulta horarios, reserva, busca por código o cancela con verificación adicional. El equipo puede confirmar, cambiar la fecha, ajustar comensales y límites diarios y registrar asistencia o ausencia. Comprueba el aforo antes de cambiar la reserva.
- Reparto — guarda la dirección con autorización y consulta preparación, salida y entrega. El mapa y la hora estimada dependen de la configuración y del repartidor.
- Sala — consulta mesas libres, reservadas u ocupadas. La cola local en Python llama al primer grupo que cabe en la mesa y registra la ocupación. No se sincroniza automáticamente con la sala.

[SDK · 19 operaciones](operations.md) · [OpenAPI](openapi.json)

## Simula una venta

Con Python 3.10+, Node.js 22+ y OpenSSL 1.1.1+ instalados, ejecuta desde la raíz del proyecto:

```sh
python3 demo.py
```

Abre la dirección local indicada. Elige **Read menu** para consultar el producto de prueba. En **Submit an order**, pulsa **Run locally** dos veces. El número de pedido se mantiene. Cambia la cantidad sin modificar el identificador para comprobar el error 409. Para otra compra utiliza un identificador nuevo. Ctrl+C cierra la sesión y borra los datos.

Para reservar, consulta **Find a table** antes de **Reserve a table**. Utiliza datos ficticios. La página principal funciona sin conexión. Swagger en /swagger carga recursos externos y es de solo lectura.

## Integra desde el servidor

Copia [kaiso.py](../kaiso.py) o [kaiso.mjs](../kaiso.mjs). Consulta los ejemplos en [Python](../examples/checkout.py) y [Node](../examples/checkout.mjs). La demo configura las variables automáticamente.

| Método | Uso |
|---|---|
| menu(id) | Carta del restaurante |
| availability(date, guests) | Fecha local AAAA-MM-DD y número de comensales |
| reserve(data, token) | Reserva con consentimiento real e Idempotency-Key |
| order(data, token) | Pedido con X-Idempotency-Key |

Configura KAISO_ORIGIN con el origen HTTPS de confianza, sin ruta. Guarda KAISO_KEY en el servidor para las reservas. Conserva un UUID por operación. Ante un fallo, comprueba el estado antes de repetir el envío. Valida productos, precios, pago y horarios en un entorno de pruebas. La simulación no acredita la compatibilidad con producción.
