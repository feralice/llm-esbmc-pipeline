# Varredura de /home/fernanda/cps_scan/paho.mqtt.python

- Grafo: 365 funções em 38 módulos, 412 de 1564 chamadas resolvidas no repositório.
- Detecção: 20 funções analisadas (0 com erro), 15 hipóteses enviadas ao ESBMC, 8 seguradas pela LLM.
- Vereditos: {'UNVALIDATED': 1, 'NOT_CONFIRMED': 1, 'UNSUPPORTED': 4, 'REPRODUCED_CPYTHON': 4, 'AGENT_FAILED': 4, 'STUB_INDUCED': 1}.
- Nível que decidiu: só o CPython: 4; só a LLM: 9; ESBMC pelo agente: 2.

## Confirmados isolados: ESBMC e replay (o alcance no projeto ainda não foi verificado)

Nenhum.

## Reproduzidos só no CPython (o ESBMC não decidiu)

- `src/paho/mqtt/client.py` `Client._easy_log`: `buf = fmt % args`; TypeError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'level': 16, 'fmt': ''}`; escolhas nondet do replay: `[True, False, '', '', '']`; teste: `artifacts/cps/paho.mqtt.python/agent_cases/e3e4105847a5/pytest/test_replay.py`; estado do harness não registrado
- `src/paho/mqtt/reasoncodes.py` `ReasonCode.getId`: `raise KeyError(f'Reason code name not found: {name}')`; KeyError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'name': ''}`; escolhas nondet do replay: `['']`; teste: `artifacts/cps/paho.mqtt.python/agent_cases/cc9c0e5da650/retry/pytest/test_replay.py`; estado do harness não registrado
- `src/paho/mqtt/client.py` `_WebsocketWrapper._buffered_read`: `if len(data) < wanted_bytes:
    raise BlockingIOError`; BlockingIOError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'length': 2}`; escolhas nondet do replay: `[2, 1]`; teste: `artifacts/cps/paho.mqtt.python/agent_cases/22119d5c30b1/pytest/test_replay.py`; estado do harness não registrado
- `src/paho/mqtt/reasoncodes.py` `ReasonCode.unpack`: `name = self.__getName__(self.packetType, c)`; ValueError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'buffer': '<non-scalar; not captured>'}`; escolhas nondet do replay: `[0, 0]`; teste: `artifacts/cps/paho.mqtt.python/agent_cases/91193a5c3918/pytest/test_replay.py`; estado do harness não registrado
