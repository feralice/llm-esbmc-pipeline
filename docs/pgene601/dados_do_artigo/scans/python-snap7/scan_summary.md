# Varredura de /home/fernanda/cps_scan/python-snap7

- Grafo: 741 funções em 38 módulos, 1307 de 4501 chamadas resolvidas no repositório.
- Detecção: 20 funções analisadas (0 com erro), 17 hipóteses enviadas ao ESBMC, 13 seguradas pela LLM.
- Vereditos: {'CONFIRMED': 1, 'OTHER_FAILURE': 1, 'MISSING_DEPENDENCY': 1, 'UNSUPPORTED': 9, 'AGENT_FAILED': 2, 'REPRODUCED_CPYTHON': 3}.
- Nível que decidiu: só a LLM: 12; ESBMC pelo agente: 2; só o CPython: 3.

## Confirmados isolados: ESBMC e replay (o alcance no projeto ainda não foi verificado)

confirmado no harness; a entrada usada pode não ser alcançável pelo código real; leia o código e reproduza fora do harness antes de reportar.
O replay executa o programa gerado. Ele não demonstra, sozinho, que o estado usado seja um estado alcançável no projeto.

- `snap7/ppi.py` `PPIClient._exchange`: `self.protocol.validate_pdu_reference(int(response['sequence']))`; ValueError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'request_builder': '<non-scalar; not captured>'}`; escolhas nondet do replay: `[0, 0, 0, '', '', 0, '']`; teste: `artifacts/cps/python-snap7/agent_cases/ddcabe6303b4/pytest/test_replay.py`; estado do harness não registrado

## Reproduzidos só no CPython (o ESBMC não decidiu)

- `snap7/client.py` `Client.read_szl`: `raise RuntimeError(f'Read SZL failed: {desc} (0x{return_code:02x})')`; RuntimeError; argumentos observados no início da função: `{'self': '<non-scalar; not captured>', 'ssl_id': 0, 'index': 0}`; escolhas nondet do replay: `[0, 0, 0, '', False, 0, '']`; teste: `artifacts/cps/python-snap7/agent_cases/f8f9e2abc2f6/pytest/test_replay.py`; estado do harness não registrado
- `snap7/util/getters.py` `get_bool`: `index_value = 1 << bool_index`; ValueError; argumentos observados no início da função: `{'bytearray_': '<non-scalar; not captured>', 'byte_index': 0, 'bool_index': -1}`; escolhas nondet do replay: `[-1]`; teste: `artifacts/cps/python-snap7/agent_cases/c63dfffabe51/pytest/test_replay.py`; estado do harness não registrado
- `snap7/util/getters.py` `get_string`: `str_length = int(bytearray_[byte_index + 1])`; IndexError; argumentos observados no início da função: `{'bytearray_': '<non-scalar; not captured>', 'byte_index': 0, 'encoding': 'latin-1'}`; escolhas nondet do replay: `[0, 0, 0]`; teste: `artifacts/cps/python-snap7/agent_cases/83806a1ec64a/pytest/test_replay.py`; estado do harness não registrado
