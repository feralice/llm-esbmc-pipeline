# Varredura de /home/fernanda/cps_scan/enviro

- Grafo: 90 funções em 16 módulos, 129 de 685 chamadas resolvidas no repositório.
- Detecção: 20 funções analisadas (0 com erro), 26 hipóteses enviadas ao ESBMC, 11 seguradas pela LLM.
- Vereditos: {'CONFIRMED': 3, 'UNVALIDATED': 3, 'MISSING_DEPENDENCY': 3, 'UNSUPPORTED': 6, 'ESBMC_TIMEOUT': 2, 'ESBMC_ERROR': 1, 'AGENT_FAILED': 3, 'REPRODUCED_CPYTHON': 3, 'BEHAVIOUR_CHANGED': 2}.
- Nível que decidiu: ESBMC pelo agente: 6; só a LLM: 17; só o CPython: 3.

## Confirmados isolados: ESBMC e replay (o alcance no projeto ainda não foi verificado)

confirmado no harness; a entrada usada pode não ser alcançável pelo código real; leia o código e reproduza fora do harness antes de reportar.
O replay executa o programa gerado. Ele não demonstra, sozinho, que o estado usado seja um estado alcançável no projeto.

- `enviro/mqttsimple.py` `MQTTClient._recv_len`: `b = self.sock.read(1)[0]`; IndexError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>'}`; escolhas nondet do replay: `['', '', False]`; teste: `artifacts/cps/enviro/agent_cases/88a128a96180/pytest/test_replay.py`; estado do harness não registrado
- `enviro/boards/urban.py` `particulates`: `(particulate_data[measure * 2] << 8 | particulate_data[measure * 2 + 1]) * multiplier`; IndexError; argumentos observados no início da função: `{'particulate_data': '<non-scalar; not captured>', 'measure': 0}`; escolhas nondet do replay: `[0, 0]`; teste: `artifacts/cps/enviro/agent_cases/81b0a64058a0/pytest/test_replay.py`; estado do harness não registrado
- `enviro/boards/grow.py` `moisture_readings`: `sensor = moisture_sensor_pins[i]`; IndexError; argumentos observados no início da função: `{}`; escolhas nondet do replay: `[0]`; teste: `artifacts/cps/enviro/agent_cases/272cde88a3b2/pytest/test_replay.py`; estado do harness não registrado

## Reproduzidos só no CPython (o ESBMC não decidiu)

- `enviro/mqttsimple.py` `MQTTClient.wait_msg`: `sz = self.sock.read(1)[0]`; IndexError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>'}`; escolhas nondet do replay: `[0, '', '', 0, 1, 0]`; teste: `artifacts/cps/enviro/agent_cases/9db0b8a44930/pytest/test_replay.py`; estado do harness não registrado
- `enviro/helpers.py` `timestamp`: `year = int(dt[0:4])`; ValueError; argumentos observados no início da função: `{'dt': ''}`; escolhas nondet do replay: `[0, '']`; teste: `artifacts/cps/enviro/agent_cases/487c8a4f4530/pytest/test_replay.py`; estado do harness não registrado
- `enviro/mqttsimple.py` `MQTTClient.connect`: `msg[7] |= self.keepalive >> 8`; ValueError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'clean_session': False}`; escolhas nondet do replay: `[0, 0, 0, '', '', 0, -1, False, False, 0]`; teste: `artifacts/cps/enviro/agent_cases/750ad2b4690c/pytest/test_replay.py`; estado do harness não registrado
