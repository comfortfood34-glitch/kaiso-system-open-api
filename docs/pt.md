# Kaiso System · Guia de integração

[English](../README.md) · [Español](es.md) · [Contrato OpenAPI](openapi.json)

## Simule uma venda

Com Python 3.10+, Node.js 22+ e OpenSSL 1.1.1+ instalados, rode na raiz do projeto:

```sh
python3 demo.py
```

Abra o endereço local exibido. Escolha **Read menu** para ver o produto fictício. Em **Submit an order**, clique em **Run locally** duas vezes. O número do pedido permanece igual. Altere a quantidade, mantenha o identificador e observe o conflito 409. Para simular outra compra, troque o identificador. Ctrl+C encerra e apaga a sessão.

Para reservar, consulte **Find a table** antes de **Reserve a table**. Use dados fictícios. A página inicial funciona sem internet. O Swagger em /swagger carrega recursos externos e usa a chave de teste `sandbox`.

## Integre no servidor

Copie [kaiso.py](../kaiso.py) ou [kaiso.mjs](../kaiso.mjs). Consulte os exemplos em [Python](../examples/checkout.py) e [Node](../examples/checkout.mjs). O demonstrador configura as variáveis automaticamente.

| Método | Uso |
|---|---|
| menu(id) | Cardápio do restaurante |
| availability(date, guests) | Data local AAAA-MM-DD e número de pessoas |
| reserve(data, token) | Reserva com consentimento real e Idempotency-Key |
| order(data, token) | Pedido com X-Idempotency-Key |

Configure KAISO_ORIGIN com a origem HTTPS confiável, sem caminho. Mantenha KAISO_KEY no servidor para as reservas. Guarde um UUID por operação. Em caso de dúvida após uma falha, consulte o estado antes de reenviar. Valide itens, preços, pagamento e horários em homologação. O simulador não comprova compatibilidade com produção.
