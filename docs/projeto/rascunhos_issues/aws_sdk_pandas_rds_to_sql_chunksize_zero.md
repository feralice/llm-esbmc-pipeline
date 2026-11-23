# Rascunho de issue (aws/aws-sdk-pandas). NÃO POSTADA

Origem: scan de 23/11/2026, `CONFIRMED` plausível em `awswrangler/_utils.py::chunkify`. Reproduzido pela API pública
(`wr.data_api.rds.to_sql`, com uma conexão simulada com `MagicMock`) no checkout `4883154` (18/11/2026), Python 3.13.13.

## Verificado

- Reproduz: `chunksize=0` leva a `ZeroDivisionError: float division by zero` dentro de `chunkify`.
- O docstring só diz "Number of rows which are inserted with each SQL query. Defaults to inserting 200 rows per query".
  O projeto não valida `chunksize` aí (só `s3/_read_text.py` levanta `InvalidArgument` para outro caso).
- Comparação: `pandas.DataFrame.to_sql(chunksize=0)` levanta `ValueError("chunksize argument should be non-zero")`.
- Duplicata (4 buscas, abertas e fechadas): nenhuma.
- Mesmo tipo do gluonts #3343 (zero em parâmetro que deve ser positivo), que recebeu dois PRs.

## Limites (por isso não postei)

- `chunksize=0` não é um valor que alguém use de propósito. É melhoria de mensagem de erro, não perda de dados.
- Outros chamadores de `chunkify` passam constantes (`max_length=1_000`, `100`, `25`) ou `ensure_worker_or_thread_count`;
  só o `to_sql` do RDS Data API leva um valor do usuário.

## Título

`wr.data_api.rds.to_sql` raises `ZeroDivisionError` for `chunksize=0` instead of a clear error

## Corpo

`chunksize` is passed to `_utils.chunkify(parameter_sets, max_length=chunksize)`, which computes
`ceil(len(lst) / max_length)`. With `chunksize=0` this fails with an unhelpful `ZeroDivisionError`.

```python
from unittest.mock import MagicMock

import pandas as pd
import awswrangler as wr

df = pd.DataFrame({"a": [1, 2, 3]})
wr.data_api.rds.to_sql(df, MagicMock(), table="t", database="d", mode="append", chunksize=0)
# ZeroDivisionError: float division by zero
```

Expected: a clear error such as `wr.exceptions.InvalidArgumentValue("chunksize must be a positive integer")`
(`pandas.DataFrame.to_sql` raises `ValueError("chunksize argument should be non-zero")` in the same case).

Version: master `4883154`, Python 3.13.13.
