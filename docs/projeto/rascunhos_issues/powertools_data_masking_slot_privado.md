# Rascunho de issue (aws-powertools/powertools-lambda-python). NÃO POSTADA

Origem: scan de 23/11/2026, hipótese retida com entrada concreta (`_object_attributes`, `data_masking/base.py`).
Reproduzido à mão no checkout `be21802` (20/11/2026), Python 3.13.13, com `typing-extensions`, `jmespath` e `jsonpath-ng`.

## O que foi verificado

- Reproduz pelo uso público (`DataMasking.erase`), não só pela função privada.
- Busca de duplicata (issues e PRs, abertos e fechados, quatro termos): nada igual; só a #8780 (manutenção geral do
  utilitário), fechada.
- Repositório ativo, não arquivado.
- A função diz no docstring que devolve os atributos "de `__dict__` e `__slots__`".

## Limites (por isso não postei)

- Caso estreito: só objetos cujo `__slots__` tem nome com dois sublinhados no começo (`__segredo`). Não achei caso de
  uso real nem teste do projeto com isso.
- Não há vazamento: o atributo some da saída, não aparece sem máscara. O efeito é perda do campo, não exposição.
- O maintainer pode considerar que atributo privado não precisa aparecer. Ainda assim fica inconsistente com objetos
  que usam `__dict__`, cujos atributos privados aparecem com o nome mudado (`_C__x`).

## Título

Data masking drops attributes stored in name-mangled `__slots__` entries

## Corpo

`_object_attributes` reads `__slots__` names as written, but Python stores a slot named `__x` under the mangled name
`_C__x`, so `hasattr(data, "__x")` is false and the attribute is skipped. Objects that keep the same attribute in
`__dict__` are not affected, because `vars(data)` already holds the mangled name.

```python
from aws_lambda_powertools.utilities.data_masking.base import DataMasking


class Public:
    __slots__ = ("secret", "name")
    def __init__(self): self.secret, self.name = "s3cr3t", "n"


class Private:
    __slots__ = ("__secret", "name")
    def __init__(self): self.__secret, self.name = "s3cr3t", "n"


DataMasking().erase(Public(), fields=["name"])   # {'secret': 's3cr3t', 'name': '*****'}
DataMasking().erase(Private(), fields=["name"])  # {'name': '*****'}    the private slot is gone
```

Expected: the private slot is kept like the others, under its mangled name (`_Private__secret`), or documented as
skipped.

Version: master `be21802`, Python 3.13.13.
