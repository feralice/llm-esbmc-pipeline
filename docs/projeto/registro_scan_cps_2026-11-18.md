# Registro de scans CPS: 18/11/2026

Registro técnico de trabalho. Os resultados são do pipeline com LLM e ESBMC e precisam de conferência manual antes de qualquer conclusão.

## Rodadas desta data

- **gpiozero** (commit `4e60a6a`, 20 funções, sem revisão de achados não verificáveis, pois o processo foi iniciado antes dessa mudança): 15 hipóteses, 2 `CONFIRMED` pelo ESBMC e 5 `REPRODUCED_CPYTHON`.
  - `scaled` (`ZeroDivisionError` quando `input_min == input_max`) e `Servo._get_value` (divisão pelo intervalo de duty cycle, zero quando mínimo e máximo são iguais). Ambos são configurações degeneradas, da mesma classe da issue #715 (`CPUTemperature(min_temp=100)`), fechada em 2019. **Não abrir issue nova.**
  - Os `REPRODUCED_CPYTHON` ficaram sem decisão do ESBMC por limitações do frontend (`symbolic_type_excp`, `reduce` não definido, `-> bytes` sem tamanho, `set()` sobre struct). Não são defeitos do projeto.
- **pyvisa** (commit `a5b56ab`): 1 caso `REPRODUCED_CPYTHON` (leitura com decodificação) e 1 candidato real fora do ESBMC: `PrettyTable` do pyvisa, que trata `0` como valor ausente nas opções de padding (`or 1` e `or None`). O mesmo código existe no upstream `jazzband/prettytable`. Não há issue nem PR com esse tema. Rascunho pronto, **ainda não publicado**.

## Já publicado (não repetir)

- DonkeyCar #1256 e #1257, SimGlucose #101, python-can #2140 (melhoria) e #2141, cantools #893 (`expect` com `KeyError` em frame multiplex). Adafruit GPS #132 já tem PR #133 de outra pessoa.

## Melhoria do pipeline desta data

Achados não verificáveis (`LLM_ONLY`) passam por uma segunda pergunta à LLM: existe um valor concreto de argumento que causa o erro? Quando a resposta é não, o item recebe o motivo "revisão: sem entrada concreta". Nada disso vai ao ESBMC. Os testes estão em `tests/test_scan_pipeline.py`.

## Rodadas de tarde (até 15h)

- **paho-mqtt** (20 funções, revisão ativa): 15 hipóteses, 4 `REPRODUCED_CPYTHON` (todos com limitação do frontend no ESBMC), 8 `LLM_ONLY`, dos quais 3 com entrada concreta indicada pela revisão. **Não testados ainda:** `Client._pack_remaining_length` com `remaining_length=-1` e `Properties.unpack` com buffer de propriedade sem valor. Candidatos para testar depois.
- **python-snap7** (20 funções, revisão ativa): 17 hipóteses, 1 `CONFIRMED` (`PPIClient._exchange` levanta `ValueError` ao validar a referência de PDU de uma resposta), 3 `REPRODUCED_CPYTHON` e 13 `LLM_ONLY`, dos quais 1 com entrada concreta (`get_string` com `bytearray([255, 0])`, que levanta `TypeError` de forma deliberada). O `CONFIRMED` precisa checar se a exceção é contrato de protocolo ou defeito. **Não testado ainda.**
- **canopen:** iniciado com Sonnet, parcial (14 verificações). **enviro:** não iniciado.

## Validação e conferência posterior

- **Revisão de não verificáveis:** scan novo do paho-mqtt no commit `e3eab734a576e68c224f71b06e96368b17c205ff`, com limite 5, `claude_cli`, modelo `sonnet` e verificação por agente. Saída em `artifacts/cps/paho-review-validacao-5/`. As cinco funções analisadas tinham zero erros de detecção. Houve 3 hipóteses encaminhadas à verificação e 2 retidas; as 2 receberam o motivo **“sem entrada concreta válida pelo contrato”**. Em `_pack_remaining_length`, a revisão reconheceu `-1` como entrada concreta, mas a classificou fora do contrato (`valid_for_contract=false`); na rodada anterior ela havia aceitado essa entrada como concreta. Em `_buffered_read`, a revisão também rejeitou uma hipótese com comprimento negativo. Não foram executados testes com essas entradas descartadas.
- **Limite da comparação:** a seleção com limite 5 não corresponde às cinco primeiras posições da seleção com limite 20, embora as cinco funções apareçam naquela rodada. Para essas mesmas cinco funções, a rodada anterior tinha uma hipótese retida, de `_pack_remaining_length`, com entrada concreta aceita; a nova teve duas, ambas descartadas. As hipóteses geradas diferem entre rodadas, de modo que as contagens não medem isoladamente o efeito do critério novo. A revisão da validade é julgamento da LLM, não prova do contrato. A primeira tentativa, no ambiente de rede restrita, foi interrompida enquanto aguardava a primeira resposta; a rodada concluída usou acesso de rede.
- **paho-mqtt, `Properties.unpack`:** em CPython, `Properties(PacketTypes.PUBLISH).unpack(bytes([4, 1, 1, 1, 0]))` lança `MQTTException` para a repetição de `Payload Format Indicator`, mas a mensagem apresenta `Property '<class 'property'>'` em vez do nome da propriedade. O código interpola `property`, o tipo embutido, em vez de `propname`. A rejeição da repetição é esperada; o defeito reproduzido é a mensagem, que dificulta identificar a propriedade. É um candidato pequeno para issue, sujeito à decisão da autora e à busca de duplicatas; não se demonstrou outro impacto. O código também aparece na [versão master consultada](https://github.com/eclipse-paho/paho.mqtt.python/blob/master/src/paho/mqtt/properties.py). Não se verificou exaustivamente a existência de issue anterior.
- **python-snap7, `PPIClient._exchange`:** o `CONFIRMED` anterior reproduziu `ValueError` para `int('')`, com `sequence` produzido por um stub como string vazia. Na implementação real, `parse_response` extrai `sequence` com `struct.unpack`, como inteiro, ou rejeita antes uma resposta curta ou inválida; o experimento anterior não demonstra que `int('')` seja alcançável a partir de um pacote real. Em teste com transporte simulado e parser real, uma resposta binária com a sequência esperada foi aceita; com sequência maior, foi lançada `S7PacketLostError`, exceção específica de protocolo prevista por `validate_pdu_reference`. Essa exceção é comportamento de validação documentado, distinto do `ValueError` do harness. Não há evidência suficiente de defeito para issue nesse candidato; o teste não usou dispositivo físico. Commit `d3c10898b751bf72849ce806c2e5ab39438286d3`.
- **canopen e enviro:** não retomados nesta conferência; permanecem, respectivamente, parcial e não iniciado. Nenhuma conclusão nova sobre seus candidatos.
- **Testes do pipeline:** `tests/test_scan_pipeline.py` e `tests/test_verify_agent_arm.py`: 122 passaram. O scan real também exercitou a revisão de contrato, mas apenas em duas hipóteses retidas.
- **Uso de IA:** Codex executou os comandos, examinou código e resultados, interpretou as reproduções e redigiu este registro técnico. A avaliação científica e a decisão sobre issue permanecem com Fernanda; não se registra revisão humana ainda.

## Conferência posterior de canopen e enviro

Ao voltar aos artefatos, os dois scans já tinham relatórios completos, produzidos após a conferência anterior. Não foi necessário retomá-los. O canopen (commit `14b3336bc973023e82325426adf6d71046ebcf55`) analisou 20 funções e enviou 25 hipóteses à verificação; o enviro (commit `2c62557054d14a521b0e85d46e126838d9ea0008`) analisou 20 funções e enviou 26. Os vereditos dos harnesses não demonstram por si só que os estados são alcançáveis nos projetos.

No canopen, `artifacts/cps/canopen/probe_held.py` executa o código do checkout para hipóteses que a revisão anterior considerou ter entrada concreta. Resultados:

- **Exportação EDS:** duas exportações sucessivas com o argumento padrão conservaram na segunda a data de criação `01-01-2001` do primeiro dicionário, embora o segundo tivesse `02-02-2002`. O dicionário padrão mutável é compartilhado entre chamadas. O mesmo experimento usou relógio simulado em 18/11/2026 às 15:45 UTC: `ModificationTime` saiu `03:11PM`, pois o formato usa mês no campo dos minutos. São dois comportamentos distintos, reproduzidos em CPython, com relógio controlado; a relevância dos metadados depende do uso do arquivo.
- **ODRecord:** substituir um membro por outro com mesmo subíndice e nome diferente atualizou a busca pelo número, mas a busca pelo nome antigo continuou retornando o membro anterior. A reprodução mostra inconsistência entre as duas buscas; ainda é preciso avaliar o contrato de substituição e o impacto em uso real.
- **Statusword:** ao solicitar `timeout=0` em um PDO periódico simulado, a função encaminhou `0.2` ao objeto de recepção, em vez de zero. A documentação diz que o timeout é o tempo máximo de espera, mas não explicita a semântica de zero; o impacto real depende dessa semântica e do PDO. O teste não mede tempo de dispositivo real.
- **Importação sem extensão:** `import_od('README')` gerou `ValueError` com formato vazio na mensagem. É um diagnóstico pouco informativo; não foi demonstrado outro impacto.
- **Aviso de configuração:** com uma escrita SDO simulada lançando `SdoAbortedError`, o caminho para uma variável sem subíndice propagou a exceção original, mas o formatador de log recebeu `None` para `%02X` e gerou `TypeError` dentro do logging. O aviso pretendido não foi formatado. O teste simulou a falha do dispositivo e usou o logging do CPython; não foi feito com hardware.

A busca inicial de issues no canopen encontrou a [#605](https://github.com/canopen-python/canopen/issues/605), sobre outro erro em `export_eds` (formatação de baud rate), e a [#302](https://github.com/canopen-python/canopen/issues/302), sobre preservação de `FileInfo`; não foi possível ler os detalhes desta última. É necessário procurar por termos adicionais antes de afirmar que não há duplicatas. Nenhuma issue foi publicada nesta conferência. No enviro, as 11 hipóteses retidas foram descartadas pela revisão de contrato; não foram testadas. A revisão da LLM pode descartar dependências de ambiente ou de dados de rede e não prova que tais casos sejam inválidos; qualquer mudança nesse critério exige avaliação separada.

Uso de IA nesta conferência: Codex examinou relatórios e código, criou e executou as reproduções, interpretou a saída e registrou os resultados. Fernanda deve avaliar os comportamentos e a decisão sobre relatos.

## Issues abertas em 19/11/2026

Após autorização de Fernanda, os exemplos foram repetidos em checkouts novos dos commits atuais e foram abertas: [canopen #691](https://github.com/canopen-python/canopen/issues/691), dados de FileInfo compartilhados entre exportações; [canopen #692](https://github.com/canopen-python/canopen/issues/692), mês no campo de minutos; e [paho-mqtt #979](https://github.com/eclipse-paho/paho.mqtt.python/issues/979), nome incorreto na mensagem de propriedade repetida. Consultas a issues e PRs não localizaram duplicatas desses relatos; a antiga #302 do canopen descreve outra causa. Os outros candidatos seguem sem issue nesta conferência. Codex conferiu os exemplos, pesquisou relatos e redigiu e publicou as issues a pedido de Fernanda.
