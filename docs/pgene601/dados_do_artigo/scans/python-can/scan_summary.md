# Varredura de /home/fernanda/cps_scan/python-can

- Grafo: 860 funções em 104 módulos, 865 de 4774 chamadas resolvidas no repositório.
- Detecção: 20 funções analisadas (0 com erro), 13 hipóteses enviadas ao ESBMC, 9 seguradas pela LLM.
- Vereditos: {'UNSUPPORTED': 3, 'PIPELINE_ERROR': 3, 'BEHAVIOUR_CHANGED': 1, 'REPRODUCED_CPYTHON': 2, 'AGENT_FAILED': 4}.
- Nível que decidiu: só a LLM: 11; só o CPython: 2.

## Confirmados isolados: ESBMC e replay (o alcance no projeto ainda não foi verificado)

Nenhum.

## Reproduzidos só no CPython (o ESBMC não decidiu)

- `can/interfaces/robotell.py` `robotellBus._writemessage`: `msgbuf[idx + 4] = msgdata[idx]`; IndexError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'msgid': 0, 'msgdata': '<non-scalar; not captured>', 'datalen': 1, 'msgchan': 0, 'msgformat': 0, 'msgtype': 0}`; escolhas nondet do replay: `[0, 1, 0, 0, 0, 0]`; teste: `artifacts/cps/python-can/agent_cases/976a7f8867c5/pytest/test_replay.py`; estado do harness não registrado
- `can/interfaces/robotell.py` `robotellBus._writemessage`: `msgbuf[12] = datalen`; ValueError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'msgid': 0, 'msgdata': '<non-scalar; not captured>', 'datalen': -1, 'msgchan': 0, 'msgformat': 0, 'msgtype': 0}`; escolhas nondet do replay: `[0, -1, 0, 0, 0]`; teste: `artifacts/cps/python-can/agent_cases/c57880bfd5a7/pytest/test_replay.py`; estado do harness não registrado
