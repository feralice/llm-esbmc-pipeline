# Relatório dos bugs da rodada

47 bugs, 106 hipóteses do modelo.

## Como a rodada foi feita

| Item | Valor |
|---|---|
| Código do pipeline (commit) | f086e22 |
| Perfil | congelado |
| ESBMC | ESBMC version 8.6.0 64-bit x86_64 linux, commit `de72a905e0` |
| Modelo da detecção | claude-sonnet-5-5 (claude_cli) |
| Modelo do programa de teste | claude-sonnet-5-5 (claude_cli) |
| Limite de voltas e de tempo | 5 voltas, 180 s por verificação |
| Detecção | 53 chamadas, 2,0 milhões de tokens |
| Programa de teste e reparo | 507 chamadas, 9,4 milhões de tokens |
| Total | 560 chamadas, 11,4 milhões de tokens, equivalente a US$ 42 de API, 1,5 h de modelo |

## Onde cada bug parou

Cada bug aparece uma vez, no estágio mais avançado que alcançou. A descrição de cada hipótese é o texto do modelo, sem revisão manual.

| Estágio | Bugs |
|---|---|
| Confirmado: o ESBMC provou e o CPython reproduziu a exceção esperada | 8 |
| Reproduzido no CPython com a exceção esperada, sem prova do ESBMC | 5 |
| O ESBMC confirmou um erro, mas não a exceção esperada | 5 |
| O ESBMC apontou um erro que o CPython não validou | 5 |
| O ESBMC não aceitou o programa de teste | 20 |
| Sem decisão: limite de voltas ou de tempo | 3 |
| O ESBMC não encontrou violação | 1 |

## Confirmado: o ESBMC provou e o CPython reproduziu a exceção esperada (8)

### cps_dronekit_890

Exceção esperada pelo gabarito: `TypeError`, em `Vehicle.is_armable`.

- **Função:** `Vehicle.is_armable`
  - Expressão suspeita: `self.gps_0.fix_type > 1`
  - O que o modelo descreveu: When mode is anything other than 'INITIALISING', the code reads self.gps_0.fix_type. The only guard is the mode check. It does not ensure gps_0 has been set. If gps_0 is None (for example a default before the first GPS message), the attribute access raises AttributeError. If fix_type is None, the comparison `None > 1` raises TypeError. Neither exception is caught.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: TypeError; unwinding assertion loop 6; unwinding assertion loop 5; unwinding assertion loop 4`
  - CPython: levantou `TypeError` com as entradas `[0, False, False, False, False, False, False]`

### cps_blinka_434

Exceção esperada pelo gabarito: `AttributeError`, em `PWMOut.deinit`.

- **Função:** `PWMOut.deinit`
  - Expressão suspeita: `self._pwmpin.stop()`
  - O que o modelo descreveu: The last line of the function sets self._pwmpin = None. A second call, such as a double deinit or a deinit on an object whose _pwmpin was never created, reaches self._pwmpin.stop() with None. That raises AttributeError. Nothing guards this, so the first call itself makes the second call fail.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: AttributeError`
  - CPython: levantou `AttributeError` com as entradas `[0, False]`

### cps_pymodbus_2921

Exceção esperada pelo gabarito: `IndexError`, em `FramerTLS.decode`.

- **Função:** `FramerTLS.decode`
  - Expressão suspeita: `dev_id = int(data[6])`
  - O que o modelo descreveu: `data` is a free bytes parameter and nothing checks its length. Indexing `data[6]` is not a slice, so it raises when len(data) <= 6. For example, `b''` or `b'\x00\x01'` passes with no guard and fails. The slices `data[0:2]` and `data[7:]` are safe on short input.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `dereference failure: array bounds violated; dereference failure: Access to object out of bounds; unwinding assertion loop 6; uncaught exception: IndexError; unwinding assertion loop 2; unwinding assertion loop 3`
  - CPython: levantou `IndexError` com as entradas `[False]`

### cps_gps_126

Exceção esperada pelo gabarito: `ValueError`, em `GPS._update_timestamp_utc`.

- **Função:** `GPS._update_timestamp_utc`
  - Expressão suspeita: `hours = int(time_utc[0:2]); mins = int(time_utc[2:4]); secs = int(time_utc[4:6])`
  - O que o modelo descreveu: time_utc is a free string and nothing validates it. An empty or short string such as '' or '12' gives an empty slice, and a non-numeric field such as 'ab3045' also fails to parse. int('') or int('ab') then raises ValueError. No try/except wraps the calls.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: ValueError; unwinding assertion loop 2`
  - CPython: levantou `ValueError` com as entradas `['', False, False]`

- **Função:** `GPS._update_timestamp_utc`
  - Expressão suspeita: `day = int(date[0:2]); month = int(date[2:4]); year = 2000 + int(date[4:6])`
  - O que o modelo descreveu: When date is not None, the else branch slices it without validating it. An empty or short date such as '' or '1201', or a non-digit date, makes int() receive an empty or non-numeric slice. That raises ValueError. The None guard does not cover this.
  - Veredito: OTHER_FAILURE
  - Resposta do ESBMC: `uncaught exception: ValueError; unwinding assertion loop 2`
  - CPython: other_failure: sem motivo registrado

### cps_gps_60

Exceção esperada pelo gabarito: `IndexError`, em `GPS.update`, `_parse_talker`.

- **Função:** `GPS.update`
  - Expressão suspeita: `data_type = bytes(data_type.upper(), 'ascii')`
  - O que o modelo descreveu: data_type comes from the _parse_sentence result, which can contain non-ASCII text. The ascii encoding of data_type.upper() sits outside the try block, so a non-ASCII character such as 'é' raises UnicodeEncodeError. That error is a UnicodeError, but it is not caught here, so it escapes. The function already returns None for UnicodeError from _parse_sentence, which suggests it meant to handle this case too.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Cannot unpack empty - only tuples and arrays can be unpacked`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `GPS.update`
  - Expressão suspeita: `data_type, args = sentence`
  - O que o modelo descreveu: The guard only excludes None. If _parse_sentence returns a tuple of another length, the unpack raises ValueError. If args is None or bytes, the later args.split(',') raises AttributeError or TypeError. The contract of _parse_sentence is not shown, so this is conditional on what it can return.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Cannot unpack unsignedbv - only tuples and arrays can be unpacked`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `_parse_talker`
  - Expressão suspeita: `data_type[0] == b'P'`
  - O que o modelo descreveu: data_type is a free parameter and nothing guards its length. An empty bytes, str or list makes data_type[0] raise IndexError. None raises TypeError because it is not subscriptable.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: IndexError`
  - CPython: levantou `IndexError` com as entradas `[True]`

### cps_gpiozero_716

Exceção esperada pelo gabarito: `ZeroDivisionError`, em `CPUTemperature.__init__`, `CPUTemperature.value`.

- **Função:** `CPUTemperature.__init__`
  - Expressão suspeita: `self._fire_events()`
  - O que o modelo descreveu: min_temp and max_temp are free parameters and are stored without validation. _fire_events() reads the device value. In gpiozero, CPUTemperature.value is (temperature - min_temp) / (max_temp - min_temp). With min_temp == max_temp (for example both 0.0), the denominator is 0, so construction raises ZeroDivisionError. I did not see the class code, so this relies on that recalled formula.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Function 7a2ed1ca3da2_a2.py@C@CPUTemperature@F@_fire_events' not found`
  - CPython: unavailable: original body cannot be rendered for the replay: parameter 'min_temp': missing type; parameter 'max_temp': missing type; parameter 'threshold': missing type

- **Função:** `CPUTemperature.__init__`
  - Expressão suspeita: `super(CPUTemperature, self).__init__()`
  - O que o modelo descreveu: self.min_temp, self.max_temp and self.threshold are assigned after super().__init__(). If the base init reads the device value or starts a polling thread that calls value or _fire_events, it would read these attributes before they exist. That would raise AttributeError. This depends on base-class behaviour I could not see.
  - Veredito: NOT_CONFIRMED
  - Resposta do ESBMC: `no_violation_found`
  - CPython: other_failure: sem motivo registrado

- **Função:** `CPUTemperature.value`
  - Expressão suspeita: `(self.temperature - self.min_temp) / temp_range`
  - O que o modelo descreveu: temp_range = max_temp - min_temp comes from object state, no validation. If max_temp == min_temp, temp_range is 0 and division raises ZeroDivisionError. No try/except.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: ZeroDivisionError`
  - CPython: levantou `ZeroDivisionError` com as entradas `[0.0, 0.0, 0.0]`

- **Função:** `CPUTemperature.value`
  - Expressão suspeita: `temp_range = self.max_temp - self.min_temp`
  - O que o modelo descreveu: Attributes max_temp, min_temp, temperature are object state with no type or None guard. If any is None (e.g. default unset), subtraction raises TypeError. Origin of None depends on the class constructor, which is not shown.
  - Veredito: NOT_CONFIRMED
  - Resposta do ESBMC: `no_violation_found`
  - CPython: other_failure: sem motivo registrado

### cps_simpleio_43

Exceção esperada pelo gabarito: `ZeroDivisionError`, em `map_range`.

- **Função:** `map_range`
  - Expressão suspeita: `mapped = (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min`
  - O que o modelo descreveu: Divisor in_max - in_min is zero when in_min == in_max. Both are free parameters and nothing guards this, so ZeroDivisionError is raised. Example: x=1, in_min=2, in_max=2, out_min=0, out_max=10.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: ZeroDivisionError`
  - CPython: levantou `ZeroDivisionError` com as entradas `[-0.0, -0.0, -0.0, -0.0, -0.0]`

### cps_paho_118

Exceção esperada pelo gabarito: `IndexError`, em `Client._host_matches_cert`.

- **Função:** `Client._host_matches_cert`
  - Expressão suspeita: `host_match = host.split('.', 1)[1]`
  - O que o modelo descreveu: host is a free parameter. If cert_host is a wildcard such as '*.example.com' and host has no dot (for example 'localhost' or ''), host.split('.', 1) returns a one-element list. Indexing [1] then raises IndexError. No guard or try/except covers this path. The cert_host split on the next line is safe because cert_host starts with '*.'.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: IndexError; unwinding assertion loop 9; unwinding assertion loop 10`
  - CPython: levantou `IndexError` com as entradas `['', '*.']`

- **Função:** `Client._host_matches_cert`
  - Expressão suspeita: `cert_host[0:2] == '*.'`
  - O que o modelo descreveu: cert_host is a free parameter. If it is None, the slice cert_host[0:2] raises TypeError. Nothing guards against None, and nothing catches the exception.
  - Veredito: ESBMC_TIMEOUT
  - Resposta do ESBMC: `ESBMC excedeu o tempo limite; contraexemplo parcial não reproduzido no CPython.`
  - CPython: other_failure: sem motivo registrado

## Reproduzido no CPython com a exceção esperada, sem prova do ESBMC (5)

### cps_cantools_804

Exceção esperada pelo gabarito: `UnboundLocalError`, em `_dump_signals`.

- **Função:** `_dump_signals`
  - Expressão suspeita: `if signals:`
  - O que o modelo descreveu: `signals` is assigned only inside `for message in database.messages`. If `database.messages` is empty, the loop body never runs and `if signals:` reads an unbound local. No guard covers this path, and a database with no messages is a valid input.
  - Veredito: UNVALIDATED
  - Resposta do ESBMC: `uncaught exception: AttributeError; unwinding assertion loop 9; unwinding assertion loop 3`
  - CPython: levantou `UnboundLocalError` com as entradas `['', 0]`

### cps_opcua_671

Exceção esperada pelo gabarito: `TypeError`, em `application_to_strings`.

- **Função:** `application_to_strings`
  - Expressão suspeita: `('Application Name', app.ApplicationName.to_string())`
  - O que o modelo descreveu: The `optionals` list is built eagerly. `app.ApplicationName.to_string()` runs before the `if v` filter, so the filter cannot protect it. If ApplicationName is None, or is a plain str with no `to_string`, the call raises AttributeError. An app without a name passes every guard and reaches this line.
  - Veredito: NOT_CONFIRMED
  - Resposta do ESBMC: `no_violation_found`
  - CPython: nenhuma exceção em 400 execuções

- **Função:** `application_to_strings`
  - Expressão suspeita: `for url in app.DiscoveryUrls:`
  - O que o modelo descreveu: The loop iterates app.DiscoveryUrls with no guard. If the attribute is None (an optional or unset field), the loop raises TypeError. The earlier `if v` check covers only the optionals list, not this loop.
  - Veredito: BOUND_INCONCLUSIVE
  - Resposta do ESBMC: `unwinding assertion loop 1`
  - CPython: levantou `TypeError` com as entradas `[0, False, False, False, False, False, '']`

### cps_pycomm3_331

Exceção esperada pelo gabarito: `ValueError`, em `PCCCStringType._slc_string_swap`.

- **Função:** `PCCCStringType._slc_string_swap`
  - Expressão suspeita: `[(x2, x1) for x1, x2 in (data[i:i + 2] for i in range(0, len(data), 2))]`
  - O que o modelo descreveu: `data` is a free parameter. When len(data) is odd, the last slice `data[i:i+2]` has length 1. Unpacking it into `x1, x2` raises ValueError (not enough values to unpack). Nothing guards or catches this. Example: data=b'abc'.
  - Veredito: NOT_CONFIRMED
  - Resposta do ESBMC: `no_violation_found`
  - CPython: other_failure: sem motivo registrado

- **Função:** `PCCCStringType._slc_string_swap`
  - Expressão suspeita: `range(0, len(data), 2)`
  - O que o modelo descreveu: `data` has no default and no type restriction. If a caller passes None, `len(None)` raises TypeError. No guard or try/except is present.
  - Veredito: NOT_CONFIRMED
  - Resposta do ESBMC: `no_violation_found`
  - CPython: other_failure: sem motivo registrado

- **Função:** `PCCCStringType._slc_string_swap`
  - Expressão suspeita: `bytes(chain.from_iterable(pairs))`
  - O que o modelo descreveu: If `data` is a str of even length, the slices are strings. `bytes(...)` then receives an iterable of str and raises TypeError. Separately, if `chain` is not imported in the module, this line raises NameError. The module imports are not shown.
  - Veredito: NOT_CONFIRMED
  - Resposta do ESBMC: `no_violation_found`
  - CPython: nenhuma exceção em 32 execuções

### cps_piouart_6

Exceção esperada pelo gabarito: `TypeError`, em `UART.read`.

- **Função:** `UART.read`
  - Expressão suspeita: `buf = array.array(n)`
  - O que o modelo descreveu: self.bits is object state. When self.bits > 8 the code calls array.array(n), where n is the byte count (an int) and not a typecode. array.array requires a str typecode, so any int n raises TypeError. Nothing guards this path, so every call with bits > 8 breaks.
  - Veredito: BOUND_INCONCLUSIVE
  - Resposta do ESBMC: `unwinding assertion loop 4`
  - CPython: other_failure: sem motivo registrado

- **Função:** `UART.read`
  - Expressão suspeita: `buf = bytearray(n)`
  - O que o modelo descreveu: n is a free parameter and nothing validates it. With self.bits <= 8, a negative n makes bytearray(n) raise ValueError (negative count). n=None or a str raises TypeError.
  - Veredito: BOUND_INCONCLUSIVE
  - Resposta do ESBMC: `unwinding assertion loop 4`
  - CPython: nenhuma exceção em 406 execuções

- **Função:** `UART.read`
  - Expressão suspeita: `if n < len(buf):`
  - O que o modelo descreveu: n is reassigned from self.readinto(buf). If readinto returns None (no data available in non-blocking mode), the check n == 0 is false and execution reaches n < len(buf). Comparing None with an int raises TypeError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Unexpected type in int/ptr typecast`
  - CPython: unavailable: original body cannot be rendered for the replay: parameter 'n': missing type

### cps_mavproxy_1447

Exceção esperada pelo gabarito: `KeyError`, em `BatteryModule.cmd_bat`.

- **Função:** `BatteryModule.cmd_bat`
  - Expressão suspeita: `self.battery_level[0]`
  - O que o modelo descreveu: The first statement reads battery_level[0] with no guard. battery_level is also indexed by id later, so it is probably a dict. If it is empty or has no key 0, which is likely before any battery message arrives, this raises KeyError, or IndexError for a list.
  - Veredito: UNVALIDATED
  - Resposta do ESBMC: `Unsupported: non-constant argument in str % formatting; unwinding assertion loop 5; unwinding assertion loop 4`
  - CPython: levantou `KeyError` com as entradas `['', 0, False, False, False, False, False, False, False, False]`

- **Função:** `BatteryModule.cmd_bat`
  - Expressão suspeita: `self.per_cell[id], self.current_battery[id], self.battery_level[id]`
  - O que o modelo descreveu: The guard only checks that id is in voltage_level. The print then indexes three other containers with the same id. If any of them has not been populated for that id, it raises KeyError. This can happen when a voltage message has arrived but the current or battery-level messages have not. battery_level[id] can also be missing even though battery_level[0] was read.
  - Veredito: OTHER_FAILURE
  - Resposta do ESBMC: `Unsupported: non-constant argument in str % formatting; unwinding assertion loop 7; unwinding assertion loop 4`
  - CPython: other_failure: sem motivo registrado

## O ESBMC confirmou um erro, mas não a exceção esperada (5)

### cps_pymodbus_2980

Exceção esperada pelo gabarito: `struct.error`, em `ReadFileRecordRequest.decode`.

- **Função:** `ReadFileRecordRequest.decode`
  - Expressão suspeita: `byte_count = int(data[0])`
  - O que o modelo descreveu: data is a free bytes parameter. With data=b'', data[0] is out of range, so IndexError is raised. Nothing guards the empty case, and self.records has already been reset to [] by then.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: IndexError`
  - CPython: levantou `IndexError` com as entradas `[True, 0, 0]`

- **Função:** `ReadFileRecordRequest.decode`
  - Expressão suspeita: `decoded = struct.unpack('>BHHH', data[count:count + 7])`
  - O que o modelo descreveu: byte_count comes from data[0] and is never compared with len(data). For data=b'\x07\x01', the loop runs with count=1 and the slice has only 1 byte. struct.unpack with '>BHHH' needs exactly 7 bytes, so it raises struct.error. A byte_count that is not a multiple of 7 can also leave a short final slice.
  - Veredito: OTHER_FAILURE
  - Resposta do ESBMC: `uncaught exception: IndexError`
  - CPython: other_failure: sem motivo registrado

### cps_mavproxy_1032

Exceção esperada pelo gabarito: `AttributeError`, em `FakeGPSModule.idle_task`.

- **Função:** `FakeGPSModule.idle_task`
  - Expressão suspeita: `now - self.last_send < 1.0 / self.FakeGPS_settings.rate`
  - O que o modelo descreveu: rate comes from object state (settings) with no guard. If rate is 0 (or 0.0), 1.0 / rate raises ZeroDivisionError. Concrete input: rate=0.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: ZeroDivisionError`
  - CPython: levantou `ZeroDivisionError` com as entradas `[0.0, 0.0, 0.0, 0, 0.0, 0.0, 0.0]`

- **Função:** `FakeGPSModule.idle_task`
  - Expressão suspeita: `int(gps_lat * 10000000.0)`
  - O que o modelo descreveu: lat/lon/yaw come from settings without validation. If None, multiplication raises TypeError. If NaN or inf, int() raises ValueError or OverflowError. The same applies to int(gps_lon * 10000000.0) and int(self.FakeGPS_settings.yaw * 100).
  - Veredito: OTHER_FAILURE
  - Resposta do ESBMC: `Unsupported: arithmetic on a value whose type was lost; isinstance() on a value whose type was lost; uncaught exception: ZeroDivisionError`
  - CPython: other_failure: sem motivo registrado

- **Função:** `FakeGPSModule.idle_task`
  - Expressão suspeita: `if nsats >= 6:`
  - O que o modelo descreveu: If nsats is None (unset default), comparison None >= 6 raises TypeError.
  - Veredito: UNVALIDATED
  - Resposta do ESBMC: `Unsupported: arithmetic on a value whose type was lost; isinstance() on a value whose type was lost`
  - CPython: levantou `TypeError` com as entradas `[0.0, 0.0, 0.0, False, 1.0, 0.0, 0.0]`

### cps_mavproxy_881

Exceção esperada pelo gabarito: `TypeError`, em `FTPModule.__init__`, `FTPModule.check_read_send`.

- **Função:** `FTPModule.check_read_send`
  - Expressão suspeita: `dt = now - self.read_gap_times[g]`
  - O que o modelo descreveu: The only guard checks that read_gaps is non-empty. g is taken from read_gaps[0] and used to index read_gap_times with no membership check. If read_gaps holds a gap that is not in read_gap_times, line 59 raises KeyError. The later reads at lines 68, 72 and 73 use the same g and are only reached if line 59 succeeds.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: KeyError`
  - CPython: levantou `KeyError` com as entradas `[0, 0, 0, 0, 0.0, 0.0, 0.0, 0, False, False, False, 0, 1, 0, 0, 0, 0, 0, 0.0]`

### cps_pymodbus_1738

Exceção esperada pelo gabarito: `struct.error`, em `ReadDeviceInformationResponse.calculateRtuFrameSize`.

- **Função:** `ReadDeviceInformationResponse.calculateRtuFrameSize`
  - Expressão suspeita: `count = int(buffer[7])`
  - O que o modelo descreveu: buffer is a free parameter and nothing checks its length. An empty buffer or one shorter than 8 bytes makes buffer[7] raise IndexError. A None buffer raises TypeError.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `uncaught exception: IndexError`
  - CPython: levantou `IndexError` com as entradas `[0, 0, False]`

- **Função:** `ReadDeviceInformationResponse.calculateRtuFrameSize`
  - Expressão suspeita: `_, object_length = struct.unpack('>BB', buffer[size:size + 2])`
  - O que o modelo descreveu: count comes from buffer[7] and size grows by object_length + 2 on every iteration. Neither is checked against len(buffer). If count is larger than the objects present, or an object_length overruns the buffer, the slice has fewer than 2 bytes. struct.unpack('>BB') then raises struct.error. Example: buffer = bytes(7) + b'\x01', where count=1 and buffer[8:10] is empty.
  - Veredito: NOT_CONFIRMED
  - Resposta do ESBMC: `no_violation_found`
  - CPython: nenhuma exceção em 32 execuções

### cps_gps_127

Exceção esperada pelo gabarito: `IndexError`, em `_parse_degrees`.

- **Função:** `_parse_degrees`
  - Expressão suspeita: `minutes += int(f'{raw[1][:4]:0<4}') / 10000`
  - O que o modelo descreveu: The guard only checks length. A string like '12345' has no '.', so split('.') returns a one-element list and raw[1] is out of range. The call fails with IndexError.
  - Veredito: ESBMC_TIMEOUT
  - Resposta do ESBMC: `ESBMC excedeu o tempo limite; contraexemplo parcial não reproduzido no CPython.`
  - CPython: other_failure: sem motivo registrado

- **Função:** `_parse_degrees`
  - Expressão suspeita: `degrees = int(raw[0]) // 100 * 1000000`
  - O que o modelo descreveu: Any input of length 3 or more with a non-numeric or empty integer part passes the guard. Examples are 'abc.12' and '.123'. int(raw[0]) then raises ValueError. The same failure occurs in int(f'{raw[1][:4]:0<4}') when the fraction is non-numeric, for example '12.ab'.
  - Veredito: CONFIRMED
  - Resposta do ESBMC: `timeout após contraexemplo parcial; exceção reproduzida no CPython: ValueError`
  - CPython: levantou `ValueError` com as entradas `['0<4']`

## O ESBMC apontou um erro que o CPython não validou (5)

### cps_ros2cli_1112

Exceção esperada pelo gabarito: `ValueError`, em `get_port`.

- **Função:** `get_port`
  - Expressão suspeita: `base_port += int(os.environ.get('ROS_DOMAIN_ID', 0))`
  - O que o modelo descreveu: The environment is free input. If ROS_DOMAIN_ID is set to an empty or non-numeric string such as '' or 'abc', int() raises ValueError. The default of 0 only applies when the variable is unset. Nothing catches the exception. If `os` is not imported at module level, NameError is raised instead.
  - Veredito: UNVALIDATED
  - Resposta do ESBMC: `uncaught exception: ValueError; unwinding assertion loop 2; unwinding assertion loop 1`
  - CPython: unavailable: not executed on host: uses os as a value

### cps_pyrtcm_34

Exceção esperada pelo gabarito: `KeyError`, em `RTCMMessage.__str__`.

- **Função:** `RTCMMessage.__str__`
  - Expressão suspeita: `'MSM' in RTCM_MSGIDS[self.identity]`
  - O que o modelo descreveu: When _labelmsm is truthy and identity is not a key of RTCM_MSGIDS, for example an unknown message type, the lookup raises KeyError. The 'and' guard checks only _labelmsm.
  - Veredito: UNVALIDATED
  - Resposta do ESBMC: `uncaught exception: IndexError; unwinding assertion loop 5; unwinding assertion loop 4; unwinding assertion loop 3`
  - CPython: unavailable: not executed on host: uses introspection attribute __dict__

- **Função:** `RTCMMessage.__str__`
  - Expressão suspeita: `prn = sats[att2idx(att)]`
  - O que o modelo descreveu: sats and cells are built by sat2prn and cell2prn. The index comes from the attribute name. If the lists are shorter than the index, the lookup raises IndexError. Likewise `prn, sig = cells[...]` raises if an element does not unpack into two values.
  - Veredito: UNVALIDATED
  - Resposta do ESBMC: `uncaught exception: IndexError; unwinding assertion loop 10; unwinding assertion loop 5; unwinding assertion loop 4; unwinding assertion loop 6`
  - CPython: unavailable: not executed on host: uses introspection attribute __dict__

- **Função:** `RTCMMessage.__str__`
  - Expressão suspeita: `if self._unknown:`
  - O que o modelo descreveu: The attribute is read with no default. If an object is built without setting _unknown, the read raises AttributeError.
  - Veredito: UNVALIDATED
  - Resposta do ESBMC: `uncaught exception: IndexError; unwinding assertion loop 10; unwinding assertion loop 5; unwinding assertion loop 4; unwinding assertion loop 6`
  - CPython: unavailable: not executed on host: uses introspection attribute __dict__

### cps_pythoncan_225

Exceção esperada pelo gabarito: `ValueError`, em `ASCReader.__iter__`.

- **Função:** `ASCReader.__iter__`
  - Expressão suspeita: `timestamp, channel, dummy = temp.split(None, 2)`
  - O que o modelo descreveu: The guard only requires a non-empty line starting with a digit. A line such as '12' or '1 2' passes it. split(None, 2) then returns fewer than 3 items, so the 3-way unpack raises ValueError. Nothing catches it.
  - Veredito: OTHER_FAILURE
  - Resposta do ESBMC: `uncaught exception: IndexError; unwinding assertion loop 16; unwinding assertion loop 1`
  - CPython: other_failure: sem motivo registrado

- **Função:** `ASCReader.__iter__`
  - Expressão suspeita: `timestamp = float(timestamp)`
  - O que o modelo descreveu: The first token only has to start with a digit. A token like '1abc' or '12:30' passes the guard, and float() raises ValueError on it.
  - Veredito: OTHER_FAILURE
  - Resposta do ESBMC: `uncaught exception: IndexError; unwinding assertion loop 16; unwinding assertion loop 1`
  - CPython: other_failure: sem motivo registrado

- **Função:** `ASCReader.__iter__`
  - Expressão suspeita: `can_id_str, _ = dummy.split(None, 1)`
  - O que o modelo descreveu: A line like '1 1 r' gives dummy == 'r'. It ends in 'r', so it enters the remote-frame branch. split(None, 1) returns a single element, and the 2-way unpack raises ValueError.
  - Veredito: OTHER_FAILURE
  - Resposta do ESBMC: `uncaught exception: IndexError; unwinding assertion loop 16; unwinding assertion loop 1`
  - CPython: other_failure: sem motivo registrado

- **Função:** `ASCReader.__iter__`
  - Expressão suspeita: `can_id_str, _, _, dlc = dummy.split(None, 3)`
  - O que o modelo descreveu: If the 5-way unpack fails, the fallback runs inside the except handler. A dummy with fewer than 4 tokens, for example '1 1 Rx d', makes the 4-way unpack raise ValueError again, and nothing catches it.
  - Veredito: OTHER_FAILURE
  - Resposta do ESBMC: `uncaught exception: IndexError; unwinding assertion loop 16; unwinding assertion loop 1`
  - CPython: other_failure: sem motivo registrado

- **Função:** `ASCReader.__iter__`
  - Expressão suspeita: `dlc = int(dlc)`
  - O que o modelo descreveu: The dlc token comes straight from the file text. A non-numeric value such as 'x' makes int() raise ValueError.
  - Veredito: OTHER_FAILURE
  - Resposta do ESBMC: `uncaught exception: IndexError; unwinding assertion loop 16; unwinding assertion loop 1`
  - CPython: other_failure: sem motivo registrado

- **Função:** `ASCReader.__iter__`
  - Expressão suspeita: `frame.append(int(byte, 16))`
  - O que o modelo descreveu: Data tokens are parsed as hex with no validation. A token such as 'ZZ' makes int() raise ValueError. A token such as '1FF' parses, but bytearray.append then raises ValueError because the value is over 255.
  - Veredito: OTHER_FAILURE
  - Resposta do ESBMC: `uncaught exception: IndexError; unwinding assertion loop 16; unwinding assertion loop 1`
  - CPython: other_failure: sem motivo registrado

### cps_pyspartn_4

Exceção esperada pelo gabarito: `TypeError`, em `SPARTNMessage.__init__`.

- **Função:** `SPARTNMessage.__init__`
  - Expressão suspeita: `self._key = bytes.fromhex(key)`
  - O que o modelo descreveu: key defaults to getenv('MQTTKEY', None). If neither the key kwarg nor the env var is set, key is None and bytes.fromhex(None) raises TypeError. The decrypt flag does not guard it, so any construction with a valid preamble and no key fails. An explicit key=None also fails.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: bytes.fromhex() is only supported on a constant string`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `SPARTNMessage.__init__`
  - Expressão suspeita: `self._key = bytes.fromhex(key)`
  - O que o modelo descreveu: If key is a non-hex string, such as an empty-string-free arbitrary text or an odd-length hex string, bytes.fromhex raises ValueError. The key kwarg or MQTTKEY env var is free input and nothing validates it. A non-str key, such as bytes, raises TypeError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: bytes.fromhex() is only supported on a constant string`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `SPARTNMessage.__init__`
  - Expressão suspeita: `self._validate = int(kwargs.get('validate', VALCRC))`
  - O que o modelo descreveu: validate comes from kwargs. A non-numeric string raises ValueError, and None raises TypeError in int(). Nothing guards it.
  - Veredito: UNVALIDATED
  - Resposta do ESBMC: `uncaught exception: AttributeError`
  - CPython: unavailable: not executed on host: uses introspection attribute __dict__

### cps_mavproxy_1380

Exceção esperada pelo gabarito: `TypeError`, em `MPSlipMapPanel.click_position_text`.

- **Função:** `MPSlipMapPanel.click_position_text`
  - Expressão suspeita: `delta = terrain_height - self.last_terrain_height`
  - O que o modelo descreveu: terrain_height is None or a float, so `terrain_height == '?'` is never true. The '?' string lives in terrain_height_str, not in terrain_height. Take a second click where GetElevation returns None, with state.elevation != 'None', last_click_pos not None, and last_terrain_height a float from an earlier click. The guard passes and `None - float` raises TypeError. The intended reset of last_terrain_height to None never runs.
  - Veredito: UNVALIDATED
  - Resposta do ESBMC: `Unsupported: non-constant argument in str % formatting; unwinding assertion loop 1; unwinding assertion loop 3`
  - CPython: nenhuma exceção em 500 execuções

## O ESBMC não aceitou o programa de teste (20)

### cps_pymavlink_1259

Exceção esperada pelo gabarito: `struct.error`, em `DFReader_binary.init_arrays_fast`.

- **Função:** `DFReader_binary.init_arrays_fast`
  - Expressão suspeita: `fmt_type = fmt_fmt.type`
  - O que o modelo descreveu: fmt_fmt is bound only when a format named 'FMT' exists. If self.formats is empty or has no 'FMT' entry, the loop ends without assigning it. The next line then reads fmt_fmt.type and raises UnboundLocalError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: external array.array is both called and read`
  - CPython: não executado

- **Função:** `DFReader_binary.init_arrays_fast`
  - Expressão suspeita: `elements = list(struct.unpack(fmt_fmt.msg_struct, body))`
  - O que o modelo descreveu: The FMT loop slices data[ofs+3:ofs+fmt_fmt.len] and unpacks it with no length check. A truncated log can end with a partial FMT message, so the slice is shorter than the struct size. struct.unpack then raises struct.error. The other three loops guard against this and this one does not.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: external array.array is both called and read`
  - CPython: não executado

- **Função:** `DFReader_binary.init_arrays_fast`
  - Expressão suspeita: `if not idata in type_instances[mtype]:`
  - O que o modelo descreveu: type_instances[mtype] is created only when instance_field is truthy. The later block runs whenever instance_field is not None. If instance_field is 0 or an empty string, the lookup raises KeyError. Separately, idata is a memoryview slice. If data_map is a writable buffer such as mmap or bytearray, the memoryview is unhashable and the `in` test raises TypeError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: external array.array is both called and read`
  - CPython: não executado

### cps_opcua_1131

Exceção esperada pelo gabarito: `IndexError`, em `HistoryDict.read_event_history`, `HistoryDict.read_node_history`.

- **Função:** `HistoryDict.read_node_history`
  - Expressão suspeita: `cont = results[self.max_history_data_response_size + 1].SourceTimestamp`
  - O que o modelo descreveu: When len(results) == max_history_data_response_size + 1, the guard passes. Then results[max+1] is one past the last element, so it raises IndexError. For example, max=2 with 3 matching datachanges gives results[3] on a list of length 3. Even when it doesn't raise, the continuation point skips the element at index max. That element is the first one cut from the page.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Cannot resolve attribute 'SourceTimestamp' on Subscript result`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `HistoryDict.read_event_history`
  - Expressão suspeita: `cont = results[self.max_history_data_response_size + 1].Time`
  - O que o modelo descreveu: The guard checks len(results) > max, so len(results) == max+1 passes it. In that case results[max+1] is one past the end. Example: max=2, 3 matching events, nb_values=None. The index is also off by one when the list is long enough: it skips the event at index max, which should be the continuation point. The state is reachable from valid input, because self._events[source_id] can hold max+1 events.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Cannot resolve attribute 'Time' on Subscript result`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_opcua_1955

Exceção esperada pelo gabarito: `struct.error`, em `DataSetWriter.generate_uadp_dataset`.

- **Função:** `DataSetWriter.generate_uadp_dataset`
  - Expressão suspeita: `ds.Header.Status = UInt16(status.value >> 16 & 65535)`
  - O que o modelo descreveu: In the RawData and Variant branches, status is whatever the source returns. If the source returns None for the status, status.value raises AttributeError when the Status content mask bit is set. Only the third branch overwrites status with a valid StatusCode.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Cannot resolve nested attribute: _meta`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `DataSetWriter.generate_uadp_dataset`
  - Expressão suspeita: `msg_cfg.DataSetMessageContentMask`
  - O que o modelo descreveu: msg_cfg is read straight from self._cfg.MessageSettings. In OPC UA data types this field is an optional extension object that can be None. The first `in msg_cfg.DataSetMessageContentMask` test then raises AttributeError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Cannot resolve nested attribute: _meta`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `DataSetWriter.generate_uadp_dataset`
  - Expressão suspeita: `ds = UadpDataSetRaw(header, b''.join(data))`
  - O que o modelo descreveu: b''.join(data) needs data to be an iterable of bytes-like items. If get_raw() returns None, or items that are not bytes (such as ints or Variants), it raises TypeError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Cannot resolve nested attribute: _meta`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_pythoncan_1811

Exceção esperada pelo gabarito: `ValueError`, em `ASCReader.__iter__`, `ASCReader._process_fd_can_frame`.

- **Função:** `ASCReader.__iter__`
  - Expressão suspeita: `timestamp = float(_timestamp) + self.start_time`
  - O que o modelo descreveu: The trigger-block branch is the only place in this function that sets self.start_time. In python-can, __init__ sets start_time to None when relative_timestamp is False. If a message line comes before any 'Begin Triggerblock' line, or the header has none, start_time stays None. Then float(_timestamp) + None raises TypeError. The try block only catches ValueError, so the TypeError escapes the generator. I have not seen __init__ or _extract_header, so this is inferred from python-can.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: calling ASCReader._datetime_to_timestamp without a converted definition is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `ASCReader.__iter__`
  - Expressão suspeita: `self.start_time = 0.0 if self.relative_timestamp else self._datetime_to_timestamp(datetime_str)`
  - O que o modelo descreveu: When relative_timestamp is False, the trigger line's datetime_string goes to _datetime_to_timestamp. That helper presumably calls strptime or similar. A string that matches the regex but is not a valid date or time, such as month 13 or an unsupported format, would raise ValueError. The call sits outside the try block, so the ValueError escapes the generator. I have not seen the helper or the regex, so this is a guess.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: calling ASCReader._datetime_to_timestamp without a converted definition is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `ASCReader._process_fd_can_frame`
  - Expressão suspeita: `channel, direction, rest_of_message = line.split(None, 2)`
  - O que o modelo descreveu: line is a free string. An empty line, or one with fewer than 3 tokens such as 'a b', makes split return fewer than 3 items. The unpack then raises ValueError. No try/except exists in this function.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: calling ASCReader._check_base without a converted definition is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `ASCReader._process_fd_can_frame`
  - Expressão suspeita: `msg_kwargs['channel'] = int(channel) - 1`
  - O que o modelo descreveu: channel is the first token of a free line. A non-numeric token such as 'x Rx foo' makes int() raise ValueError. Nothing validates or catches it.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: calling ASCReader._datetime_to_timestamp without a converted definition is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `ASCReader._process_fd_can_frame`
  - Expressão suspeita: `can_id_str, frame_name_or_brs, rest_of_message = rest_of_message.split(None, 2)`
  - O que o modelo descreveu: The else branch is taken for any rest_of_message that is not 'errorframe'. This includes a string with fewer than 3 tokens, such as '1 Rx 123'. split then returns too few items and the unpack raises ValueError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: calling ASCReader._datetime_to_timestamp without a converted definition is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `ASCReader._process_fd_can_frame`
  - Expressão suspeita: `esi, dlc_str, data_length_str, data = rest_of_message.split(None, 3)`
  - O que o modelo descreveu: The unpack needs 4 tokens (5 on the else branch at line 60). The code treats data_length == 0 as a valid case, which suggests lines may end after the data length. Such a line gives only 3 tokens and raises ValueError. This is the likely real-world case for remote frames.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: calling ASCReader._datetime_to_timestamp without a converted definition is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `ASCReader._process_fd_can_frame`
  - Expressão suspeita: `dlc = int(dlc_str, self._converted_base)`
  - O que o modelo descreveu: dlc_str and data_length_str come from the free input line. A non-numeric or out-of-base token raises ValueError at int(dlc_str, base) or int(data_length_str). Neither call is guarded.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: calling ASCReader._datetime_to_timestamp without a converted definition is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `ASCReader._process_fd_can_frame`
  - Expressão suspeita: `dlc2len(dlc)`
  - O que o modelo descreveu: dlc is parsed from the input and is not range-checked. A value above 15, or a negative value from int(), may raise IndexError or KeyError if dlc2len indexes a fixed table. The implementation is not shown, so this is uncertain.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: calling ASCReader._datetime_to_timestamp without a converted definition is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_cantools_595

Exceção esperada pelo gabarito: `AttributeError`, em `SystemLoader._load_comments`.

- **Função:** `SystemLoader._load_comments`
  - Expressão suspeita: `tmp = [x.strip() for x in l_2.text.split('\n')]`
  - O que o modelo descreveu: l_2 comes from _get_arxml_children over DESC/*L-2 elements. An empty element like <L-2 L="EN"/> has text None in ElementTree. Then l_2.text.split raises AttributeError. No guard or try/except.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Could not resolve type of receiver in member call '.attrib.get()'. Add a type annotation to the function parameter or local variable so the attribute chain can be typed.`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_pythoncan_1599

Exceção esperada pelo gabarito: `KeyError`, em `find_available_interfaces`.

- **Função:** `find_available_interfaces`
  - Expressão suspeita: `interfaces = [i['ifname'] for i in output_json if i['link_type'] == 'can']`
  - O que o modelo descreveu: The comprehension indexes i['link_type'] and i['ifname'] directly. Output comes from an external command, and some interface entries may omit link_type, for example with older or different iproute2 output. Such an entry raises KeyError, and nothing on this path catches it. The function should return a list and never raise.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: except with a dotted/attribute exception type is not supported`
  - CPython: não executado

- **Função:** `find_available_interfaces`
  - Expressão suspeita: `for i in output_json if i['link_type'] == 'can'`
  - O que o modelo descreveu: json.loads accepts any valid JSON, such as 'null', '5' or '{}', without raising JSONDecodeError. The result then reaches the comprehension. 'null' or a number gives TypeError because it is not iterable. A JSON object iterates over string keys, so i['link_type'] raises TypeError (string indices must be integers). A list of non-dict items fails the same way. None of these are handled.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: except with a dotted/attribute exception type is not supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_pythoncan_1293

Exceção esperada pelo gabarito: `AttributeError`, em `IscanError.__init__`.

- **Função:** `IscanError.__init__`
  - Expressão suspeita: `description = ': ' + self.ERROR_CODES[self.error_code]`
  - O que o modelo descreveu: The code reads self.error_code before the assignment self.error_code = error_code. Unless a class attribute named error_code exists, the read raises AttributeError. The except clause catches only KeyError, so the AttributeError escapes and every construction fails. If a class-level default exists, the lookup uses that default instead of the passed error_code. That gives a wrong description or a spurious KeyError that is silently swallowed.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Unsupported: keyword argument 'error_code' to the modelled method Exception`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `IscanError.__init__`
  - Expressão suspeita: `super().__init__(f'Function {self.function.__name__} failed{description}', error_code=error_code)`
  - O que o modelo descreveu: The f-string reads self.function.__name__ before self.function = function runs. If the first lookup did not raise, this line raises AttributeError because the instance has no function attribute. A class attribute that is not a function, such as None, would also raise AttributeError on __name__. The parameter function should be used instead.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Unsupported: keyword argument 'error_code' to the modelled method Exception`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_pyserial_820

Exceção esperada pelo gabarito: `UnboundLocalError`, em `PosixPollSerial.read`.

- **Função:** `PosixPollSerial.read`
  - Expressão suspeita: `if fd == self.pipe_abort_read_r:`
  - O que o modelo descreveu: `fd` is bound only by the `for fd, event in poll.poll(...)` loop. If poll() times out and returns an empty list, the loop body never runs. On the first while iteration, the read at line 16 then raises UnboundLocalError. This happens with a finite `_timeout` when no data arrives. On later iterations a stale `fd` from the previous pass is used instead.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: class 'PlatformSpecific' is defined 2 times (lines 213 313); ESBMC keys a class symbol by name alone, so the definitions would share one symbol. Rename all but one.`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `PosixPollSerial.read`
  - Expressão suspeita: `if size > 0:`
  - O que o modelo descreveu: `size` is a free parameter. Passing None raises TypeError at the comparison `size > 0`, because None cannot be compared with an int. The earlier is_open check does not guard this.
  - Veredito: SPEC_FAILED
  - Resposta do ESBMC: `The JSON was rejected: stub 'select.select': the code unpacks its result into 3 names, so it needs tuple[...] with 3 items, not 'list[list[int]]'`
  - CPython: não executado

### cps_pymavlink_1217

Exceção esperada pelo gabarito: `TypeError`, em `add_message`.

- **Função:** `add_message`
  - Expressão suspeita: `messages[mtype]._instances[instance_value] = msg`
  - O que o modelo descreveu: Line 3 stores `messages[mtype] = msg` directly, without `_instances`, when the msg has no instance value. If a later msg with the same mtype has an instance value, `mtype in messages` is true and the code skips initialisation. Line 10 then reads `messages[mtype]._instances` on the stored msg, which has no such attribute, so AttributeError is raised. Concrete input: call once with a msg whose instance field value is None, then again with a non-None value.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Cannot resolve attribute '_instances' on Subscript result`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `add_message`
  - Expressão suspeita: `msg._instance_field is None or getattr(msg, msg._instance_field, None) is None`
  - O que o modelo descreveu: msg is a free parameter. If it is None, or if it is an object with no `_instance_field` attribute, the first access `msg._instance_field` raises AttributeError. No guard or try/except protects it.
  - Veredito: ESBMC_TIMEOUT
  - Resposta do ESBMC: `ESBMC direto excedeu o tempo limite de 180s.`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_opcua_1826

Exceção esperada pelo gabarito: `TypeError`, em `UaProcessor._process_message`.

- **Função:** `UaProcessor._process_message`
  - Expressão suspeita: `elif self.session is None: _logger.warning('Received a request of type %d without an existing session', typeid.Identifier) raise ua.uaerrors.BadUserAccessDenied`
  - O que o modelo descreveu: typeid is a free input. When a client sends CloseSecureChannelRequest with no session (self.session is None), the first elif raises BadUserAccessDenied. The CloseSecureChannel branch later in the function is then never reached on that path, so the secure channel is not closed and no response is sent. The same happens when permissions.check_validity returns False. The branch only works when a session already exists.
  - Veredito: UNSUPPORTED
  - Resposta do ESBMC: `async entry point: async method or nested coroutine`
  - CPython: não executado

### cps_pymodbus_2977

Exceção esperada pelo gabarito: `struct.error`, em `WriteMultipleRegistersRequest.decode`.

- **Função:** `WriteMultipleRegistersRequest.decode`
  - Expressão suspeita: `self.address, self.count, _byte_count = struct.unpack('>HHB', data[:5])`
  - O que o modelo descreveu: data is a free bytes parameter with no length check. '>HHB' needs exactly 5 bytes. If data is shorter than 5 bytes, for example b'' or b'\x00\x01', data[:5] is short and struct.unpack raises struct.error. Nothing catches it.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Tuple unpacking only supports simple names, not Attribute`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `WriteMultipleRegistersRequest.decode`
  - Expressão suspeita: `self.registers.append(struct.unpack('>H', data[idx:idx + 2])[0])`
  - O que o modelo descreveu: self.count comes from the untrusted header, and _byte_count is discarded and never checked. If the payload is shorter than count*2 bytes, for example a 5-byte header with count=1, the slice data[idx:idx+2] is shorter than 2 bytes. struct.unpack('>H', ...) then raises struct.error. A mismatched count and byte_count is also accepted silently.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Tuple unpacking only supports simple names, not Attribute`
  - CPython: não executado

### cps_minimqtt_5

Exceção esperada pelo gabarito: `IndexError`, em `MQTT.connect`.

- **Função:** `MQTT.connect`
  - Expressão suspeita: `raise MMQTTException(CONNACK_ERRORS[rc[3]])`
  - O que o modelo descreveu: The CONNACK read returns 3 bytes, so valid indices are 0 to 2. When the broker sends a non-zero return code (rc[2] != 0), the code evaluates rc[3] and raises IndexError. The intended MMQTTException with the CONNACK error text is never raised.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: unsupported: attribute '_sock' holds a '_Obj_self__sock' and is assigned a '_Opaque'; an attribute holding instances of unrelated classes is not modelled`
  - CPython: não executado

- **Função:** `MQTT.connect`
  - Expressão suspeita: `assert self._keep_alive < MQTT_TOPIC_LENGTH_LIMIT`
  - O que o modelo descreveu: keep_alive is a free attribute. Any truthy value at or above MQTT_TOPIC_LENGTH_LIMIT passes the `if` and then fails the assert, so AssertionError is raised. The limit is a topic-length constant, not a keep-alive limit.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: unsupported: attribute '_sock' holds a '_Obj_self__sock' and is assigned a '_Opaque'; an attribute holding instances of unrelated classes is not modelled`
  - CPython: não executado

- **Função:** `MQTT.connect`
  - Expressão suspeita: `remaining_length += 2 + len(self._user) + 2 + len(self._pass)`
  - O que o modelo descreveu: Only _user is checked. If _user is set and _pass is None (a username without a password), len(None) raises TypeError. The same applies to len(self._lw_msg) when _lw_topic is set and _lw_msg is None.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: calling attribute 'on_connect', whose value is not known, is not supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_umqtt_1149

Exceção esperada pelo gabarito: `IndexError`, em `MQTTClient.connect`.

- **Função:** `MQTTClient.connect`
  - Expressão suspeita: `sz += 2 + len(self.user) + 2 + len(self.pswd)`
  - O que o modelo descreveu: The guard checks only self.user. A client with a username and no password (pswd=None, a common default) passes it. Then len(None) raises TypeError. The same pattern applies to lw_topic with lw_msg=None in the lw_topic block.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: unsupported: attribute 'sock' holds a '_Obj_self_sock' and is assigned a 'socket'; an attribute holding instances of unrelated classes is not modelled`
  - CPython: não executado

- **Função:** `MQTTClient.connect`
  - Expressão suspeita: `assert self.keepalive < 65536`
  - O que o modelo descreveu: keepalive is object state set by the caller. A truthy value of 65536 or more passes the outer guard and fails the assert. A negative value passes both checks. Then msg[7] |= (negative >> 8) gives a negative or out-of-range byte, which raises ValueError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: unsupported: attribute 'sock' holds a '_Obj_self_sock' and is assigned a 'socket'; an attribute holding instances of unrelated classes is not modelled`
  - CPython: não executado

- **Função:** `MQTTClient.connect`
  - Expressão suspeita: `assert resp[0] == 32 and resp[1] == 2`
  - O que o modelo descreveu: sock.read(4) can return None (non-blocking or timeout) or fewer than 4 bytes (peer closed). Then resp[0] raises TypeError or IndexError. resp[3] and resp[2] are read later with the same risk. A reply that is not a CONNACK also trips the assert instead of raising a proper error.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: bytearray is not supported; use bytes for an immutable byte sequence`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `MQTTClient.connect`
  - Expressão suspeita: `msg[6] = clean_session << 1`
  - O que o modelo descreveu: clean_session is a free parameter. None gives a TypeError on the shift. An int of 128 or more gives a value outside 0..255, so the bytearray assignment raises ValueError. Only True or False work as intended.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: unsupported: attribute 'sock' holds a '_Obj_self_sock' and is assigned a '_Socket'; an attribute holding instances of unrelated classes is not modelled`
  - CPython: não executado

### cps_udsoncan_291

Exceção esperada pelo gabarito: `UnicodeDecodeError`, em `AsciiCodec.decode`.

- **Função:** `AsciiCodec.decode`
  - Expressão suspeita: `string_bin.decode('ascii')`
  - O que o modelo descreveu: string_bin is free bytes input. Any byte >= 0x80 (e.g. b'\xff') makes decode('ascii') raise UnicodeDecodeError before the length check. No guard or try/except. The function otherwise reports bad input as ValueError, so this is a different exception type. UnicodeDecodeError is a subclass of ValueError, so callers catching ValueError would still catch it.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: 241c3299315c_a2.py:83:16: unsupported: 'AsciiCodec.__init__' does not call the base __init__ that sets 'packstr' on every path, so reading 'packstr' on a 'AsciiCodec' instance raises AttributeError, which is not modelled`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `AsciiCodec.decode`
  - Expressão suspeita: `len(string_ascii) != self.string_len`
  - O que o modelo descreveu: self.string_len is object state. If __init__ does not set it, or sets it to None, reading it raises AttributeError. If it is None, the comparison is always true, so every input hits the ValueError branch. The class is not shown, so this depends on unseen state.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: 90eb30805068_a2.py:95:16: unsupported: 'AsciiCodec.__init__' does not call the base __init__ that sets 'packstr' on every path, so reading 'packstr' on a 'AsciiCodec' instance raises AttributeError, which is not modelled`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_udsoncan_198

Exceção esperada pelo gabarito: `UnboundLocalError`, em `Client.send_request`.

- **Função:** `Client.send_request`
  - Expressão suspeita: `raise TimeoutException('Did not receive response in time. %s time has expired (timeout=%.3f sec)' % (timeout_name_to_report, timeout_value))`
  - O que o modelo descreveu: `timeout_name_to_report` is assigned only in `except TimeoutException`. If `wait_frame` returns None without raising, `timed_out` stays False and `recv_payload is None` enters the block. With `spr_used` False, the `%` formatting reads the unassigned `timeout_name_to_report`. That raises UnboundLocalError instead of the intended TimeoutException.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: Could not resolve type of receiver in member call '.service.use_subfunction()'. Add a type annotation to the function parameter or local variable so the attribute chain can be typed.`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_pythoncan_713

Exceção esperada pelo gabarito: `UnboundLocalError`, em `CanutilsLogReader.__iter__`.

- **Função:** `CanutilsLogReader.__iter__`
  - Expressão suspeita: `msg = Message(timestamp=timestamp, arbitration_id=canId & 536870911, is_extended_id=isExtended, is_remote_frame=isRemoteFrame, dlc=dlc, data=dataBin, channel=channel)`
  - O que o modelo descreveu: A remote frame such as '123#R' sets isRemoteFrame=True and skips the dataBin assignment. If the frame is not an error frame, line 29 reads dataBin, which was never assigned. A remote frame is valid input, so this path is reachable and raises UnboundLocalError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: passing a dynamically-typed variable to a function is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `CanutilsLogReader.__iter__`
  - Expressão suspeita: `timestamp, channel, frame = temp.split()`
  - O que o modelo descreveu: A non-empty line with fewer or more than 3 tokens, such as a comment line or a truncated line, passes the blank-line guard. Unpacking then raises ValueError. Nothing catches it.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: passing a dynamically-typed variable to a function is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `CanutilsLogReader.__iter__`
  - Expressão suspeita: `canId, data = frame.split('#')`
  - O que o modelo descreveu: If frame has no '#' or has more than one, the split returns a list of length other than 2. Unpacking then raises ValueError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: passing a dynamically-typed variable to a function is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `CanutilsLogReader.__iter__`
  - Expressão suspeita: `dataBin.append(int(data[i:i + 2], 16))`
  - O que o modelo descreveu: If data has odd length, the last slice is one character. If data contains non-hex characters, int(...,16) also fails. Both cases raise ValueError. The same unchecked-parse problem exists for int(canId,16) on line 13, float(timestamp[1:-1]) on line 8 and int(data[1:]) on line 17.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: passing a dynamically-typed variable to a function is not yet supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_pymavlink_1058

Exceção esperada pelo gabarito: `KeyError`, em `DFReader_binary.init_arrays_fast`.

- **Função:** `DFReader_binary.init_arrays_fast`
  - Expressão suspeita: `fmt_type = fmt_fmt.type`
  - O que o modelo descreveu: fmt_fmt is bound only when some format in self.formats is named 'FMT'. If self.formats is empty, or has no 'FMT' entry, the loop ends without binding it. Line 12 then reads the unbound local and raises UnboundLocalError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: external array.array is both called and read`
  - CPython: não executado

- **Função:** `DFReader_binary.init_arrays_fast`
  - Expressão suspeita: `mtype = self.name_to_id['UNIT']`
  - O que o modelo descreveu: name_to_id is rebuilt from scratch at the top of the function and filled only from FMT records found in the file. A log without a UNIT, MULT or FMTU format record leaves the key missing. The lookups at lines 36, 45 and 55 then raise KeyError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: external array.array is both called and read`
  - CPython: não executado

- **Função:** `DFReader_binary.init_arrays_fast`
  - Expressão suspeita: `format_spec = FORMAT_TO_STRUCT[fmt_fmt.format[i]][0]`
  - O que o modelo descreveu: The loop index is bounded by len(fmt_fmt.columns) but indexes fmt_fmt.format. If format is shorter than columns, this raises IndexError. If format contains a character missing from FORMAT_TO_STRUCT, it raises KeyError. Both cases are possible with a non-standard or corrupt FMT definition.
  - Veredito: BOUND_INCONCLUSIVE
  - Resposta do ESBMC: `unwinding assertion loop 5`
  - CPython: other_failure: sem motivo registrado

- **Função:** `DFReader_binary.init_arrays_fast`
  - Expressão suspeita: `elements = list(struct.unpack(fmt_fmt.msg_struct, body))`
  - O que o modelo descreveu: The slice data[ofs+3:ofs+fmt_fmt.len] is shorter than the struct size when a FMT record is cut off at the end of the file. struct.unpack then raises struct.error. The later loops guard against this case, but this one does not.
  - Veredito: BOUND_INCONCLUSIVE
  - Resposta do ESBMC: `unwinding assertion loop 5`
  - CPython: other_failure: sem motivo registrado

### cps_mavproxy_989

Exceção esperada pelo gabarito: `ZeroDivisionError`, em `LogModule.log_status`.

- **Função:** `LogModule.log_status`
  - Expressão suspeita: `speed = os.path.getsize(self.download_filename) / (1000.0 * dt)`
  - O que o modelo descreveu: dt is the time since download_start. If the function runs right after download_start is set, or the clock has coarse resolution, dt is 0.0. The guard only checks download_filename, so 1000.0 * dt is 0.0 and the division raises ZeroDivisionError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: uncaught exception [N6type2t18symbolic_type_excpE]`
  - CPython: unavailable: original body cannot be rendered for the replay: parameter 'console': missing type

- **Função:** `LogModule.log_status`
  - Expressão suspeita: `pct = 100.0 * file_size / size`
  - O que o modelo descreveu: When the log entry m exists but m.size is 0 (an empty or unknown-size log), size is 0. The check for m being None does not exclude this, so the division raises ZeroDivisionError.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: uncaught exception [N6type2t18symbolic_type_excpE]`
  - CPython: unavailable: original body cannot be rendered for the replay: parameter 'console': missing type

### cps_mavproxy_741

Exceção esperada pelo gabarito: `ValueError`, em `LogModule.log_status`.

- **Função:** `LogModule.log_status`
  - Expressão suspeita: `speed = os.path.getsize(self.download_filename) / (1000.0 * dt)`
  - O que o modelo descreveu: dt is time.time() minus self.download_start. If the status is called right after the download starts, or the clock is coarse or mocked, dt is 0.0. Then 1000.0 * dt is 0.0 and the division raises ZeroDivisionError. The only guard is the download_filename None check, so it does not stop this.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: uncaught exception [N6type2t18symbolic_type_excpE]`
  - CPython: unavailable: ESBMC produced no verdict to validate

- **Função:** `LogModule.log_status`
  - Expressão suspeita: `highest = max(self.download_set)`
  - O que o modelo descreveu: download_set holds the received chunks. When download_filename is set but no chunk has arrived yet, the set is empty. Then max() on an empty set raises ValueError. No guard covers this on the path after the filename check.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: uncaught exception [N6type2t18symbolic_type_excpE]`
  - CPython: unavailable: ESBMC produced no verdict to validate

### cps_ros2cli_646

Exceção esperada pelo gabarito: `AttributeError`, em `ListVerb.main`.

- **Função:** `ListVerb.main`
  - Expressão suspeita: `sorted_names = sorted(response.result.names)`
  - O que o modelo descreveu: The loop reaches future.result() is None when the service call times out (spin_until_future_complete with timeout_sec=1.0) or fails. The code only prints the error and falls through. response = future.result() is then None, and response.result.names raises AttributeError. The print is an error handler that does not skip the iteration.
  - Veredito: LLM_ONLY
  - Resposta do ESBMC: `UNSUPPORTED: ERROR: subscripting a value whose type is not known is not supported`
  - CPython: unavailable: ESBMC produced no verdict to validate

## Sem decisão: limite de voltas ou de tempo (3)

### cps_pyserial_149

Exceção esperada pelo gabarito: `TypeError`, em `FramedPacket.data_received`.

- **Função:** `FramedPacket.data_received`
  - Expressão suspeita: `for byte in serial.iterbytes(data):`
  - O que o modelo descreveu: data is a free parameter with no type check. If a caller passes None or an int, serial.iterbytes (memoryview(b)) raises TypeError. This is a caller-contract violation rather than a defect in normal use.
  - Veredito: BOUND_INCONCLUSIVE
  - Resposta do ESBMC: `unwinding assertion loop 2; unwinding assertion loop 1`
  - CPython: nenhuma exceção em 400 execuções

### cps_mavproxy_1572

Exceção esperada pelo gabarito: `AttributeError`, em `FTPModule.send`.

- **Função:** `FTPModule.send`
  - Expressão suspeita: `payload.extend(bytearray([0] * (HDR_Len + MAX_Payload - plen)))`
  - O que o modelo descreveu: The code calls payload.extend on the result of op.pack(). If pack() returns bytes (or any object without extend), a short payload makes line 5 raise AttributeError. The guard only checks the length, not the type. This is plausible but unconfirmed, because the type of op and the pack() implementation are not shown.
  - Veredito: BOUND_INCONCLUSIVE
  - Resposta do ESBMC: `unwinding assertion loop 5`
  - CPython: other_failure: sem motivo registrado

- **Função:** `FTPModule.send`
  - Expressão suspeita: `print('> %s dt=%.2f' % (op, now - self.last_op_time))`
  - O que o modelo descreveu: With debug > 1, the code computes now - self.last_op_time. If __init__ leaves last_op_time as None, or never sets it, the first send raises TypeError or AttributeError. The guard only tests debug. The class is not shown, so this depends on initialization.
  - Veredito: BOUND_INCONCLUSIVE
  - Resposta do ESBMC: `unwinding assertion loop 5`
  - CPython: nenhuma exceção em 400 execuções

### cps_ros2cli_370

Exceção esperada pelo gabarito: `AttributeError`, em `_check_network_config_helper`.

- **Função:** `_check_network_config_helper`
  - Expressão suspeita: `flags = iface.get('flags').lower()`
  - O que o modelo descreveu: iface is a dict from ifcfg.interfaces(). dict.get('flags') returns None when the key is missing. Nothing guards this, so None.lower() raises AttributeError. An interface entry without 'flags' triggers it.
  - Veredito: ESBMC_TIMEOUT
  - Resposta do ESBMC: `ESBMC direto excedeu o tempo limite de 180s.`
  - CPython: unavailable: ESBMC produced no verdict to validate

## O ESBMC não encontrou violação (1)

### cps_ros2cli_1026

Exceção esperada pelo gabarito: `TypeError`, em `InterfaceFlags.__str__`, `NetworkReport.report`.

- **Função:** `InterfaceFlags.__str__`
  - Expressão suspeita: `return self.flags.upper()`
  - O que o modelo descreveu: self.flags is object state with no type restriction. The guard `not self.flags` only filters None, empty and zero values. A truthy non-str value, for example the int 5 or the list ['a'], passes it and reaches `.upper()`, which raises AttributeError. The name 'flags' suggests it could be an int bitmask or a list.
  - Veredito: NOT_CONFIRMED
  - Resposta do ESBMC: `no_violation_found`
  - CPython: nenhuma exceção em 3 execuções
