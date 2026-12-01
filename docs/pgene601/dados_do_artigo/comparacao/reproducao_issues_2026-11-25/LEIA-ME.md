# Reprodução manual das issues no ESBMC (24 e 25/11/2026)

Harness escrito à mão, sem LLM. Cada arquivo isola a função da issue com a entrada sem restrição (exceção) ou com um `assert` tirado do texto da issue (assert).
Comando: `~/esbmc-master/esbmc.sh --unwind 20 --multi-property ARQUIVO.py` (o wrapper já passa `--no-pointer-check --no-align-check`). Binário: `~/esbmc-master/build/src/esbmc/esbmc`, que se identifica como 8.7.0; compilado em 23/11 às 11:02, versão exata a conferir.

| Arquivo | Issue | Resultado | Tipo |
|---|---|---|---|
| gluonts.py | gluonts #3343 | ZeroDivisionError | exceção |
| statsforecast.py | statsforecast #1221 | ZeroDivisionError | exceção |
| pymodbus.py | pymodbus #3085 | IndexError | exceção |
| donkey_float.py, donkey_float_zero.py, donkey_int.py | DonkeyCar #1257 | ZeroDivisionError | exceção |
| pythoncan2140.py | python-can #2140 | assert falha | assert |
| pythoncan2141.py | python-can #2141 | assert falha | assert |
| prettytable.py | prettytable #552 | assert falha | assert |
| gps.py | GPS #132 | assert falha | assert |
| paho.py | paho #979 | assert falha | assert |
| simglucose.py | simglucose #101 | assert falha | assert |
| canopen691.py | canopen #691 | assert falha (unwind 20) | assert |
| botocore_real.py | botocore #3884 | assert falha | assert |
| cantools.py | cantools #893 | Unsupported: dict com chave sem tipo | não reproduziu |
| canopen692.py | canopen #692 | AttributeError: sem strftime | não reproduziu |
| botocore.py | botocore #3884 (versão antiga, circular) | não usar | descartado |

CARLA #10328: geometria com servidor, fora do alcance. Não há harness.
Com unwind 5, alguns acusam só "unwinding assertion" de `strlen`; usar `--unwind 20`.
