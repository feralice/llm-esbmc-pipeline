# Prompt para o Codex: terminar o piloto de 08/12

Copiar o texto abaixo da linha no Codex, aberto na pasta `~/mestrado/llm_esbmc`.

---

Você vai terminar um experimento já desenhado e meio rodado. Não mude o desenho. Leia antes:
`CLAUDE.md` (regras do projeto: não fazer commit, não inventar dados, palavras simples) e
`docs/experimentos/piloto_2026-12-08.md` (desenho, regra de leitura escrita antes, resultados até agora).

**Contexto.** Pipeline que acha bugs em Python: uma LLM levanta hipóteses, o ESBMC verifica, o CPython reproduz.
O piloto tem duas partes. Parte 1: comparar variantes de prompt de detecção na amostra
`dataset/bugs_reais/amostra_deteccao.json` (48 bugs com gabarito). Parte 2: comparar dois jeitos de passar o
código ao ESBMC ("motor" e "agente") em 10 bugs do BugsInPy.

**Já feito (não refazer):** em `artifacts/piloto_2026-12-08/deteccao/`, as rodadas base, base_r2, base_r3,
intencao, nomes e resultado_errado estão completas e avaliadas (seção 5 e 6 do documento).

**Passo 1. Terminar a parte 1.** Rode `scripts/piloto_2026-12-08_retomada.sh`. Ele roda, uma de cada vez,
retomando do checkpoint: sem_achado (parou em 45 de 50), chamadores, chamadas, fatias, resultado_errado_r2 e
resultado_errado_r3; depois chama `scripts/piloto_2026-12-08_passagem.sh` (parte 2). Por padrão usa
`claude_cli` com `claude-sonnet-5-5`, o mesmo modelo das rodadas feitas, para a comparação valer. **Não troque o
modelo** (`BACKEND`/`MODEL`) sem a Fernanda decidir: rodadas com outro modelo não se comparam com as de Sonnet.
O código de saída 3 é limite de uso; o script espera 30 min e tenta de novo. Confira o andamento em
`artifacts/piloto_2026-12-08/deteccao/status_retomada.log` e, para cada rodada, conte as chamadas com
`"status": "success"` em `<rodada>/llm_telemetry.json`. Uma rodada só vale se todas as 50 funções tiverem resposta.

**Passo 2. Avaliar cada rodada nova**, sempre com o mesmo comando:

    PYTHONPATH=src .venv/bin/python -W ignore scripts/v2_self_consistency.py artifacts/piloto_2026-12-08/deteccao/<rodada> --sample dataset/bugs_reais/amostra_deteccao.json

Anote bugs na linha (de 48), hipóteses, precisão e tokens (soma de `prompt_tokens` e `completion_tokens` das
chamadas com sucesso). Para A15, avalie também as 3 rodadas juntas (resultado_errado, _r2, _r3).

**Passo 3. Parte 2 (motor × agente).** O motor retoma do checkpoint (`artifacts/piloto_2026-12-08/passagem/motor`,
9 de 10 hipóteses). O braço agente usa o Claude Code com o plugin do ESBMC (`--backend claude`); ele precisa da
cota do Claude. Se faltar cota, pare e registre. Para cada um dos 10 bugs, compare motor e agente: veredito,
confirmação também na versão corrigida (controle), se o corpo da função foi preservado, tokens e tempo.

**Passo 4. Registrar.** Acrescente ao `docs/experimentos/piloto_2026-12-08.md`, seção 6, uma tabela por parte,
no mesmo formato das que já estão lá, e, para cada resultado, "o que isso permite dizer" com a regra escrita
antes: uma variante só ganha se ficar acima de 26 de 48; a faixa de ruído de hoje é 19 a 23 (base) e uma rodada
sozinha não basta. 10 bugs e uma rodada não permitem dizer que um jeito é melhor em geral. Não escreva
conclusões pela Fernanda: descreva o que mediu e o limite de cada número. Diga o que foi o Codex que fez.

**Regras.** Não faça commit. Não apague artefatos. Não invente números: todo número vem de um arquivo que você
abriu. Se algo falhar, escreva o erro no documento e pare.
