"""Argument declarations and validation for the public CLI."""

from __future__ import annotations

import argparse
import shlex
from pathlib import Path

from .verify.healing import HEAL_MODES

REPO_ROOT = Path(__file__).resolve().parents[2]

def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("deve ser um inteiro maior ou igual a 1")
    return parsed

def _review_score(value: str) -> float:
    parsed = float(value)
    if not 0 <= parsed <= 10:
        raise argparse.ArgumentTypeError("deve estar entre 0 e 10")
    return parsed

class _CommandWords(argparse.Action):
    """argparse reads a word starting with ``-`` as an option, so flags for ESBMC arrive quoted in one word."""

    def __call__(self, parser, namespace, values, option_string=None):
        if len(values) == 1 and not Path(values[0]).exists():
            values = shlex.split(values[0])
        setattr(namespace, self.dest, values)

# Option values a profile sets; an option the user passed explicitly keeps the user's value.
PROFILES: dict[str, dict] = {
    "rapido": {"heal_triage": True, "heal_rounds": 1, "workers": 4},
    "padrao": {},
    "medicao": {"auto_lessons": False, "operational_retries": 2, "workers": 1},
    "congelado": {"claude_isolated": True, "auto_lessons": False, "operational_retries": 2,
                  "workers": 1, "heal": "error+kb", "require_fresh_esbmc": True,
                  "kb_content_cache": True, "evaluate_by_function": True},
    # Everything that helps a scan find and filter bugs, on at once (15-17/12/2026): for scans and the extension.
    # Experiments of the qualification keep one switch at a time (B20) and do not use it.
    "completo": {"ladder": True, "real_callee_check": True, "public_entry_check": True, "scan_value_held": True,
                 "codex_lean": True, "max_hypotheses_per_function": 2, "scan_dedupe": True, "scan_prefilter": True,
                 "operational_retries": 2, "none_check": True, "cpython_fallback": True,
                 "stop_repeated_repair": True, "esbmc_budget": 420},
}


class _ProfileParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._explicit_options: set[str] = set()

    def parse_args(self, args=None, namespace=None):
        self._explicit_options = set()
        parsed = super().parse_args(args, namespace)
        for dest, value in PROFILES.get(parsed.profile or "padrao", {}).items():
            if dest not in self._explicit_options:
                setattr(parsed, dest, value)
        return parsed

    def _get_values(self, action, arg_strings):
        if action.option_strings:
            self._explicit_options.add(action.dest)
        return super()._get_values(action, arg_strings)


def build_parser() -> argparse.ArgumentParser:
    parser = _ProfileParser(
        description="Pipeline LLM + AST + ESBMC para análise de bugs em Python.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.set_defaults(require_fresh_esbmc=False)
    parser.add_argument("--kb-content-cache", action=argparse.BooleanOptionalAction, default=False,
                        help="Renova o índice da base de conhecimento quando o conteúdo muda.")
    parser.add_argument("--evaluate-by-function", action=argparse.BooleanOptionalAction, default=False,
                        help="Acrescenta avaliação por função e exceção, sem alterar as métricas anteriores.")
    parser.add_argument(
        "--profile",
        choices=sorted(PROFILES),
        default=None,
        help="Conjunto de opções: rapido (reparo com teto de 1 rodada e triagem), padrao (nada muda) ou medicao "
             "(lições automáticas desligadas e retentativa operacional), ou congelado (experimento isolado com ESBMC atualizado), ou completo (scan: escada, marca de stub, entrada pública, "
             "resultado errado, economia, Codex enxuto, pré-filtro e dedupe juntos). Flags explícitas vencem o perfil.",
    )
    parser.add_argument(
        "--mode",
        choices=["hybrid", "benchmark", "scan"],
        default="benchmark",
        help="Modo de execução. (padrão: benchmark)",
    )
    parser.add_argument(
        "--input", "-i",
        nargs="+",
        required=True,
        metavar="CAMINHO",
        help=(
            "Arquivo(s) Python ou diretório. Diretórios são lidos recursivamente. "
            "No modo scan, uma pasta de repositório, um arquivo .py ou arquivo.py::função."
        ),
    )
    parser.add_argument(
        "--output-dir", "-o",
        default=None,
        metavar="DIR",
        help="Diretório de saída para relatórios e artefatos.",
    )
    parser.add_argument(
        "--model",
        default=None,
        metavar="MODELO",
        help=(
            "Modelo LLM a usar. "
            "Valores: 'gpt', 'claude', 'deepseek' ou nome completo como "
            "'gpt-5.5', 'claude-opus-4-8', 'deepseek-r1:7b'. "
            "(padrão: gpt-5.5)"
        ),
    )
    parser.add_argument(
        "--backend",
        choices=["openai", "anthropic", "ollama", "google", "codex", "claude_cli", "agy_cli", "openai_compat"],
        default=None,
        help="Backend LLM. Inferido automaticamente do --model se omitido. Use 'openai_compat' com --base-url "
             "para vLLM, LM Studio, llama.cpp, OpenRouter, Groq ou qualquer API compatível com OpenAI.",
    )
    parser.add_argument(
        "--synth-backend",
        choices=["openai", "ollama", "google", "codex", "claude_cli", "anthropic", "openai_compat"],
        default=None,
        help=(
            "Backend só para a síntese de harness no modo V2 (padrão: mesmo de --backend). "
            "'google' usa a API compatível do Gemini; 'openai_compat' usa --base-url / LLM_BASE_URL; "
            "'codex' chama o `codex exec` local via assinatura já paga, em vez da API "
            "OpenAI cobrada por token; 'claude_cli' chama `claude -p` local via assinatura Claude já paga, sem precisar de "
            "OPENAI_API_KEY/GEMINI_API_KEY."
        ),
    )
    parser.add_argument(
        "--synth-model",
        default=None,
        metavar="MODELO",
        help="Modelo só para a síntese de harness no modo V2 (padrão: mesmo de --model).",
    )
    parser.add_argument(
        "--bound",
        type=_positive_int,
        default=20,
        help="Bound de unwinding para o ESBMC (teto do --max-k-step incremental). (padrão: 20)",
    )
    parser.add_argument(
        "--timeout",
        type=_positive_int,
        default=60,
        help="Timeout em segundos para cada chamada ao ESBMC. (padrão: 60)",
    )
    parser.add_argument(
        "--llm-timeout",
        type=_positive_int,
        default=300,
        help="Timeout em segundos para chamadas à API da LLM. (padrão: 300)",
    )
    parser.add_argument(
        "--esbmc-command",
        nargs="+",
        action=_CommandWords,
        default=None,
        metavar="CMD",
        help="Comando ESBMC customizado; flags vão entre aspas, ex: --esbmc-command \"esbmc --python python3\"",
    )
    parser.add_argument(
        "--anthropic-api-key",
        default=None,
    )
    parser.add_argument(
        "--openai-api-key",
        default=None,
    )
    parser.add_argument(
        "--google-api-key",
        default=None,
    )
    parser.add_argument(
        "--ollama-base-url",
        default=None,
        help="URL base do Ollama (padrão: OLLAMA_BASE_URL ou http://localhost:11434/v1).",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="URL base OpenAI-compatível para --backend openai_compat (ex.: http://localhost:1234/v1, "
             "http://localhost:8000/v1, https://openrouter.ai/api/v1). Padrão: variável LLM_BASE_URL.",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="Chave de API para --backend openai_compat (padrão: variável LLM_API_KEY; opcional em servidores locais).",
    )
    parser.add_argument(
        "--report",
        default=None,
        metavar="CAMINHO",
        help=(
            "Caminho do relatório JSON de saída. "
        ),
    )
    parser.add_argument(
        "--ground-truth",
        default=None,
        metavar="CAMINHO",
        help=(
            "Ground truth para comparação (obrigatório no modo benchmark). "
            "Informe dataset/bugs_reais/ground_truths.json; "
            "ele é lido somente depois das chamadas às LLMs e ao ESBMC."
        ),
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help=(
            "Retomar unidades concluídas no --output-dir; exige a mesma "
            "configuração de modelo, prompt, bound e timeout."
        ),
    )
    parser.add_argument(
        "--agent-fallback",
        action="store_true",
        help="Motor verify: quando o harness determinístico não chega a um veredito do ESBMC, tenta o "
             "agente (Claude Code + plugin ESBMC, assinatura do Claude Code); o resultado é refeito pelo pipeline.",
    )
    parser.add_argument(
        "--agent-backend", default="claude", choices=["claude", "openai", "google", "ollama", "openai_compat", "claude_cli", "codex", "anthropic"],
        help="Agente do nível 2: 'claude' é o Claude Code com o plugin ESBMC; os outros fazem o mesmo ciclo por API "
             "(qualquer pessoa reproduz sem assinatura do Claude; 'ollama' e 'openai_compat' rodam modelos locais ou SLMs).",
    )
    parser.add_argument("--agent-model", default=None, help="Modelo do agente (padrão: o do Claude Code, ou gpt-4o-mini).")
    parser.add_argument("--agent-timeout", type=int, default=900, help="Segundos por sessão do agente (padrão: 900).")
    parser.add_argument(
        "--verification-sources-strict",
        action="store_true",
        help="Motor verify: pula a hipótese sem arquivo em --verification-sources em vez de usar o recorte.",
    )
    parser.add_argument(
        "--spec-strategy",
        choices=["repair", "resample"],
        default="repair",
        help="Motor verify: 'repair' mostra o erro anterior à LLM; 'resample' faz amostras independentes "
             "com o mesmo orçamento (linha de base do reparo).",
    )
    parser.add_argument(
        "--no-capability-probes",
        dest="capability_probes",
        action="store_false",
        help="Motor verify: não roda as sondas de capacidade do ESBMC; todas as regras de reescrita "
             "ficam ligadas (para reproduzir uma rodada congelada).",
    )
    parser.add_argument(
        "--capability-cache",
        default="artifacts/esbmc_capabilities",
        metavar="DIR",
        help="Motor verify: cache das sondas, uma entrada por binário, flags e versão do ESBMC.",
    )
    parser.add_argument(
        "--heal",
        choices=list(HEAL_MODES),
        default="error+kb",
        help="Motor verify: self-healing quando o ESBMC não chega a veredito (ligado por padrão; 'none' desliga); "
             "'error' devolve a mensagem do ESBMC "
             "ao LLM, 'error+kb' também o README e os testes de regressão do checkout do ESBMC",
    )
    parser.add_argument("--heal-rounds", type=int, default=3, help="Rodadas de self-healing por hipótese")
    parser.add_argument("--heal-triage", action="store_true",
                        help="Não pede reparo para hipóteses que o ESBMC recusou como UNSUPPORTED (economiza chamadas; "
                             "pode perder confirmações que só apareceriam depois do reparo).")
    parser.add_argument("--codex-lean", action="store_true",
                        help="Backend codex: chama o codex exec sem as instruções de agente do Codex, sem skills, "
                             "ferramentas nem AGENTS.md, numa pasta vazia (medido em 15/12: o contexto fixo cai de "
                             "~15 mil para ~6,3 mil tokens por chamada). Muda a entrada do LLM: rodadas sem a flag não "
                             "são comparáveis. Ignorada pelos outros backends.")
    parser.add_argument("--claude-isolated", action=argparse.BooleanOptionalAction, default=False,
                        help="Backend claude_cli: envia o prompt do pipeline como prompt de sistema, sem ferramentas, "
                             "skills nem servidores MCP, numa pasta vazia (CLAUDE.md do projeto não é lido; o global e hooks "
                             "podem ser). Muda a entrada do LLM: rodadas sem a flag não são "
                             "comparáveis. Ignorada pelos outros backends.")
    parser.add_argument("--claude-effort", default="", choices=["", "low", "medium", "high", "xhigh", "max"],
                        help="Backend claude_cli: esforço de raciocínio da detecção (vazio usa o padrão do Claude Code). "
                             "Muda a resposta do LLM e fica gravado na configuração da rodada.")
    parser.add_argument("--operational-retries", type=int, default=0, metavar="N",
                        help="Falha operacional (timeout, resposta vazia): tenta de novo até N vezes com espera fixa "
                             "(2 s, 4 s, ...). 0 desliga. Cota esgotada nunca é retentada: a rodada para e retoma.")
    parser.add_argument("--operational-shrink-context", action="store_true",
                        help="Com --operational-retries: se o prompt estourar o contexto, corta o meio dele pela "
                             "metade e tenta de novo. Marca o caso como reduzido na telemetria.")
    parser.add_argument("--workers", type=int, default=1, metavar="N",
                        help="Hipóteses verificadas em paralelo (threads); 1 é o comportamento sequencial.")
    parser.add_argument(
        "--no-auto-lessons",
        dest="auto_lessons",
        action="store_false",
        help="Motor verify e agente do scan: desliga a coleta automática de candidatos de lição em quarentena.",
    )
    parser.add_argument(
        "--spec-context",
        choices=["none", "callers"],
        default="callers",
        help="Motor verify: 'callers' mostra ao LLM do spec as chamadas da função e os fatos de uso das entradas, "
             "e rejeita tipo contrariado pelo uso; 'none' é o pedido de antes (linha de base).",
    )
    parser.add_argument(
        "--no-guards-for-public",
        dest="guards_for_public",
        action="store_false",
        help="Motor verify (ideia B6): em função pública, não usa as guardas dos chamadores como suposição "
             "(só vale com --spec-context callers). Padrão: usa, como nas rodadas anteriores.",
    )
    parser.add_argument(
        "--ladder",
        action="store_true",
        help="Motor verify (ideias B3 e B12): se o ESBMC ainda recusa o programa depois dos reparos, ou estoura o "
             "tempo, tenta o nível A (funções chamadas viram stub) e depois o B (recorte até a suspeita). "
             "'Seguro' depois de simplificar vale só SIMPLIFIED_INCONCLUSIVE. Padrão: desligado.",
    )
    parser.add_argument(
        "--real-callee-check",
        action="store_true",
        help="Motor verify (ideia B4): um CONFIRMED cuja expressão suspeita usa o resultado de uma chamada que o "
             "harness trocou por stub vira DEPENDS_ON_LIBRARY e ganha o campo real_callee no JSON. Checagem "
             "estática: não roda a função real. Padrão: desligado.",
    )
    parser.add_argument(
        "--esbmc-budget",
        type=int,
        default=0,
        metavar="SEGUNDOS",
        help="Teto de tempo de ESBMC por programa, somando todas as novas tentativas (laços maiores, outros "
             "solvers, tempo estendido, laços menores). Ao estourar, o caso fica como ESBMC_TIMEOUT. 0 desliga.",
    )
    parser.add_argument(
        "--stop-repeated-repair",
        action="store_true",
        help="Motor verify (economia): se o reparo devolve a mesma especificação e o ESBMC repete a mesma recusa, "
             "para de reparar (segue para a escada, se ligada). Nos scans da AWS (15-17/12) evitaria 41 de 281 "
             "chamadas de síntese, cerca de 14%% dos tokens. Padrão: desligado.",
    )
    parser.add_argument(
        "--none-check",
        action="store_true",
        help="Motor verify (ideia B28, forma de marcar): um CONFIRMED cujo operando que era None é uma entrada que o "
             "harness pôs como None sem sinal no código de que ela pode ser None vira INVENTED_NONE, uma pista, e "
             "ganha o campo none_origin no JSON. O mesmo para um KeyError numa dict de entrada que o código nunca "
             "trata como sem a chave (INVENTED_KEY). Checagem estática. Padrão: desligado.",
    )
    parser.add_argument(
        "--verify-with", choices=("esbmc", "cpython"), default="esbmc",
        help="esbmc (padrão): ESBMC e depois reexecução no CPython. cpython: nunca chama o ESBMC; o mesmo tipo de programa de "
             "teste roda só no CPython confinado, com entradas sistemáticas e aleatórias, e o self-healing fica desligado "
             "(braço LLM + execução). Só exceções; não vale no modo scan.",
    )
    parser.add_argument(
        "--cpython-fallback",
        action="store_true",
        help="Motor verify (ideia B30): quando o ESBMC recusa ou não decide o programa montado, reexecuta o programa "
             "no CPython confinado (sem rede). Se a expressão suspeita levantar exceção e passar pelos filtros de "
             "valores inventados, marca como REPRODUCED_CPYTHON (separado de CONFIRMED). Padrão: desligado.",
    )
    parser.add_argument(
        "--public-entry-check",
        action="store_true",
        help="Motor verify (ideia B5, mínima): ao lado de cada CONFIRMED, grava o campo public_entry: a chamada "
             "pública que o pipeline achou no grafo de chamadas e reproduziu no CPython, ou 'chamador não "
             "encontrado', ou 'não reproduzida'. Não muda o veredito e não descarta nada. Padrão: desligado.",
    )
    parser.add_argument(
        "--public-entry-levels",
        type=int,
        default=2,
        metavar="N",
        help="Com --public-entry-check: quantos níveis de chamadores subir até uma função pública. Padrão: 2.",
    )
    parser.add_argument(
        "--verification-sources",
        default=None,
        metavar="DIR",
        help="Motor verify: verifica no arquivo de mesmo nome deste diretório (ex.: arquivo_com_bug) quando existir.",
    )
    parser.add_argument(
        "--fixed-sources",
        default=None,
        metavar="DIR",
        help="Motor verify: versões corrigidas (ex.: arquivo_corrigido) para o controle do oráculo de valor; "
             "o LLM nunca as vê.",
    )
    parser.add_argument(
        "--context-sources",
        default=None,
        metavar="DIR",
        help="Variante A11: lê o contexto (imports, classe, chamadores) do arquivo de mesmo nome deste "
             "diretório; padrão: --verification-sources.",
    )
    parser.add_argument(
        "--check-findings", action="store_true",
        help="Outra chamada da LLM relê os achados de cada função, dá de 1 a 5 a chance de ser bug e põe os mais prováveis "
             "primeiro. Não apaga nenhum. Lista em achados_conferidos.md (backends claude_cli, agy_cli e codex).")
    parser.add_argument(
        "--project-sources", default=None, metavar="DIR",
        help="Variante A27: onde procurar o código que a LLM pede para ler: DIR/<nome do arquivo sem __pN>/ com o "
             "projeto inteiro na versão com o bug, ou DIR se for um projeto só.",
    )
    parser.add_argument(
        "--project-callees", action="store_true",
        help="Com --project-sources: função pequena que o alvo importa do próprio projeto entra no programa de teste com o "
             "código real, em vez de um stub que devolve qualquer valor (hybrid e benchmark).")
    parser.add_argument(
        "--detection-cache", default=None, metavar="PASTA",
        help="Guarda a detecção de cada função por hash (código, modelo, prompt, variantes) e reutiliza nas próximas "
             "rodadas com a mesma configuração, sem nova chamada à LLM.",
    )
    parser.add_argument(
        "--v2-variants",
        default="",
        metavar="A1,A2",
        help="Variantes do prompt V2 (research_pipeline/llm/prompt_variants.py), aplicadas em ordem.",
    )
    parser.add_argument(
        "--example-pool",
        default=str(REPO_ROOT / "dataset/bugs_reais/ground_truths.json"),
        metavar="JSON",
        help="Variante A13: gabarito de onde saem os exemplos (funções em funcao_com_bug/ ao lado dele).",
    )
    parser.add_argument("--max-hypotheses-per-function", type=_positive_int, default=None, metavar="N",
                        help="Envia ao ESBMC só as N primeiras expressões distintas de cada função, na ordem "
                             "em que o LLM as escreveu (padrão: sem limite). As outras ficam no relatório.")
    parser.add_argument("--review-threshold", type=_review_score, default=None, metavar="NOTA",
                        help="Segundo passo de LLM: dá nota de 0 a 10 a cada hipótese e só envia à especificação "
                             "e ao ESBMC as de nota maior ou igual a NOTA (padrão: desligado). Erro do revisor "
                             "mantém a hipótese. As descartadas ficam no relatório (review_dropped).")
    parser.add_argument("--example-k", type=_positive_int, default=3, metavar="K",
                        help="Variante A13: quantos exemplos por função (padrão: 3).")
    parser.add_argument(
        "--v2-stage",
        choices=["end-to-end", "synthesis", "detection"],
        default="end-to-end",
        help=(
            "Modo V2: 'end-to-end' detecta e sintetiza; 'synthesis' usa "
            "hipóteses conhecidas somente para avaliar a geração de harness "
            "isoladamente (requer --ground-truth); 'detection' para depois da "
            "detecção, para comparar prompts sem gastar verificação."
        ),
    )
    parser.add_argument("--scan-repository-context", choices=("off", "evidence"), default="off",
                        help="Scan: contexto estático de integração e documentação, com origem (padrão: off).")
    parser.add_argument("--scan-skip", type=int, default=0, metavar="N",
                        help="Modo scan: pula as N primeiras funções do ranking (para varrer o próximo lote).")
    parser.add_argument("--scan-dedupe", action="store_true",
                        help="Scan: verifica uma vez hipóteses de funções com AST idêntica.")
    parser.add_argument("--scan-context-retry", action="store_true",
                        help="Scan: refaz uma detecção com definições ausentes; requer --scan-prefilter.")
    parser.add_argument("--scan-prefilter", action="store_true",
                        help="Scan: derruba antes do ESBMC a hipótese que diz faltar um método ou nome que o código "
                             "define, ou que admite depender de código não mostrado. As quedas ficam em held, com o motivo.")
    parser.add_argument("--scan-limit", type=_positive_int, default=None, metavar="N",
                        help="Modo scan: analisa só as N primeiras funções do ranking (padrão: todas).")
    parser.add_argument("--scan-include-tests", action="store_true",
                        help="Modo scan: inclui arquivos e pastas de teste no grafo e na seleção.")
    parser.add_argument("--scan-include-examples", action="store_true",
                        help="Modo scan: inclui na seleção examples/, samples/, docs/ e setup.py (ficam fora por "
                             "padrão).")
    parser.add_argument("--scan-caller-depth", type=_positive_int, default=1, metavar="N",
                        help="Modo scan: níveis de chamadores no prompt de detecção; 2 mostra também quem chama os "
                             "chamadores (padrão: 1, só as chamadas diretas). Aumenta o prompt.")
    parser.add_argument("--scan-rank", choices=("callers", "pagerank"), default="callers",
                        help="Modo scan: ordena as funções pelo número de chamadores (padrão) ou pela centralidade "
                             "no grafo (PageRank).")
    parser.add_argument("--scan-only", action="append", default=[], metavar="FUNÇÃO",
                        help="Modo scan: analisa só esta função (nome qualificado, ex.: Classe.metodo, ou chave do "
                             "grafo); repita para várias. A seleção guarda a posição de cada uma no ranking completo.")
    parser.add_argument("--scan-value-held", action="store_true",
                        help="Modo scan (ideia A2 no scan): liga a variante A15; uma suspeita que a LLM marca como "
                             "resultado errado (termina sem exceção, com valor ou estado errado) vai ao ESBMC pelo "
                             "oráculo de valor (a LLM escreve a pós-condição), em vez de só para leitura humana. "
                             "Padrão: desligado.")
    parser.add_argument("--scan-focus", default="",
                        help="Modo scan: o que priorizar, em texto livre (ex.: \"só o parsing\"); entra no prompt de "
                             "detecção como preferência, sem mudar as regras.")
    parser.add_argument("--scan-verify", choices=("engine", "agent"), default="engine",
                        help="Modo scan: confirma as hipóteses pelo motor de regras (padrão) ou pelo agente do "
                             "harness (Claude Code com o plugin do ESBMC e o grafo consultável).")
    parser.add_argument("--scan-smells", action="store_true",
                        help="Modo scan: smells de arquitetura pelo grafo e candidatos a Feature Envy em "
                             "scan_smells.json; com --yes, o LLM julga cada candidato (exploratório, sem gabarito).")
    parser.add_argument("--no-contract-review", dest="contract_review", action="store_false",
                        help="Modo scan: não pergunta à LLM se cada confirmação é alcançável por um chamador real "
                             "(uma chamada por confirmação, repetida só para as que ainda não têm revisão salva).")
    parser.add_argument("--scan-duplicates", action="store_true",
                        help="Modo scan: busca issues e PRs do projeto no GitHub (gh) pelo nome da função de cada "
                             "confirmação plausível e de cada achado retido com entrada concreta.")
    parser.add_argument("--yes", action="store_true",
                        help="Modo scan: confirma o gasto com a LLM; sem ele, só monta o grafo e a seleção.")
    return parser
