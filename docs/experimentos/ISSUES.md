# Issues abertas a partir do pipeline

Gerado por `scripts/mapa_issues.py` em 22/12/2026 13:40. As colunas de origem vêm de `docs/experimentos/issues_origem.csv` (preenchidas à mão); situação, rótulos, datas e PRs vêm do GitHub.

Origem: `CONFIRMED` = o ESBMC confirmou a exceção no programa extraído; `LLM_ONLY` = o ESBMC recusou o programa; `held` = suspeita que o ESBMC não chegou a verificar; `leitura do código` = visto na triagem, fora da suspeita verificada. Todo bug no alvo foi reproduzido no código real antes de abrir a issue.

## Bugs nos projetos analisados

6 issues; origem: leitura do código na triagem 1, held 2, CONFIRMED 1, LLM_ONLY 2; o ESBMC ajudou: não 5, em parte 1.

| Issue | Situação | Rótulos | Aberta | Scan | Origem | ESBMC ajudou | Nota |
|---|---|---|---|---|---|---|---|
| [boto/boto3#4891](https://github.com/boto/boto3/issues/4891) | aberta | bug, p2 | 2026-12-17 | `scan_amazon_codex_2026-12-15/boto3` | leitura do código na triagem | não | O ESBMC confirmou outra coisa na mesma função (KeyError em UnprocessedItems, falso positivo: resposta da API inventada); o bug reportado (itens perdidos quando o envio falha) foi visto ao ler o código. Reabre #2088 (2019), não é novo. |
| [boto/botocore#3915](https://github.com/boto/botocore/issues/3915) | aberta | bug, p3 | 2026-12-18 | `scan_amazon_codex_2026-12-15/botocore` | held | não | Suspeita que o ESBMC não chegou a verificar (_PrefixTrie não apaga a folha); reproduzida no código real. |
| [boto/botocore#3917](https://github.com/boto/botocore/issues/3917) | aberta | bug, p3 | 2026-12-18 | `scan_amazon_codex_2026-12-15/botocore` | CONFIRMED | em parte | O ESBMC confirmou o KeyError em TokenDecoder._path_get no programa extraído; a entrada pública não reproduziu sozinha e a reprodução pela paginate() foi feita à mão com Stubber. Texto da issue reescrito no modelo do botocore em 19/12, citando o ESBMC. |
| [aws/chalice#2220](https://github.com/aws/chalice/issues/2220) | aberta | - | 2026-12-18 | `scan_amazon_claude_2026-12-17/chalice` | LLM_ONLY | não | O ESBMC recusou o programa; confirmado com Stubber no código real (Principal: "*"). |
| [aws/chalice#2222](https://github.com/aws/chalice/issues/2222) | aberta | - | 2026-12-19 | `scan_amazon_codex_2026-12-15/chalice` | LLM_ONLY | não | O ESBMC recusou (Cannot resolve attribute 'args' on Subscript result); reproduzido de ponta a ponta com SSLError real do botocore. O mesmo caso deu a esbmc#12543. |
| [aws/aws-lambda-builders#1004](https://github.com/aws/aws-lambda-builders/issues/1004) | aberta | - | 2026-12-20 | `scan_amazon_codex_2026-12-15/aws-lambda-builders` | held | não | Suspeita que o ESBMC não verificou (open sem encoding="utf-8" em lockfile_closure.py e nodejs_npm/utils.py); reproduzido de ponta a ponta simulando cp1252 do Windows (quebra _link_name, vaza devDependencies e corrompe caminhos acentuados). |

## Bugs no ESBMC (achados ao verificar os programas do pipeline)

53 issues: aberta 1, corrigida 51, fechada (not_planned) 1.

| Issue | Título | Situação | Aberta | Fechada | PRs que corrigiram | Nota |
|---|---|---|---|---|---|---|
| [#12543](https://github.com/esbmc/esbmc/issues/12543) | [python] Wrong verdict: reading Exception(...).args reports an uncaught AttributeError | aberta | 2026-12-19 | - | - | Alarme falso ao ler Exception(...).args; testado no 8.8 e no master do dia (9333e84). PR #12571 (adilanwar2399) mergeado em 19/12. |
| [#12383](https://github.com/esbmc/esbmc/issues/12383) | [python] SIGSEGV passing an Optional[Cls] argument to a function defined before Cls (follow-up to #8510) | corrigida | 2026-12-17 | 2026-12-19 | #12465 (2026-12-18) |  |
| [#12382](https://github.com/esbmc/esbmc/issues/12382) | [python] An attribute assignment from an attribute in a class body (f.__doc__ = A.f.__doc__) aborts with json type_error.302 | corrigida | 2026-12-17 | 2026-12-19 | #12459 (2026-12-18) | Resolvido pelo PR #12459 (19/12); conferido no master 9333e84 e fechado com o ok de Fernanda. |
| [#12359](https://github.com/esbmc/esbmc/issues/12359) | [python] Assigning {} to an Optional[dict] variable aborts with bad optional access | corrigida | 2026-12-17 | 2026-12-18 | #12422 (2026-12-18) |  |
| [#12358](https://github.com/esbmc/esbmc/issues/12358) | [python] An instance returned by dict.get is treated as falsy: the assert in the branch is lost | corrigida | 2026-12-17 | 2026-12-19 | #12488 (2026-12-19) |  |
| [#12357](https://github.com/esbmc/esbmc/issues/12357) | [python] Subscripting the nested dict an instance method returns aborts with irep2_cast_error (follow-up to #10205) | corrigida | 2026-12-17 | 2026-12-19 | #12489 (2026-12-19) |  |
| [#12356](https://github.com/esbmc/esbmc/issues/12356) | [python] dict.get without a default on a dict of class instances, key missing, crashes with SIGSEGV | corrigida | 2026-12-17 | 2026-12-19 | #12467 (2026-12-18) |  |
| [#12355](https://github.com/esbmc/esbmc/issues/12355) | [python] Truth-testing an Optional or an instance read from a dict reaches the solver unconverted (Z3 sort mismatch, Bitwuzla SIGSEGV) | corrigida | 2026-12-17 | 2026-12-19 | #12488 (2026-12-19) |  |
| [#12349](https://github.com/esbmc/esbmc/issues/12349) | [python] A float list index or slice bound is accepted: the TypeError is lost | corrigida | 2026-12-17 | 2026-12-18 | #12403 (2026-12-18) |  |
| [#12348](https://github.com/esbmc/esbmc/issues/12348) | [python] Slicing a list with an Optional[int] bound aborts with an int/ptr typecast | corrigida | 2026-12-17 | 2026-12-19 | #12466 (2026-12-18) |  |
| [#11247](https://github.com/esbmc/esbmc/issues/11247) | [python] Unpacking a non-literal value in a class body is rejected | corrigida | 2026-11-29 | 2026-11-30 | #11251 (2026-11-30) |  |
| [#10960](https://github.com/esbmc/esbmc/issues/10960) | [python] SIGSEGV when a method assigns the result of another method call to a dict item | corrigida | 2026-11-23 | 2026-11-30 | #11248 (2026-11-30) |  |
| [#10833](https://github.com/esbmc/esbmc/issues/10833) | [python] Support datetime.replace(tzinfo=None) | corrigida | 2026-11-18 | 2026-11-18 | #10842 (2026-11-18) |  |
| [#10817](https://github.com/esbmc/esbmc/issues/10817) | [python] SIGSEGV on .pop() of a method call returning list[list[str]] with --unwind | corrigida | 2026-11-17 | 2026-11-18 | #10824 (2026-11-17), #10829 (2026-11-17) |  |
| [#10792](https://github.com/esbmc/esbmc/issues/10792) | [python] An instance of A or B passed to a function and read through an attribute is refused | corrigida | 2026-11-16 | 2026-12-13 | #11949 (2026-12-12), #11964 (2026-12-12) |  |
| [#10791](https://github.com/esbmc/esbmc/issues/10791) | [python] A false TypeError when a dict is rebound to a dict with a different nested shape | corrigida | 2026-11-16 | 2026-11-18 | #10836 (2026-11-18) |  |
| [#10208](https://github.com/esbmc/esbmc/issues/10208) | [python] `bytes(buf)` with `buf` a list held in a variable has the wrong length | corrigida | 2026-11-09 | 2026-11-12 | #10216 (2026-11-10), #10277 (2026-11-11), #10363 (2026-11-11) |  |
| [#10207](https://github.com/esbmc/esbmc/issues/10207) | [python] Support `bytearray` | corrigida | 2026-11-09 | 2026-12-21 | #12658 (2026-12-21) |  |
| [#10206](https://github.com/esbmc/esbmc/issues/10206) | [python] `d[0] == b"P"` on possibly empty bytes generates no VCC: the IndexError is lost | corrigida | 2026-11-09 | 2026-11-10 | #10210 (2026-11-10), #10212 (2026-11-10) |  |
| [#10205](https://github.com/esbmc/esbmc/issues/10205) | [python] A staticmethod returning a nested dict, iterated with `.items()` and read with `.get()`, aborts with irep2_cast_error | corrigida | 2026-11-09 | 2026-11-10 | #10215 (2026-11-10) |  |
| [#10204](https://github.com/esbmc/esbmc/issues/10204) | [python] A float variable passed to an unannotated method parameter through `self` crashes (SIGSEGV) | corrigida | 2026-11-09 | 2026-11-10 | #10213 (2026-11-10) |  |
| [#9954](https://github.com/esbmc/esbmc/issues/9954) | [python] An `Optional[tuple]` with a `bool` and a wider member, set on one branch, still crashes the encoder | corrigida | 2026-11-05 | 2026-11-07 | #10020 (2026-11-06) |  |
| [#9953](https://github.com/esbmc/esbmc/issues/9953) | [python] `len`, `for` and unpacking of an `Optional[tuple]` set on one branch are wrong after #9863 | corrigida | 2026-11-05 | 2026-11-06 | #10000 (2026-11-06) |  |
| [#9843](https://github.com/esbmc/esbmc/issues/9843) | [python] Comparing an element of an `Optional[tuple]` set on one branch aborts the solver | corrigida | 2026-11-04 | 2026-11-05 | #9862 (2026-11-04), #9863 (2026-11-04) |  |
| [#9842](https://github.com/esbmc/esbmc/issues/9842) | [python] `str %` with a precision (`%.1f`) is refused for a non-constant operand | corrigida | 2026-11-04 | 2026-11-04 | #9850 (2026-11-04) |  |
| [#9841](https://github.com/esbmc/esbmc/issues/9841) | [python] Float arithmetic on an unannotated method parameter called through `self` crashes (SIGSEGV) | corrigida | 2026-11-04 | 2026-11-04 | #9860 (2026-11-04) |  |
| [#9840](https://github.com/esbmc/esbmc/issues/9840) | [python] A lambda written inside a method does not bind its own parameter | corrigida | 2026-11-04 | 2026-11-04 | #9851 (2026-11-04) |  |
| [#9839](https://github.com/esbmc/esbmc/issues/9839) | [python] Tuple subscript on an attribute whose class defines `__getitem__` crashes the SMT encoder | corrigida | 2026-11-04 | 2026-11-06 | #9861 (2026-11-04) |  |
| [#9838](https://github.com/esbmc/esbmc/issues/9838) | [python] Missing attribute as an `or`/`and` operand aborts in an `if` and is lost in an assignment | corrigida | 2026-11-04 | 2026-11-05 | #9866 (2026-11-04) |  |
| [#9837](https://github.com/esbmc/esbmc/issues/9837) | [python] `d[k].append(x)` on a list stored into an empty dict stops conversion | corrigida | 2026-11-04 | 2026-11-07 | #9864 (2026-11-04) |  |
| [#9836](https://github.com/esbmc/esbmc/issues/9836) | [python] An attribute set on one instance is treated as present on every instance of the class | corrigida | 2026-11-04 | 2026-11-05 | #9872 (2026-11-04) |  |
| [#9835](https://github.com/esbmc/esbmc/issues/9835) | [python] `len()` of an instance without `__len__` does not raise TypeError | corrigida | 2026-11-04 | 2026-11-05 | #9846 (2026-11-04) |  |
| [#9093](https://github.com/esbmc/esbmc/issues/9093) | [python] `defaultdict(dict)` raises a spurious KeyError (`dict` as a value is not modelled) | corrigida | 2026-10-23 | 2026-10-24 | #9128 (2026-10-24) |  |
| [#9092](https://github.com/esbmc/esbmc/issues/9092) | [python] An exception raised in an `if`/`while` condition is lost, or aborts the encoder | corrigida | 2026-10-23 | 2026-10-24 | #9113 (2026-10-23) |  |
| [#9091](https://github.com/esbmc/esbmc/issues/9091) | [python] Counterexample does not show the value of a nondet_str() | fechada (not_planned) | 2026-10-23 | 2026-10-23 | - |  |
| [#9090](https://github.com/esbmc/esbmc/issues/9090) | [python] `Optional[str]` assigned `nondet_str()` on one path: `is not None` folds to true | corrigida | 2026-10-23 | 2026-10-24 | #9115 (2026-10-23) |  |
| [#9089](https://github.com/esbmc/esbmc/issues/9089) | [python] Unpacking a `tuple[str, str]` return with a nondet_str() aborts (Incompatible struct in cast-to-struct) | corrigida | 2026-10-23 | 2026-10-25 | #9139 (2026-10-24) |  |
| [#9088](https://github.com/esbmc/esbmc/issues/9088) | [python] `list + tuple` does not raise TypeError | corrigida | 2026-10-23 | 2026-10-23 | #9097 (2026-10-23), #9103 (2026-10-23) |  |
| [#9087](https://github.com/esbmc/esbmc/issues/9087) | [python] Indexing a `Sequence[str]` parameter out of range is not checked | corrigida | 2026-10-23 | 2026-10-24 | #9112 (2026-10-23) |  |
| [#9086](https://github.com/esbmc/esbmc/issues/9086) | [python] `int(None)` does not raise TypeError | corrigida | 2026-10-23 | 2026-10-23 | #9099 (2026-10-23), #9100 (2026-10-23) |  |
| [#9085](https://github.com/esbmc/esbmc/issues/9085) | [python] `isinstance(x, str)` on an `Optional[str]` parameter that may be None is always true | corrigida | 2026-10-23 | 2026-10-24 | #9115 (2026-10-23) |  |
| [#9084](https://github.com/esbmc/esbmc/issues/9084) | [python] An exception raised inside `str(f())` is lost | corrigida | 2026-10-23 | 2026-10-23 | #9109 (2026-10-23), #10414 (2026-11-12) |  |
| [#9083](https://github.com/esbmc/esbmc/issues/9083) | [python] `chr()` of a surrogate code point is reported as an error (false positive) | corrigida | 2026-10-23 | 2026-10-24 | #9121 (2026-10-24) |  |
| [#9082](https://github.com/esbmc/esbmc/issues/9082) | [python] Method call on the result of `dict.pop` is refused (class is not known) | corrigida | 2026-10-23 | 2026-10-25 | #9138 (2026-10-24) |  |
| [#9081](https://github.com/esbmc/esbmc/issues/9081) | [python] `dict[str, Optional[dict[str, str]]]` attribute aborts the solver (Z3 sort error, Bitwuzla SIGSEGV) | corrigida | 2026-10-23 | 2026-10-25 | #9152 (2026-10-24), #9154 (2026-10-24) |  |
| [#9080](https://github.com/esbmc/esbmc/issues/9080) | [python] An exception raised in `try ... else:` is caught by the same try's `except` | corrigida | 2026-10-23 | 2026-10-23 | #9102 (2026-10-23) |  |
| [#9079](https://github.com/esbmc/esbmc/issues/9079) | [python] `x in s` with `s: Optional[str]` equal to None does not raise TypeError | corrigida | 2026-10-23 | 2026-10-24 | #9101 (2026-10-23) |  |
| [#9078](https://github.com/esbmc/esbmc/issues/9078) | [python] Attribute read on an Optional attribute that may be None is proved safe | corrigida | 2026-10-23 | 2026-10-24 | #9120 (2026-10-24) |  |
| [#9077](https://github.com/esbmc/esbmc/issues/9077) | [python] `np.array(data).shape[1]` on a 2-D list parameter is treated as 1-D | corrigida | 2026-10-23 | 2026-10-25 | #9141 (2026-10-24) |  |
| [#9076](https://github.com/esbmc/esbmc/issues/9076) | [python] A function returning a bytes literal is refused (cannot determine the length of a `-> bytes` return value) | corrigida | 2026-10-23 | 2026-10-24 | #9116 (2026-10-23) |  |
| [#9075](https://github.com/esbmc/esbmc/issues/9075) | [python] `self.__class__.__name__` is refused (Cannot resolve nested attribute) | corrigida | 2026-10-23 | 2026-10-25 | #9173 (2026-10-24), #10752 (2026-11-14) |  |
| [#9074](https://github.com/esbmc/esbmc/issues/9074) | [python] `**kwargs` in `__init__` still refused after #9002 | corrigida | 2026-10-23 | 2026-11-18 | #9317 (2026-10-27), #10832 (2026-11-17) |  |
| [#9073](https://github.com/esbmc/esbmc/issues/9073) | [python] `*args` stored in an attribute in `__init__` fails type inference | corrigida | 2026-10-23 | 2026-10-28 | #9304 (2026-10-27) |  |
