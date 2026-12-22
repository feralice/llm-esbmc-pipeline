# Bugs novos: registro verificado (17/11/2026)

Cada linha foi extraída do PR (diff e testes), sem rotulagem manual. É o mesmo método que os 47 usaram: `review: patch_lido` no manifesto. O tipo de exceção vem do que o diff ou o teste mostra, com a fonte indicada.

| # | PR | Data | Arquivo | Função (cabeçalho do diff) | Linha antiga | Linha nova | Teste no PR | Exceção indicada |
|---|---|---|---|---|---|---|---|---|
| 1 | cedricp/ddt4all #1722 | 10/04/2026 | src/ddt4all/core/elm/elm.py | `request` | `errorval(negrsp, rsp[6:8])` | `errorval(rsp[6:8])` | não | TypeError (título do PR) |
| 2 | cedricp/ddt4all #1389 | 13/03/2025 | ecu.py | `setValue` | `int("0b" + requestasbin, 2)` | `requestasbin.lstrip("b")` antes do `int` | não | ValueError (título do PR) |
| 3 | rytilahti/python-miio #1138 | 16/09/2021 | miio/gateway/devices/subdevice.py | `get_property_exp` | `"... %s: %s" % (properties)` | `"... %s" % (properties)` | não | TypeError (título do PR) |
| 4 | OpenCyphal/pycyphal #390 | 27/06/2026 | pycyphal/transport/serial/_serial.py | callback do transporte | `self._serial_port.close()` | `close()` dentro de `try` | não | OSError (título: "Bad file descriptor") |
| 5 | christoph2/pyxcp #288 | 12/05/2026 | pyxcp/master/master.py | `flash_program` (chama `_generalized_downloader`) | chamada sem `address_ext` | com `address_ext=0x00` | não | TypeError (verificado: `address_ext` é obrigatório em `_generalized_downloader`, sem valor padrão) |
| 6 | Pho3niX90/solis_modbus #448 | 02/08/2026 | custom_components/solis_modbus/sensors/solis_base_sensor.py | `get_step` e ajuste HV-battery | `min(self.step, 0.1)` com `step = None` | `get_step` retorna `None` para sensores em ampères | sim (113 linhas) | TypeError (texto do teste: "resulted in a TypeError during setup") |
| 7 | kbialek/deye-inverter-mqtt #283 | 13/04/2026 | src/deye_active_power_regulation.py | `get_description` | atributo usado sem inicialização | inicializado em `None` e verificado | não | AttributeError (título) |
| 8 | kbialek/deye-inverter-mqtt #272 | 03/02/2026 | src/deye_mqtt.py | `__on_connect` | iteração direta sobre o dicionário | iteração sobre `list(...items())` | não | RuntimeError (título: "dictionary changed size during iteration") |
| 9 | davidrapan/ha-solarman #929 | 15/01/2026 | custom_components/solarman/select.py | `current_option` | `["endpoints"]` | `.get("endpoints")` | não | KeyError (texto do título: atributo ausente) |
| 10 | mr-manuel/venus-os_dbus-serialbattery #434 | 27/04/2026 | dbus-serialbattery/dbushelper.py | `publish_dbus` | subtração de células sem checar `None` | checa `None` antes | não | TypeError (título: "against None") |
| 11 | mr-manuel/venus-os_dbus-serialbattery #458 | 17/05/2026 | dbus-serialbattery/dbushelper.py | `_adjust_temperature` (nova) | multiplicação sem checar `None` | retorna `None` se `value is None` | sim (`test_dbushelper_temperature.py`) | TypeError (CHANGELOG: "instead of crashing") |
| 12 | Python-roborock/local_roborock_server #125 | 02/10/2026 | src/roborock_local_server/configure.py | `_prompt_non_empty` | `getpass(prompt)` sem tratar bytes inválidos | mensagem de erro para entrada não-UTF-8 | sim (`test_configure.py`) | UnicodeDecodeError (título: "non UTF-8 crash") |
| 13 | ParadoxAlarmInterface/pai #651 | 07/11/2026 | paradox/paradox.py | `handle_event_message` | evento aceito sem checar `"key"` | checa `"key" in element` | sim (`test_handle_event_message.py`) | KeyError (título) |
| 14 | greghesp/ha-bambulab #2066 | 26/08/2026 | custom_components/bambu_lab/pybambu/models.py | `print_update` | `data.get("ipcam", {})` com valor `None` | `(data.get("ipcam") or {})` | sim (`test_models.py`) | AttributeError (título: "explicit null values") |
| 15 | greghesp/ha-bambulab #2019 | 27/05/2026 | custom_components/bambu_lab/coordinator.py | `_update_printer_error` | `hadevice.id` com `hadevice = None` | retorna cedo se `hadevice is None` | não | AttributeError (texto do código novo) |
| 16 | ArduPilot/pymavlink #1245 | 06/08/2026 | mavutil.py | `mavchildexec.close` | `self.child.close()`, `child` é `Popen` (l. 1728) | `stdin.close()`, `stdout.close()`, `terminate()` | não | AttributeError (verificado: `Popen` não tem `close`) |
| 17 | hbldh/bleak #1809 | 13/08/2025 | bleak/backends/p4android/client.py | `__init__` (e métodos que leem o atributo) | `__callbacks` não inicializado | `self.__callbacks = None` no `__init__` | não | AttributeError (leitura do código) |
| 18 | thingsboard/thingsboard-gateway #2221 | 27/10/2026 | thingsboard_gateway/gateway/tb_gateway_service.py | `_load_connectors` (chama `TBModuleLoader.import_module`) | `import_module(connector_type, None)` | só chama `import_module` se `module_name` não for `None` | não | TypeError (verificado em `tb_loader.py` l. 53: `extension_type + module_name`) |

## Como isso entra no protocolo

- A lista acima é o conjunto candidato. O critério é o que o PR mostra, não o que o pipeline consegue confirmar.
- O pipeline roda só depois que a lista for congelada (commit com data).
- A comparação com o gabarito usa essa mesma tabela, gerada por script a partir dos PRs. Não é preenchida à mão.

## Resolvido em 17/11 (leitura dos arquivos)

- **#5:** a função rotulada é `flash_program`, que faz a chamada. O erro vem da falta de `address_ext`, parâmetro obrigatório em `_generalized_downloader`.
- **#18:** a função rotulada é `_load_connectors`, que faz a chamada. A exceção ocorre dentro de `tb_loader.py`, na chamada feita por `_load_connectors`.

## Decisão: lista congelada em 17/11 com 17 casos

- **Saiu: #12 (roborock).** O erro vem de entrada digitada no terminal, não de execução de código. Sair evita discutir se conta.
- **Ficam 17 casos.** Sem teste em 13 deles (1, 2, 3, 4, 5, 7, 8, 9, 10, 15, 16, 17, 18). Essa evidência é só a leitura do patch, e o texto precisa dizer isso.
- **Sem commit ainda.** O commit com a data é o registro do congelamento. Só faço quando você pedir.

## Próximo passo (precisa de você)

1. Autorizar o teste de 1 caso pela API, para confirmar que o pipeline aceita o formato. Custo estimado: centavos a poucos dólares.
2. Depois, autorizar a rodada dos 17. Custo estimado: uns US$ 15 do crédito de US$ 100.
3. Commit do congelamento, se você pedir.
