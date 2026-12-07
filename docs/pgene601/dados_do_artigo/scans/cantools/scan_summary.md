# Varredura de /home/fernanda/cps_scan/cantools

- Grafo: 775 funções em 69 módulos, 1178 de 3933 chamadas resolvidas no repositório.
- Detecção: 20 funções analisadas (0 com erro), 13 hipóteses enviadas ao ESBMC, 7 seguradas pela LLM.
- Vereditos: {'CONFIRMED': 2, 'UNSUPPORTED': 3, 'ESBMC_TIMEOUT': 2, 'AGENT_FAILED': 4, 'REPRODUCED_CPYTHON': 2}.
- Nível que decidiu: só a LLM: 9; só o CPython: 2; ESBMC pelo agente: 2.

## Confirmados isolados: ESBMC e replay (o alcance no projeto ainda não foi verificado)

confirmado no harness; a entrada usada pode não ser alcançável pelo código real; leia o código e reproduza fora do harness antes de reportar.
O replay executa o programa gerado. Ele não demonstra, sozinho, que o estado usado seja um estado alcançável no projeto.

- `src/cantools/database/can/message.py` `Message.get_signal_by_name`: `self._signal_dict[name]`; KeyError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'name': 'a'}`; escolhas nondet do replay: `['', 'a']`; teste: `artifacts/cps/cantools/agent_cases/26ef91734728/pytest/test_replay.py`; estado do harness não registrado
- `src/cantools/tester.py` `Message._filter_expected_message`: `message.signals[name]`; KeyError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'message': '<non-scalar; not captured>', 'signals': '<non-scalar; not captured>'}`; escolhas nondet do replay: `['', '', '', 'a', 0, 0]`; teste: `artifacts/cps/cantools/agent_cases/b13d5a0653a2/pytest/test_replay.py`; estado do harness não registrado

## Reproduzidos só no CPython (o ESBMC não decidiu)

- `src/cantools/database/can/formats/arxml/utils.py` `parse_number_string`: `in_string = in_string.strip().lower()`; AttributeError; argumentos observados no início da função: `{'in_string': None, 'allow_float': False}`; escolhas nondet do replay: `[False, '', True]`; teste: `artifacts/cps/cantools/agent_cases/dae826d463b4/pytest/test_replay.py`; estado do harness não registrado
- `src/cantools/database/can/formats/sym.py` `_get_signal_name`: `signal.name[:MAX_SIGNAL_NAME_LENGTH]`; TypeError; argumentos observados no início da função: `{'signal': '<non-scalar; not captured>'}`; escolhas nondet do replay: `[0]`; teste: `artifacts/cps/cantools/agent_cases/2035f0b87f94/pytest/test_replay.py`; estado do harness não registrado
