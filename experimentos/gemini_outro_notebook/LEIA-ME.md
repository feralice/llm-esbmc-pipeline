# Rodar o Gemini em outro notebook

**Para quê:** ver se o prompt que foi melhor no Claude também é melhor no Gemini, nos mesmos 100 bugs do BugsInPy.
Aqui só roda a parte em que a LLM procura os bugs. Não precisa de ESBMC.

## Antes de começar
- **Se a conta do Gemini for da empresa, confirme se pode usar.** O código enviado é todo de projetos públicos, mas o uso
  da conta depende da regra de lá.
- Precisa de Linux, Mac ou Windows com WSL, Python 3.11 ou mais novo, e git.
- Espere saber quais foram os 2 melhores prompts no Sonnet. Rodar todos gasta mais e muda pouco a decisão.

## Passo a passo

1. Instale o Antigravity CLI (comando `agy`), entre na conta com `agy login` e confira:

   ```bash
   agy models | grep gemini-4-neon-medium
   agy usage
   ```

   Se esse modelo não aparecer, **pare**: outro modelo não pode ser juntado com o que já rodou.

2. Baixe o projeto:

   ```bash
   git clone -b feat/qualificacao https://github.com/feralice/llm-esbmc-pipeline.git
   cd llm-esbmc-pipeline
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

3. Teste com uma função só (cerca de 1 minuto). Tem que terminar com `FIM: tudo pronto (teste)`:

   ```bash
   .venv/bin/python experimentos/gemini_outro_notebook/rodar.py --teste
   ```

4. Rode de verdade. Troque `V2 V5` pelos 2 melhores:

   ```bash
   .venv/bin/python experimentos/gemini_outro_notebook/rodar.py V0 V2 V5
   ```

   Deixe o notebook ligado e sem suspender. Se parar, repita o mesmo comando: ele continua de onde estava. Se a cota
   acabar, ele espera e tenta de novo a cada 30 minutos.

5. No fim, junte tudo e traga o arquivo `experimentos/gemini_outro_notebook/resultados_gemini.zip`:

   ```bash
   .venv/bin/python experimentos/gemini_outro_notebook/rodar.py --empacotar
   ```

## Quanto demora e gasta
São 139 funções por versão. Medido no outro computador: de 45 segundos a mais de 2 minutos por função. Com 3 versões ao mesmo
tempo, conte de 2 a 5 horas. No plano pessoal, 10 funções gastaram cerca de 1% da semana; no do trabalho pode ser diferente.

## O que não fazer
- Não mudar o prompt, o modelo nem o código no meio.
- Não liberar as ferramentas do `agy`: ele leria os arquivos do projeto e poderia achar o conserto do bug.
- Não abrir os 200 bugs da confirmação.

As notas (causa certa) são dadas depois, no computador principal, com o mesmo juiz para todos os modelos.
