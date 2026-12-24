# PRs do ESBMC para abrir depois de 26/12/2026

Decisão de Fernanda em 24/12/2026: não abrir mais PR até lá. Confirmar com ela antes de abrir cada um.

Já aberto: [#13271](https://github.com/esbmc/esbmc/pull/13271) (`**kwargs` no construtor de uma classe mãe que nunca é criada).

Os exemplos abaixo rodam sem erro no Python. Testados em 24/12/2026 no `origin/master` do ESBMC de commit 2955caf703 mais a
correção do #13271, com `--unwind 5`. Antes de cada PR: conferir na versão mais nova, procurar duplicata e escrever o par de testes.

## 1. Alarme falso: método da classe mãe lê um campo criado só na filha

O ESBMC responde `VERIFICATION FAILED` com `uncaught exception: AttributeError`; o certo é `SUCCESSFUL`. Prioridade maior, por ser alarme falso.

```python
class Base(object):
    def half(self, n: int) -> int:
        return n // self.parts

class Child(Base):
    def __init__(self, parts: int) -> None:
        self.parts = parts

c = Child(2)
assert c.half(6) == 3
```

## 2. Recusa: `pop` com valor padrão em um dicionário vazio recebido por um método

O ESBMC para com `ERROR: pop() takes at most 1 argument`. É o que ainda trava o bug `tm_real_13` do BugsInPy.

```python
class A:
    def __init__(self) -> None:
        kwargs = {}
        self._configure(kwargs)

    def _configure(self, options) -> None:
        self.enc = options.pop('encoding', 'utf-8')

a = A()
assert a.enc == 'utf-8'
```
