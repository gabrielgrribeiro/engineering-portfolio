<sub>[← Portfólio](../../README.md)</sub>

# Outbox transacional para efeitos externos

Gabriel Rodrigues Ribeiro · Setembro a novembro de 2026<br>
Python, Django e PostgreSQL<br>
[Versão em PDF](outbox-transacional.pdf) · 2 páginas

Na aplicação, cada movimentação de amostra (separação, entrega ao laboratório, devolução) é um fato gravado no PostgreSQL. Alguns desses fatos também precisam virar uma anotação em um sistema externo, acessado por HTTP. O desenho parte de uma regra simples: o estado local é a autoridade e a anotação é consequência dele. Se o sistema externo estiver lento, fora do ar ou devolver algo ambíguo, a operação continua registrada e nada é desfeito.

## Fato e intenção no mesmo commit

O outbox foi implementado como uma tabela de efeitos ligada ao evento operacional. Quando um evento elegível é salvo, a intenção de anotação nasce na mesma transação, no estado `PENDING`, por meio de um `get_or_create` que evita duplicar a intenção. Cada evento tem um `operation_id` único e uma sequência única por item. Com isso, reenviar a mesma operação não cria um segundo fato no banco local. Escritas concorrentes passam por locks de linha na solicitação e no item, além de um controle de revisão. A resposta web termina no commit local, sem esperar o sistema externo.

<p align="center">
  <picture>
    <source media="(max-width: 700px)" srcset="diagramas/estreito/fluxo-do-outbox.svg">
    <img width="100%" src="diagramas/fluxo-do-outbox.svg" alt="Diagrama: o evento do item, com operation_id único, e a intenção de efeito PENDING são gravados na mesma transação PostgreSQL. A resposta web termina após o commit. Fora da requisição, o worker faz o envio HTTP e a leitura de confirmação. A rede fica fora da transação local.">
  </picture>
  <br>
  <sub><i>Fluxo conceitual do outbox. Nomes simplificados; não reproduz o esquema da aplicação.</i></sub>
</p>

## O worker

O processamento roda fora do request, como comando de gerenciamento do Django. A unidade systemd fica versionada, mas ativá-la é uma decisão operacional separada. Um *advisory lock* do PostgreSQL serializa as execuções que usam o mesmo banco, então duas instâncias não disputam a fila. Só entram efeitos `PENDING` ou `EFFECT_UNKNOWN`, e cada envio usa uma sessão recente do mesmo usuário que registrou o fato, nunca uma credencial genérica. Quando o sistema externo renova o token, ele volta a ser gravado cifrado. O modo `--dry-run` lista candidatos e sessões sem descriptografar tokens nem fazer chamadas.

## Evitar duplicidade do lado da aplicação

Os registros do projeto não mostram chave de idempotência no sistema externo, então a proteção contra anotação repetida fica na aplicação. Antes de qualquer chamada, a tentativa é contada e o efeito passa de `PENDING` para `EFFECT_UNKNOWN`, em transação própria. Se o processo cair no meio do envio, o efeito já está marcado como incerto. Um ACK HTTP não basta para declarar sucesso: o efeito só vira `CONFIRMED` quando uma leitura posterior encontra no sistema externo um marcador que identifica a solicitação e a operação. Um efeito incerto só volta a ser enviado depois que uma reconciliação por leitura indicar que a anotação não existe, e só em um ciclo posterior.

<p align="center">
  <picture>
    <source media="(max-width: 700px)" srcset="diagramas/estreito/estados-do-efeito.svg">
    <img width="100%" src="diagramas/estados-do-efeito.svg" alt="Diagrama de estados: PENDING passa a EFFECT_UNKNOWN antes do envio. De EFFECT_UNKNOWN, o efeito vai para CONFIRMED quando o marcador é lido, ou para REJECTED diante de rejeição explícita. Só volta a PENDING quando a leitura de reconciliação indica a ausência, e apenas em ciclo posterior.">
  </picture>
  <br>
  <sub><i>Estados de um efeito. Em <code>EFFECT_UNKNOWN</code>, novo envio fica bloqueado até a reconciliação.</i></sub>
</p>

Esse desenho reduz a chance de duplicidade, mas não a elimina. Ele depende de a leitura refletir o estado real do sistema externo: se uma anotação já gravada não aparecer na leitura, a reconciliação pode liberar um novo envio.

## Uma falha não pode virar várias

Uma reprodução local do worker, com transporte HTTP simulado, mostrou que o estado incerto protegia cada efeito isoladamente, mas não a fila. Depois de um erro 500, de um timeout ou de uma falha de leitura, o worker seguia para os próximos candidatos, e cada um recebia sua tentativa. A correção foi um gate de despacho persistente: uma linha única no banco, com `CHECK` limitando os estados a `READY`, `IN_FLIGHT` (com o efeito ativo) e `SUSPENDED`. O primeiro desfecho incerto ou rejeitado suspende o despacho, e a retomada exige uma ação explícita e auditada.

<p align="center">
  <picture>
    <source media="(max-width: 700px)" srcset="diagramas/estreito/suspensao-do-despacho.svg">
    <img width="100%" src="diagramas/suspensao-do-despacho.svg" alt="Ilustração: sem gate, cada um dos seis candidatos recebe uma tentativa. Com gate, há no máximo uma tentativa e o despacho fica suspenso.">
  </picture>
  <br>
  <sub><i>Ilustração do comportamento na reprodução simulada.</i></sub>
</p>

## Testes e limites

Os testes de persistência rodam em um cluster PostgreSQL local descartável. A identidade do banco é conferida antes de qualquer escrita, e o banco de teste é criado e destruído pelo runner. Os cenários incluem escrita concorrente, replay da mesma operação, CSRF, ciclos de entrega e devolução, gate e reconciliação. Também rodam `manage.py check` e a verificação de migrations pendentes. Esses testes cobrem os cenários escritos, não todas as intercalações possíveis. A propagação de falhas foi verificada com transporte simulado. Resultados em ambiente real não fazem parte deste material.

---

<sub>Diagramas reconstruídos. Código, esquemas e registros originais são privados.</sub>

[← Validação de interface](../validacao-de-interface/README.md) · [Portfólio](../../README.md) · [Regressão por impacto →](../regressao-por-impacto/README.md)
