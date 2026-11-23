# Rascunho de issue (pyathena-dev/PyAthena). NÃO POSTADA

Origem: hipótese `held` do scan de 22/11 (`TypedValueConverter._convert_typed_struct`, entrada concreta indicada pela
revisão da LLM). O que a LLM apontou (`'{a=b, c}'`) era um caso parecido; o defeito abaixo foi achado ao
investigar à mão e reproduzido em CPython 3.13.13 no master `703aaad8` (21/11/2026), com `sqlalchemy`, `boto3`,
`tenacity`, `fsspec` e `pandas` instalados do PyPI.

## O que foi verificado antes de decidir

- Reproduz no master mais recente (checkout atualizado em 22/11).
- A API sem hint (`_to_struct`) já devolve chaves posicionais para linha sem nome, e há teste para isso
  (`tests/pyathena/test_converter.py:73`: `"{Alice, 25}" -> {"0": "Alice", "1": "25"}`). O caminho com hint devolve
  outra coisa para o mesmo valor. É uma inconsistência dentro do próprio projeto.
- O ramo "Unnamed struct" de `_convert_typed_struct` usa a posição quando não há nome
  (`name = field_names[i] if i < len(field_names) else str(i)`), mas o parser preenche `field_names` com o texto do tipo.
- Busca de duplicatas no repositório ("unnamed row", "row type duplicate field", "struct positional",
  "TypeSignatureParser"): só #693 e #694, fechadas e de outra causa. Nenhum PR aberto sobre o tema.

## Limites desta evidência (decidir se vale postar)

- A documentação de `result_set_type_hints` (`docs/usage.md`) só mostra assinaturas **com nomes**. Assinatura sem
  nome não é documentada nem testada com hint. Pode ser considerado uso não suportado.
- Não confirmei que o Athena devolve `row(integer, integer)` sem nomes (por exemplo, em `typeof(ROW(1, 2))`),
  porque não tenho acesso a uma conta AWS. A #694 chama o formato posicional de "pouco comum", não de inválido.
- Impacto: só quem escreve um hint sem nomes. Severidade baixa, mas a perda do campo é silenciosa.

Leitura honesta: reprodutível e inconsistente, mas estreito. Se postar, apresentar como pergunta/pequeno defeito,
sem afirmar que o Athena produz esse formato.

## Título

An unnamed `row(...)` type hint names each field after its type, so equal field types collapse into one key

## Corpo

`TypeSignatureParser.parse` handles a `row`/`struct` argument that has no field name by using the type text as the
field name (`field_names.append(part)` in `pyathena/parser.py`). With a type hint of that form, the typed converter
returns keys named after the types, and fields that share a type overwrite each other:

```python
from pyathena.converter import DefaultTypeConverter, _to_struct

c = DefaultTypeConverter()
_to_struct("{1, 2}")
# {'0': '1', '1': '2'}                      without a hint, positional keys

c.convert("row", "{1, 2}", type_hint="row(integer, integer)")
# {'integer': 2}                            the first field is lost
c.convert("row", "{1, abc}", type_hint="row(integer, varchar)")
# {'integer': 1, 'varchar': 'abc'}          keys are type names, not positions
```

Expected: the same positional keys as the untyped path (with typed values), or a clear error if an unnamed
signature is not supported. `_convert_typed_struct` already falls back to the position when `field_names` has no
entry for the field, but the parser fills `field_names` with the type text, so that branch is not reached.

Version: PyAthena master `703aaad8`, Python 3.13.13.
