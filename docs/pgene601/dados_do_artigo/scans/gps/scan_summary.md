# Varredura de /home/fernanda/cps_scan/Adafruit_CircuitPython_GPS

- Grafo: 41 funções em 8 módulos, 71 de 276 chamadas resolvidas no repositório.
- Detecção: 39 funções analisadas (0 com erro), 35 hipóteses enviadas ao ESBMC, 21 seguradas pela LLM.
- Vereditos: {'CONFIRMED': 2, 'ESBMC_MISSED': 3, 'UNVALIDATED': 1, 'NOT_CONFIRMED': 7, 'UNSUPPORTED': 10, 'ESBMC_ERROR': 2, 'BOUND_INCONCLUSIVE': 1, 'REPRODUCED_CPYTHON': 4, 'AGENT_FAILED': 4, 'NOT_CONFIRMED_VACUOUS': 1}.
- Nível que decidiu: ESBMC pelo agente: 12; só a LLM: 19; só o CPython: 4.

## Reproduzidos no programa gerado (ESBMC e CPython; falta conferir no projeto)

O replay executa o programa gerado. Ele não demonstra, sozinho, que o estado usado seja um estado alcançável no projeto.

- `adafruit_gps.py` `_parse_float`: `float(nmea_data)`; ValueError; entrada: `['a']`; teste: `artifacts/cps/gps/agent_cases/d0a5174fe86f/pytest/test_replay.py`; estado do harness não registrado
- `adafruit_gps.py` `_parse_int`: `return int(nmea_data)`; ValueError; entrada: `['a']`; teste: `artifacts/cps/gps/agent_cases/e9abcd50cf34/pytest/test_replay.py`; estado do harness não registrado

## Reproduzidos só no CPython (o ESBMC não decidiu)

- `adafruit_gps.py` `_read_deg_mins`: `data[index + 1]`; IndexError; entrada: `[0, 1, '']`; teste: `artifacts/cps/gps/agent_cases/960438fcf934/pytest/test_replay.py`; estado do harness não registrado
- `adafruit_gps.py` `_read_degrees`: `data[index + 1] is None`; IndexError; entrada: `[0, 0]`; teste: `artifacts/cps/gps/agent_cases/24438159086e/pytest/test_replay.py`; estado do harness não registrado
- `adafruit_gps.py` `_read_degrees`: `data[index + 1].lower() == neg`; AttributeError; entrada: `[0.0, 0.0, '']`; teste: `artifacts/cps/gps/agent_cases/8423846cfe51/pytest/test_replay.py`; estado do harness não registrado
- `adafruit_gps.py` `GPS_GtopI2C.readline`: `deadline = time.monotonic() + self._timeout`; TypeError; entrada: `[0, 0.0]`; teste: `artifacts/cps/gps/agent_cases/1a016f9bca2e/pytest/test_replay.py`; estado do harness não registrado
