[![Kaiso System · Como o restaurante funciona · KDS · WhatsApp · Karol](kaiso-pt.svg)](operations.md)

# Kaiso System · Guia de integração

[English](../README.md) · [Español](es.md) · [Contrato OpenAPI](openapi.json)

## Como o restaurante funciona

O KDS é a tela da cozinha. Quando a equipe muda um pedido para em preparo ou pronto, o Kaiso atualiza a cozinha. Com o WhatsApp conectado, a Karol pode atender clientes e a plataforma pode enviar confirmações e avisos. O SDK consulta e altera estados. A conexão do número e os eventos em tempo real ficam no Kaiso.

- Reservas — consulte horários, reserve, consulte pelo código ou cancele com verificação adicional. A equipe pode confirmar, remarcar, ajustar pessoas e limite diário, registrar presença ou falta. Confira a lotação antes de remarcar.
- Entrega — salve o endereço com autorização e acompanhe preparo, saída e entrega. O mapa e a previsão dependem da configuração e dos dados do entregador.
- Salão — consulte mesas livres, reservadas ou ocupadas. A fila local em Python chama o primeiro grupo que cabe na mesa e registra a ocupação. Não há sincronização automática com o salão.

[SDK · 19 operações](operations.md) · [OpenAPI](openapi.json)

## Simule uma venda

Com Python 3.10+, Node.js 22+ e OpenSSL 1.1.1+ instalados, rode na raiz do projeto:

```sh
python3 demo.py
```

Abra o endereço local exibido. Escolha **Read menu** para ver o produto fictício. Em **Submit an order**, clique em **Run locally** duas vezes. O número do pedido permanece igual. Altere a quantidade, mantenha o identificador e observe o conflito 409. Para simular outra compra, troque o identificador. Ctrl+C encerra e apaga a sessão.

Para reservar, consulte **Find a table** antes de **Reserve a table**. Use dados fictícios. A página inicial funciona sem internet. O Swagger em /swagger carrega recursos externos e funciona em modo de leitura.

## Integre no servidor

Copie [kaiso.py](../kaiso.py) ou [kaiso.mjs](../kaiso.mjs). Consulte os exemplos em [Python](../examples/checkout.py) e [Node](../examples/checkout.mjs). O demonstrador configura as variáveis automaticamente.

| Método | Uso |
|---|---|
| menu(id) | Cardápio do restaurante |
| availability(date, guests) | Data local AAAA-MM-DD e número de pessoas |
| reserve(data, token) | Reserva com consentimento real e Idempotency-Key |
| order(data, token) | Pedido com X-Idempotency-Key |

Configure KAISO_ORIGIN com a origem HTTPS confiável, sem caminho. Mantenha KAISO_KEY no servidor para as reservas. Guarde um UUID por operação. Em caso de dúvida após uma falha, consulte o estado antes de reenviar. Valide itens, preços, pagamento e horários em homologação. O simulador não comprova compatibilidade com produção.
