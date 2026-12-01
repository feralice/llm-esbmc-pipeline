# Varredura de /home/fernanda/cps_scan/gpiozero

- Grafo: 843 funções em 130 módulos, 883 de 2902 chamadas resolvidas no repositório.
- Detecção: 20 funções analisadas (0 com erro), 15 hipóteses enviadas ao ESBMC, 15 seguradas pela LLM.
- Vereditos: {'CONFIRMED': 2, 'UNVALIDATED': 1, 'OTHER_FAILURE': 1, 'UNSUPPORTED': 3, 'REPRODUCED_CPYTHON': 5, 'AGENT_FAILED': 3}.
- Nível que decidiu: só o CPython: 5; ESBMC pelo agente: 4; só a LLM: 6.

## Confirmados isolados: ESBMC e replay (o alcance no projeto ainda não foi verificado)

confirmado no harness; a entrada usada pode não ser alcançável pelo código real; leia o código e reproduza fora do harness antes de reportar.
O replay executa o programa gerado. Ele não demonstra, sozinho, que o estado usado seja um estado alcançável no projeto.

- `gpiozero/tools.py` `scaled`: `yield ((v - input_min) / input_size * output_size + output_min)`; ZeroDivisionError; argumentos observados no início da função: `{'values': '<non-scalar; not captured>', 'output_min': -1, 'output_max': 1, 'input_min': 9007199254740995, 'input_max': 9007199254740996.0}`; escolhas nondet do replay: `[0.0]`; teste: `artifacts/cps/gpiozero/agent_cases/59553d6a1350/pytest/test_replay.py`; estado do harness não registrado
- `gpiozero/output_devices.py` `Servo._get_value`: `(self.pwm_device.pin.state - self._min_dc) / self._dc_range * self._value_range + self._min_value`; ZeroDivisionError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>'}`; escolhas nondet do replay: `[0.0, 1.6578092e-316, 67108864.0, 0.0, False, 0.0]`; teste: `artifacts/cps/gpiozero/agent_cases/e72a7b3ab7e5/pytest/test_replay.py`; estado do harness não registrado

## Reproduzidos só no CPython (o ESBMC não decidiu)

- `gpiozero/pins/pi.py` `PiPin.__init__`: `int(info.name[4:])`; ValueError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'factory': '<non-scalar; not captured>', 'info': '<non-scalar; not captured>'}`; escolhas nondet do replay: `['']`; teste: `artifacts/cps/gpiozero/agent_cases/74125c1d83a8/pytest/test_replay.py`; estado do harness não registrado
- `gpiozero/spi_devices.py` `SPIDevice._words_to_int`: `reduce(or_, (word << shift for word, shift in zip(words, shifts))) & mask`; TypeError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'words': '<non-scalar; not captured>', 'expected_bits': 0}`; escolhas nondet do replay: `[1, 0, 0]`; teste: `artifacts/cps/gpiozero/agent_cases/3871818eb8f0/pytest/test_replay.py`; estado do harness não registrado
- `gpiozero/pins/native.py` `dt_resolve_alias`: `node, tail = f.read().split(b'\x00', 1)`; ValueError; argumentos observados no início da função: `{'alias': 'gpio', 'root': '<non-scalar; not captured>'}`; escolhas nondet do replay: `[0, '', 0, '', 0, '']`; teste: `artifacts/cps/gpiozero/agent_cases/76f4d9e0f330/pytest/test_replay.py`; estado do harness não registrado
- `gpiozero/pins/pi.py` `PiBoardInfo._make_pin`: `name = interfaces['']`; KeyError; argumentos observados no início da função: `{'header': '', 'number': 0, 'row': 0, 'col': 0, 'interfaces': '<non-scalar; not captured>'}`; escolhas nondet do replay: `['', 0, 0, 0, 0]`; teste: `artifacts/cps/gpiozero/agent_cases/f9a30721b107/pytest/test_replay.py`; estado do harness não registrado
- `gpiozero/pins/pi.py` `PiBoardInfo._make_pin`: `gpio = int(name[4:])`; ValueError; argumentos da função não registrados; escolhas nondet do replay: `['', 0, 0, 0, '']`; teste: `artifacts/cps/gpiozero/agent_cases/ec5c4e6527e1/pytest/test_replay.py`; estado do harness não registrado
