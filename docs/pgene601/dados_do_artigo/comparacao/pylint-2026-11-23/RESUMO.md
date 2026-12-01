# pylint como linha de comparação (23/11/2026)

Sem LLM. pylint 4.1.4, Python 3.12.3, commit do repositório em `commit.txt`.
Comando: `python scripts/pgene601_pylint_baseline.py dataset/disciplina_pgene601 pylint_47.json` (e `dataset/bugs_novos_2026-11-17` para os 14 novos).
Regra de acerto, igual à do mypy: há mensagem do pylint na linha do gabarito ou numa linha de `crash_expressions` da versão com bug.
Opções: `import-error` e `no-name-in-module` desligados (equivale ao `--ignore-missing-imports` do mypy). Dois modos: padrão (todas as verificações) e `-E` (só erros).

## Contagem bruta (regra da linha)

| Conjunto | pylint padrão | pylint `-E` | mypy padrão | mypy `--check-untyped-defs` |
|---|---:|---:|---:|---:|
| 47 bugs | 8 | 2 | 2 | 5 |
| 14 novos | 5 | 3 | 2 | 2 |

Ruído: no padrão, média de 78,8 mensagens por arquivo nos 47 (228,4 nos 14 novos); com `-E`, 4,7 (4,6).

## Leitura da mensagem (conferência minha, a autora precisa reler)

Na contagem bruta do modo padrão, vários acertos são mensagens de estilo que caem na linha por acaso
(`no-else-return`, `invalid-name`, `line-too-long`, `consider-using-f-string`, `protected-access`) e que continuam na versão corrigida.
Separando os casos em que a mensagem trata do defeito e desaparece na versão corrigida:

- 47 bugs: 3 (`cps_pythoncan_1293` access-member-before-definition, `cps_pyserial_820` undefined-loop-variable, `cps_udsoncan_198` used-before-assignment). Com `-E`: 2 (1293 e 198).
- 14 novos: 3 (`bn_ddt4all_1722` too-many-function-args, `bn_pyxcp_288` no-value-for-parameter, `bn_pymavlink_1245` no-member em `Popen.close`). Todos também aparecem com `-E`.

Os 5 acertos de estilo nos 47 e os 2 nos 14 novos (`bn_miio_1138`, `bn_venus_458`) não apontam o defeito.
O critério "a mensagem trata do defeito" é julgamento de leitura e não foi validado por outra pessoa.
