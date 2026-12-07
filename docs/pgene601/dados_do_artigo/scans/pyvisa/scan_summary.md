# Varredura de /home/fernanda/cps_scan/pyvisa

- Grafo: 589 funções em 35 módulos, 509 de 2347 chamadas resolvidas no repositório.
- Detecção: 20 funções analisadas (0 com erro), 10 hipóteses enviadas ao ESBMC, 7 seguradas pela LLM.
- Vereditos: {'UNVALIDATED': 1, 'OTHER_FAILURE': 1, 'MISSING_DEPENDENCY': 2, 'UNSUPPORTED': 1, 'AGENT_FAILED': 4, 'REPRODUCED_CPYTHON': 1}.
- Nível que decidiu: só a LLM: 7; ESBMC pelo agente: 2; só o CPython: 1.

## Confirmados isolados: ESBMC e replay (o alcance no projeto ainda não foi verificado)

Nenhum.

## Reproduzidos só no CPython (o ESBMC não decidiu)

- `pyvisa/resources/messagebased.py` `MessageBasedResource.read`: `message = self._read_raw().decode(enco)`; UnicodeDecodeError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'termination': None, 'encoding': None}`; escolhas nondet do replay: `[]`; teste: `artifacts/cps/pyvisa/agent_cases/39f6ac35fcdd/retry/pytest/test_replay.py`; estado do harness não registrado
