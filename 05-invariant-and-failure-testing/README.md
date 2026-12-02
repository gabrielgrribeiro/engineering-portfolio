<sub>[Engineering portfolio](../README.md) › Estudo 05 de 05</sub>

# Testes automatizados de invariantes e cenários de falha

| **Autor** | Gabriel Rodrigues Ribeiro |
|:---|:---|
| **Contexto** | Três sistemas internos: uma aplicação de gestão de amostras, uma plataforma analítica e uma aplicação de apoio ao laboratório |
| **Stack** | `Python` `Django` `pytest` `PostgreSQL` |
| **Período** | Outubro e novembro de 2026 |
| **PDF** | [invariant-and-failure-testing.pdf](invariant-and-failure-testing.pdf) · 2 páginas |

Os testes reunidos aqui partem de uma pergunta diferente de "a função devolve o valor certo?". Eles perguntam o que nunca pode acontecer, mesmo quando a rede cai, o processo morre ou outro usuário age ao mesmo tempo. O invariante é escrito primeiro, e só depois o teste provoca a falha que tenta quebrá-lo. Os exemplos vêm de três repositórios diferentes e usam apenas dados fictícios.

## Um invariante, várias falhas

O despacho de anotações para um sistema externo tem uma regra central: uma falha não pode virar várias. O teste cria dezoito efeitos fictícios e roda o worker real contra um transporte HTTP falso, que pode responder com erro 500, 401 ou 403, bloqueio de borda, timeout, falha de transporte, erro de aplicação, ACK malformado ou confirmação sem o marcador esperado. Em todos os modos, as asserções são as mesmas.

<p align="center">
  <img src="assets/dispatch-gate-matrix.svg" alt="Diagrama: 18 candidatos fictícios, em cada modo de falha (HTTP 500, 401/403, bloqueio, timeout, transporte, erro de app, ACK inválido e sem marcador), passam pelo worker real com transporte falso. Em todos os modos, os invariantes conferidos são: exatamente 1 envio, envio fora de transação do banco, 17 efeitos intactos (PENDING, 0 tentativas), gate SUSPENDED e log de erro com a transição.">
  <br>
  <sub><i>Matriz do teste do gate de despacho. Diagrama reconstruído; os modos e asserções seguem o teste existente.</i></sub>
</p>

O transporte falso não serve só para responder: ele registra se cada envio ocorreu dentro de uma transação aberta no banco. A asserção `in_transaction == [False]` captura um erro que nenhum código de retorno mostraria, que é segurar um lock do PostgreSQL enquanto se espera a rede.

## Concorrência e queda de processo

Para a concorrência, o transporte tem um modo que trava dentro do envio até receber um sinal. Uma thread entra no despacho e fica parada ali. Enquanto isso, o teste tenta processar outro efeito e retomar o gate como administrador, e as duas tentativas precisam ser recusadas. Depois o sinal é liberado e o primeiro efeito termina confirmado, com um único envio no total. O teste fixa uma intercalação específica, em vez de depender de sorte na ordem das threads.

A queda de processo é real: um subprocesso entra no despacho e chama `os._exit(23)`, que encerra sem executar blocos `finally`, como um *kill*. Ao reconectar, o teste confere que o gate continua `IN_FLIGHT`, que nenhum outro efeito consegue sair e que a retomada auditada não reenvia o efeito interrompido.

<p align="center">
  <img src="assets/process-crash-timeline.svg" alt="Linha do tempo: o subprocesso entra no despacho; os._exit(23) encerra sem executar blocos finally; na reconexão, o gate ainda está IN_FLIGHT; outro efeito fica bloqueado, com 0 envios; a retomada auditada não reenvia, e o efeito segue UNKNOWN.">
  <br>
  <sub><i>A queda é real: o processo filho termina sem executar blocos <code>finally</code>, como aconteceria com um <i>kill</i>.</i></sub>
</p>

Outros testes do mesmo arquivo forçam uma falha na gravação da auditoria, com `side_effect`, para conferir que a tentativa e o gate voltam juntos ao estado anterior. Também aplicam a migration sobre dados existentes, para conferir que o gate nasce suspenso.

## Autorização como fronteira, não como dado

Nos testes de autorização de recebimento, as concessões vêm de uma política fictícia e mutável, injetada no lugar da real. Ser mutável é o que permite testar revogação: a concessão é retirada entre o GET que monta o formulário e o POST que confirma, e o formulário antigo precisa ser recusado. O mesmo vale para o replay de uma operação já feita. Outros casos misturam identificadores de itens e solicitações, forjam parâmetros na URL e tornam a autoridade indisponível, para conferir que indisponibilidade nunca vira uma lista vazia aceita como sucesso nem gera escrita.

## Testar a própria suíte de contrato

Na plataforma analítica, um executor de aquisição de documentos ainda seria implementado sobre um navegador real. Antes disso, foi escrita uma suíte de conformidade, com funções de verificação que qualquer executor precisa passar, e ela roda contra um executor sintético. Para saber se a suíte detecta problemas, há um teste com um executor deliberadamente errado, que "abre a página" antes do registro de início. A suíte precisa falhar com ele. Um teste complementar percorre a árvore sintática do pacote e falha se um módulo importar algo fora da sua fronteira.

## Mutação: quando o teste passa pelo motivo errado

Um script desliga uma regra de cada vez no código-fonte, roda o teste que deveria cobri-la e restaura o arquivo em um `finally`:

```
# pseudocódigo do instrumento de mutação
para cada (regra, trecho_original, trecho_mutante, teste):
    substituir trecho_original por trecho_mutante
    resultado = rodar(teste)
    restaurar arquivo                 # sempre, mesmo com erro
    registrar MORTA se resultado falhou, senão SOBREVIVEU
```

Um mutante sobreviveu: desligar o teto de bytes na descompressão de ZIP não fez o teste do arquivo adulterado falhar. A investigação mostrou que quem recusava o arquivo era o próprio `zipfile`, ao detectar o CRC divergente, e não o contador. O teste foi reescrito para afirmar a causa real da recusa, o contador ficou como defesa redundante e a sobrevivência foi documentada.

## Testes que protegem o ambiente

Em outra aplicação, linhas de erro geradas pela suíte foram parar no log operacional e levaram a um diagnóstico errado. Depois disso, um teste passou a exercitar os handlers configurados e a comparar o tamanho e a data de modificação do log antes e depois. Outro teste confirma que `manage.py test` neutraliza o workspace pessoal e o gate de escrita, enquanto `runserver` mantém a configuração do usuário.

## O que existe e o que foi registrado

Os testes descritos existem nos repositórios. Há registros de execução aprovada para os testes do gate e de autorização, em rodadas de novembro sobre PostgreSQL descartável, e para os de isolamento, na validação do commit que os introduziu. O resultado da mutação é anterior e não foi reexecutado: alguns trechos-alvo do instrumento já não correspondem ao código atual, o que exige atualizá-lo antes de usar o resultado de novo. Nenhum teste foi reexecutado para este texto. Os testes de concorrência cobrem as intercalações que fixam, não todas as possíveis.

---

<sub>Diagramas e pseudocódigo reconstruídos. Código, testes e registros originais são privados.</sub>

[← 04 · Contexto verificável para agentes de IA](../04-knowledge-for-ai-agents/README.md) · [Índice](../README.md)
