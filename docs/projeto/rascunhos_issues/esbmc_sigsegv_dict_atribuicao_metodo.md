# POSTADA em 23/11/2026: https://github.com/esbmc/esbmc/issues/10960

# Rascunho de issue (esbmc/esbmc, label `python`). NÃO POSTADA

Estado: reproduz no binário compilado da branch `fix/python-unpack-untyped-param` (2 commits sobre o master
`e902ad6d39`, que só mudam o desempacotamento em `converter_stmt.cpp`). O backtrace simbolizado passa por
`migrate_type_back` ← `python_list::get_list_element_info` ← `python_dict_handler::handle_dict_subscript_assign` ←
`python_converter::get_var_assign`, que a branch não toca, então é muito provável que seja do master. **Ainda falta
rodar em um build do master sem a branch** para ter certeza. Só postar com o ok da Fernanda.

Buscas de duplicata no esbmc/esbmc (nomes das funções do backtrace e sintomas, issues e PRs): nada igual. Os PRs
recentes sobre atribuição em dict (#9254, #9128, #9138) já foram mesclados e tratam de outros casos.

## Título

[python] SIGSEGV when a method assigns the result of another method call to a dict item

## Corpo

Found by running a program through ESBMC-Python while scanning a real project (boto3 `ResourceFactory`).

```python
class F:
    def go(self, attrs: dict[str, str], s: str) -> None:
        attrs[s] = self.mk(s)

    def mk(self, identifier: str) -> str:
        return "x"


F().go({}, "a")
```

```
$ esbmc repro.py
ESBMC caught SIGSEGV: this is an internal error, not a verification result.
```

Expected: `VERIFICATION SUCCESSFUL`, as CPython runs it without error.

What I checked (all on the same binary):
- The same code with a free function instead of a method does not crash.
- `attrs[s] = "x"` in the method does not crash.
- It still crashes when `mk` is unannotated, and when `go` loops over a `list[str]`.

Version: ESBMC 8.7.0 (commit `________`, clean master), `--unwind 5 --z3` and with no flags.

## Antes de postar

- [ ] Reproduzir em build limpo do master (sem a branch de desempacotamento) e anotar o commit acima.
- [ ] Rodar com `--segfault-handler` e colar só as primeiras linhas do backtrace (a saída completa lista os mapas de memória).
- [ ] Buscar issue e PR iguais no GitHub (a busca por palavras da primeira passada não achou nada, mas ela é limitada).
- [ ] Label `python`.
