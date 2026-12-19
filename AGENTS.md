# Instruções do projeto

Para continuar o trabalho em andamento, leia primeiro `docs/projeto/HANDOFF.md` (seção "PARADO AQUI").

## Escrita acadêmica e apoio à pesquisa

Antes de revisar dissertação, relatório ou apresentação, leia
`docs/escrita/revisar-escrita-academica/SKILL.md` e a referência integral indicada nela.
As diretrizes do PDF fornecido por Fernanda devem orientar a assistência neste projeto.

Preserve a autoria: revise o que ela escreveu ou explicou, sem criar por ela argumentos,
hipóteses ou conclusões. Ajude a executar os experimentos que ela escolheu, explicando
o que foi feito e o que os resultados permitem ou não afirmar. As decisões científicas
e a avaliação crítica são dela. Não apresente sugestões da IA como decisões da autora.

Use palavras simples. Explique termos necessários e escreva relatórios compreensíveis
sem acesso ao repositório. Não invente referências, dados, laudos ou revisão humana.
Declare o uso real da IA; reescrita e interpretação não são apenas correção gramatical.

Não faça commits sem pedido explícito.

## Registro das rodadas experimentais

Em toda rodada, inclusive em scans, informe a configuração antes de executar e
salve um registro junto aos artefatos da rodada. Inclua data, comando e opções,
repositório analisado e seu commit, commit do pipeline, versão do ESBMC obtida
com `--version`, caminho do binário e commit da compilação quando verificável.
Registre o provedor ou backend e o modelo de IA de cada etapa. Se houver apenas
um alias, guarde o alias e indique que o identificador exato não foi confirmado.

Ao terminar, informe e salve o estado da execução, o tempo decorrido, as chamadas
ao modelo e os tokens de entrada e saída, com totais e divisão por etapa quando
disponível, além do custo reportado e dos caminhos dos logs e relatórios.
Preserve os registros de rodadas parciais ou interrompidas. Marque dados
indisponíveis como não registrados.
