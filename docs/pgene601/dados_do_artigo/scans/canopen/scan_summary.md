# Varredura de /home/fernanda/cps_scan/canopen

- Grafo: 357 funções em 31 módulos, 270 de 1341 chamadas resolvidas no repositório.
- Detecção: 20 funções analisadas (0 com erro), 25 hipóteses enviadas ao ESBMC, 9 seguradas pela LLM.
- Vereditos: {'CONFIRMED': 2, 'UNVALIDATED': 4, 'NOT_CONFIRMED': 1, 'UNSUPPORTED': 5, 'STUB_INDUCED': 8, 'AGENT_FAILED': 3, 'REPRODUCED_CPYTHON': 2}.
- Nível que decidiu: só a LLM: 17; ESBMC pelo agente: 6; só o CPython: 2.

## Confirmados isolados: ESBMC e replay (o alcance no projeto ainda não foi verificado)

confirmado no harness; a entrada usada pode não ser alcançável pelo código real; leia o código e reproduza fora do harness antes de reportar.
O replay executa o programa gerado. Ele não demonstra, sozinho, que o estado usado seja um estado alcançável no projeto.

- `canopen/sdo/client.py` `BlockDownloadStream.write`: `data = b[0:7]`; TypeError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'b': None}`; escolhas nondet do replay: `[0, False, False]`; teste: `artifacts/cps/canopen/agent_cases/a030d99f5c90/pytest/test_replay.py`; estado do harness não registrado
- `canopen/nmt.py` `NmtBase.send_command`: `NMT_STATES[self._state]`; KeyError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'code': 1}`; escolhas nondet do replay: `[0, 0, 1, 1]`; teste: `artifacts/cps/canopen/agent_cases/cffacdcf6a1b/pytest/test_replay.py`; estado do harness não registrado

## Reproduzidos só no CPython (o ESBMC não decidiu)

- `canopen/lss.py` `LssMaster.__send_configure`: `message[1] = value1`; ValueError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'req_cs': 17, 'value1': -1, 'value2': 0}`; escolhas nondet do replay: `[0, -1]`; teste: `artifacts/cps/canopen/agent_cases/9624652d7934/pytest/test_replay.py`; estado do harness não registrado
- `canopen/sdo/client.py` `BlockUploadStream._ack_block`: `request[2] = self.blksize`; ValueError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>'}`; escolhas nondet do replay: `[0, 0, -1]`; teste: `artifacts/cps/canopen/agent_cases/1be41f179bc7/pytest/test_replay.py`; estado do harness não registrado
