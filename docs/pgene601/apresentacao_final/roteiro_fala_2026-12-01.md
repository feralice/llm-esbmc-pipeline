<!-- Rascunho do assistente; Fernanda ajusta à própria voz. -->
# Roteiro de fala, PGENE601 (01/12/2026, 15 min)

Rascunho do assistente (Claude Code), escrito a partir dos slides. Ajuste à sua própria voz. Nenhum número vai além do que está nos slides. Cada bloco traz o tempo sugerido; no fim do slide 14 o relógio deve estar em cerca de 10:20.

## Slide 1. Capa (0:32)

Boa tarde a todos. Eu sou a Fernanda e vou apresentar o meu trabalho da disciplina: um pipeline que junta um modelo de linguagem, o LLM, com o ESBMC-Python, para achar e confirmar defeitos em código Python. Antes de começar, um pouco de contexto: este é o trabalho final da disciplina PGENE601 e faz parte da minha pesquisa de mestrado sobre o uso de LLM junto com verificação formal. Para me adaptar à matéria, eu foquei em sistemas ciberfísicos.

## Slide 2. Roteiro (0:15)

Vou começar pelo problema e pela motivação, depois as perguntas de pesquisa e os trabalhos relacionados. Em seguida, o pipeline com um exemplo real, os dados e a metodologia. Depois os resultados, em cinco perguntas, e termino com a discussão, os limites e a conclusão.

## Slide 3. Problema (1:00)

Hoje existem três jeitos principais de procurar defeitos em código, e cada um tem um limite. O primeiro é pedir para um LLM ler o código. Ele é bom em levantar suspeitas, mas pode inventar defeitos que não existem, e ele não prova que o erro realmente acontece. O segundo é a verificação formal, como o ESBMC. Ela prova: quando acha um erro, mostra a entrada que causa o erro. Só que em Python ela tem dificuldade, porque os tipos das variáveis só aparecem quando o programa roda. O terceiro é a análise estática, como o mypy e o Pylint. Eles são rápidos, mas geram muitos avisos que não são erros de verdade. A minha proposta junta o LLM e a verificação formal: o LLM aponta a suspeita e o ESBMC-Python tenta provar. E o Python de verdade, o CPython, repete o erro, para eu ter certeza de que a suspeita é real. A análise estática não faz parte do pipeline; o mypy e o Pylint entram mais tarde só como comparação. Para dar um exemplo do dia a dia: o LLM é como um colega que lê o código e diz 'acho que aqui pode dar erro'. Às vezes ele acerta, às vezes não, e ele não sabe provar. O ESBMC é como um colega que testa todas as entradas até um limite e mostra uma que quebra, mas ele precisa saber os tipos. E o CPython é o juiz final: se eu rodar o código de verdade e o erro aparecer, a suspeita é real. Cada um cobre o ponto fraco do outro.

## Slide 4. Motivação (0:47)

Por que isso importa? Porque cada falso positivo custa tempo de revisão à mão, e quem revisa é uma pessoa. No meu trabalho anterior eu usei funções criadas para teste, e o ESBMC conseguiu derrubar os falsos positivos do LLM de 48 para 2. Foi um bom resultado, mas era um cenário controlado. Agora eu quero ir para código real, que é bem mais difícil, porque a função usa outras partes do projeto e muitas vezes não declara os tipos. E eu escolhi sistemas ciberfísicos porque, neles, um defeito tem consequência física. Um exemplo é um drone que oscila por causa de uma conta errada. Por isso vale a pena confirmar o defeito antes de chamar a atenção de alguém. O trabalho anterior mostrou que a ideia funciona quando o código é pequeno e já vem com os tipos declarados. O que eu quero saber agora é se ela continua funcionando quando o código vem de projetos de verdade, com várias dependências e sem anotação de tipos. Esse é o salto que este trabalho tenta dar, e eu vou ser honesta sobre onde ele funcionou e onde não.

## Slide 5. Perguntas de pesquisa (0:43)

Eu organizei o trabalho em cinco perguntas. A RQ1 pergunta: em 47 defeitos reais, que já foram corrigidos, em quantos o pipeline consegue reproduzir o erro e o ESBMC consegue confirmar? A RQ2 compara isso com o mypy, com o Pylint e com os testes que acompanham as correções. A RQ3 pergunta que mudanças o pipeline precisou ao longo do desenvolvimento. A RQ4 pergunta que defeitos ele ajudou a achar em projetos de terceiros, onde não há gabarito. E a RQ5 pergunta que limitações do ESBMC-Python apareceram e o que eu contribuí para o projeto dele. Repare que as perguntas seguem uma ordem. A RQ1 mede o que o pipeline consegue. A RQ2 compara com as alternativas. A RQ3 mostra como o pipeline evoluiu. A RQ4 vai para o mundo real, sem gabarito. E a RQ5 olha para o lado da ferramenta, o ESBMC-Python. Vou responder uma por vez, cada uma com um slide próprio, e cada slide traz a pergunta de volta, para dar para entender mesmo quem chegou agora.

## Slide 6. Objetivo e contribuições (0:39)

O objetivo é verificar se a combinação de LLM com ESBMC-Python consegue achar e confirmar defeitos em Python de sistemas ciberfísicos. As contribuições são quatro. Primeira, o pipeline em si. Segunda, a avaliação em 47 defeitos reais. Terceira, 14 issues abertas em projetos de terceiros: 13 vindas das varreduras e 1 de uma busca manual. E quarta, a contribuição para o próprio ESBMC-Python, onde abri 43 issues e tive 8 pull requests aceitos. Ou seja, o trabalho não só usa a ferramenta, ele também ajuda a melhorá-la. Eu gosto de separar o que é do pipeline e o que é da ferramenta. O pipeline é o meu método. Já as issues e os pull requests no ESBMC-Python são um retorno para a comunidade, porque cada limitação que eu achei vira um relato com um exemplo que os mantenedores conseguem reproduzir. É um trabalho que usa a ferramenta e, ao mesmo tempo, ajuda a ferramenta a melhorar.

## Slide 7. Trabalhos relacionados (0:35)

Os trabalhos mais próximos fazem coisas parecidas, mas diferentes. Alguns traduzem o Python para C e verificam o C. Outros tratam só C e Rust. Outros exigem requisitos escritos pelo usuário. E outros avaliam em programas de exercício, que são pequenos. Nenhum deles faz o ESBMC verificar o Python direto, com o CPython repetindo o erro, em defeitos reais de sistemas ciberfísicos. É nesse espaço que o meu trabalho se encaixa. A diferença principal é o tipo de evidência. Quem traduz Python para C verifica uma tradução, e uma tradução pode perder detalhes do Python. Aqui o ESBMC verifica o Python direto, e o CPython repete o erro no código original, então a confirmação não depende de uma tradução no meio do caminho. Outro ponto é o tipo de código: eu uso defeitos reais, que já foram corrigidos, e não exercícios.

## Slide 8. Fundamentação (0:36)

Só quatro termos, os que eu vou usar daqui para frente. CPS, ou sistema ciberfísico, é um software que controla algo físico, como um drone ou um robô. BMC, verificação de modelos limitada, é a técnica do ESBMC: ele examina todas as entradas possíveis, mas só até um limite de repetições dos laços. Contraexemplo é a entrada concreta que faz o programa quebrar. E harness é o programa de teste que chama a função com entradas quaisquer, para o ESBMC procurar uma que dê erro. Se esses quatro termos ficarem claros, o resto fica fácil. Se eu tiver que escolher um, é o contraexemplo. É ele que transforma uma suspeita em uma prova, porque é uma entrada concreta que qualquer pessoa pode pegar e rodar. Sem contraexemplo, o LLM só diz 'talvez'. Com ele, eu consigo dizer 'com estes valores, o programa quebra'.

## Slide 9. Pipeline (1:01)

Agora o pipeline. São dez etapas, e vou seguir a figura da esquerda para a direita. A entrada são arquivos Python. A árvore sintática divide o código em unidades, uma por função. O LLM faz a detecção: aponta a linha, a expressão e a proteção que falta. O LLM faz a triagem: separa o que o ESBMC consegue testar do que não consegue. Aí o código, sem LLM, recorta a função e troca bibliotecas externas por versões simplificadas. O LLM entra de novo só para dizer os tipos das entradas, em JSON, e não escreve nenhum código. O programa de teste, o harness, é gerado sem LLM, com entradas de valor qualquer. O ESBMC procura uma entrada que cause o erro. O CPython repete o erro com o código original da função. E o veredito é confirmado quando os dois concordam. Se o ESBMC recusa o teste, o LLM corrige os tipos e o código em volta, e o pipeline tenta de novo, até três vezes. É o ciclo de reparo, ou self-healing. Vale notar que o LLM aparece em quatro pontos: detecção, triagem, tipos e reparo. Em todos os outros, o pipeline é código comum, e isso é de propósito. Quanto menos o LLM decide, menos chance de ele inventar algo que o ESBMC depois aceita sem perceber. Por isso o harness, que é a parte mais sensível, não passa pelo LLM. O modelo sugere, mas quem monta e quem confere são programas determinísticos.

## Slide 10. Exemplo real (0:51)

Para ficar concreto, um caso real: a função map_range, de uma biblioteca chamada SimpleIO. Ela converte um número de uma faixa para outra. O LLM suspeita que, se in_min e in_max forem iguais, a conta divide por zero. A triagem diz que dá para testar, porque é um erro que quebra o programa. O recorte corta o que vem depois da conta suspeita. O LLM diz que todas as entradas são float. O programa de teste chama a função com cinco números quaisquer. O ESBMC acha valores que dão divisão por zero. O CPython repete com esses valores e dá o erro 'float division by zero'. O veredito é confirmado. E o mais importante: os mantenedores do projeto corrigiram esse mesmo defeito, no pull request 43. Ou seja, o pipeline achou algo que era um defeito de verdade. Repare que em nenhum momento o LLM escreveu o teste. Ele só disse qual é a suspeita e quais são os tipos. O resto foi feito pelo pipeline e verificado por duas ferramentas independentes, o ESBMC e o CPython. É isso que dá confiança de que não foi invenção do modelo. E o fato de o defeito ter sido corrigido pelos mantenedores mostra que a suspeita era real.

## Slide 11. Como uso o LLM e o ESBMC (0:48)

Duas coisas que eu quero deixar claras. Primeiro, o LLM. Eu uso o Claude Sonnet 5.5, com uma chamada por função: foram 560 chamadas na rodada de referência. Quem comanda tudo é o pipeline, que é um programa Python comum. O LLM só responde perguntas pontuais: detecção, triagem, tipos e reparo. A função vai para o modelo sem comentários e com o nome trocado, para ele não receber pista. E a resposta segue um formato de JSON definido. Segundo, o ESBMC: eu uso a versão do ramo principal, compilada por mim, com um limite de repetições que começa em 5 e sobe se for preciso, e com limite de tempo por caso. Eu detalho as flags no slide dos dados. Se alguém perguntar por que eu tiro os comentários e troco o nome: é para o modelo não receber uma dica do tipo 'isto tem um bug' ou 'função com divisão'. Isso não elimina o risco de o modelo já conhecer o código, e eu aviso isso nos limites. E a resposta em JSON fixo serve para o pipeline ler a resposta sem precisar interpretar texto livre, o que evita erro de leitura.

## Slide 12. Dados (0:48)

Os dados são 47 defeitos reais, que já foram corrigidos pelos mantenedores, em 21 projetos Python de sistemas ciberfísicos. Eu rodei o pipeline completo três vezes, em 16, 28 e 29 de novembro, para ver o quanto o resultado varia. Também fiz uma varredura em 17 repositórios inteiros, sem defeito conhecido, para ver o que o pipeline acharia sozinho. Sobre o ESBMC: é o ramo principal, que se identifica como versão 8.6.0, com solver Bitwuzla, limite de 180 segundos por caso e flags que desligam as checagens de ponteiro e de alinhamento, que não fazem sentido para Python. Um aviso desde já: os 47 defeitos também serviram para ajustar o pipeline. Não existe um conjunto independente. As três rodadas servem para ver estabilidade: o LLM não dá sempre a mesma resposta, então rodar mais de uma vez mostra quanto o resultado balança. E a varredura em 17 repositórios é um teste de outro tipo: como não há gabarito, ela mostra se o pipeline é útil na prática, mas não mede precisão. Eu separo essas duas coisas de propósito, para não misturar o que eu medi com o que eu só observei.

## Slide 13. Metodologia (0:43)

Como eu meço o acerto? Em três níveis. Apontou: o LLM suspeitou da função certa. Reproduziu: o CPython levantou o erro esperado. Confirmou: o ESBMC também achou a entrada que causa o erro. Para o mypy e o Pylint, acerto é um aviso na linha do defeito. Para os testes das correções, acerto é o teste falhar antes e passar depois da correção. Só 11 das 47 correções têm teste, então essa comparação é menor. E o critério foi definido em 14 de novembro, antes da rodada de referência, para eu não ajustar a régua depois de ver o resultado. Esses três níveis existem porque nem toda suspeita chega ao ESBMC. Se eu só contasse 'confirmado', eu esconderia os casos em que o LLM acertou e o CPython reproduziu, mas o ESBMC não aceitou o teste. Por isso eu mostro os três, e cada um responde uma pergunta diferente: o LLM viu? O erro é real? O ESBMC também provou? E fixar o critério antes evita que eu adapte a régua ao resultado.

## Slide 14. RQ1: defeitos conhecidos (0:48)

Sobre a RQ1. O LLM suspeitou da função certa em quase todos os 47. O CPython reproduziu o erro em 11 a 13 dos 47, dependendo da rodada. E o ESBMC confirmou em 7 ou 8, nas três rodadas. Então o resultado é parecido de uma rodada para outra. Muitos casos pararam antes de chegar ao ESBMC: em 16 de novembro, 20 dos 47 não chegaram lá. Desses 20, 9 pararam porque o pipeline não conseguiu inferir o tipo das entradas, 7 por uma construção do Python que o ESBMC não suporta, 2 por biblioteca externa e 2 por falha do ESBMC. Ou seja, o gargalo não é achar a suspeita. É levar a hipótese até o ESBMC. Esse é o resultado central. Os números são parecidos nas três rodadas, o que dá alguma confiança de que não é sorte de uma rodada só. E a lista dos 20 casos que pararam é, para mim, a parte mais útil: cada um é uma melhoria concreta para o pipeline ou uma issue para o ESBMC-Python. Essa lista já está registrada no meu plano de trabalho, e é por onde eu vou continuar depois desta disciplina.

## Slide 15. RQ2: comparação (0:42)

Na RQ2 eu comparo com outros métodos nos mesmos 47 defeitos. O mypy acerta 5 e o Pylint acerta 8. O LLM sozinho aponta a função certa nos 47, mas isso não mede localização, porque todas as funções da lista tinham defeito. O pipeline reproduziu 13, e 9 desses 13 nenhum dos outros métodos achou. Um cuidado importante: dos acertos do mypy e do Pylint, só 3 de cada um falam do defeito de verdade. Os outros são avisos na mesma linha, mas sobre outra coisa. Por isso eu não digo que o pipeline é melhor em tudo. Digo que ele acha coisas diferentes. Resumindo o slide: o mypy e o Pylint acham pouco nesse conjunto, e o que eles acham é, em boa parte, outra coisa. O LLM sozinho aponta muito, mas sem prova. O pipeline aponta menos, só que cada achado vem com uma entrada que quebra o programa. São ferramentas que se complementam, e não que competem. Por isso eu comparo, mas não quero vender como substituição.

## Slide 16. RQ3: evolução do pipeline (0:50)

A RQ3 é sobre o que mudou, e foi bastante coisa desde setembro. No começo, o LLM escrevia o teste inteiro, e muitos testes acabavam verificando uma versão simplificada da função, não a função real. Em 29 de setembro ele passou a dar só os tipos, e o harness passou a ser gerado por código. Em outubro, o prompt de detecção foi de 34 para 44 acertos em 50 defeitos de outro conjunto. O self-healing rendeu pouco. Em 14 de novembro eu fixei o critério e o perfil, e no modo scan cada achado passou a ser conferido por mim, à mão. Nos mesmos 47 defeitos, o resultado foi de 8 reproduzidos e 5 confirmados em 7 de novembro, para 13 reproduzidos e 8 confirmados em 16 de novembro. Eu trago isso para mostrar que o resultado final não veio de uma ideia só. Foram várias mudanças, e algumas não funcionaram, como o self-healing, que rendeu pouco. Registrar isso também é resultado, porque quem for repetir o trabalho vai saber o que não vale a pena tentar. E o mais importante: tirar do LLM a tarefa de escrever o teste foi a mudança que mais fez o resultado ser confiável.

## Slide 17. RQ4: projetos de terceiros (0:39)

Na RQ4, as varreduras em projetos de terceiros. Foram 169 hipóteses do LLM. Dessas, 36 chegaram a ter um veredito do ESBMC e 12 foram confirmadas. Isso virou 13 issues abertas em projetos de terceiros, mais 1 de uma busca manual. Dessas, 9 vieram de hipóteses do LLM que eu conferi à mão antes de abrir. Um limite que eu preciso dizer: sem gabarito, a varredura não mede precisão. Ela mostra que o pipeline pode ajudar a achar defeitos, mas não diz quantos ele deixa passar. Eu confiro cada achado à mão antes de abrir uma issue, porque não quero mandar ruído para os mantenedores. Isso torna o processo mais lento, mas é o que dá credibilidade aos relatos. Os projetos são de terceiros, então a resposta deles também é uma forma de validação. E é por isso que eu digo issues abertas, e não defeitos provados: a palavra final é de quem mantém o código.

## Slide 18. RQ5: ESBMC-Python (0:33)

A RQ5 é sobre o ESBMC-Python. Ao rodar o pipeline, eu fui encontrando problemas na ferramenta e abri 43 issues, com 8 pull requests aceitos, até 30 de novembro. Os grupos principais são falhas do próprio ESBMC, erros que ele não detecta e construções de Python que ele recusa. Nas varreduras, 44 das 169 hipóteses pararam por construção não suportada. Isso mostra onde a ferramenta ainda precisa evoluir, e cada issue aberta é uma contribuição concreta. O lado bom é que esse trabalho é circular: o pipeline acha limitações do ESBMC-Python, eu relato, os mantenedores corrigem, e o pipeline passa a confirmar mais casos. Os 8 pull requests aceitos já fazem parte do ESBMC-Python. E a lista de construções recusadas diz exatamente o que falta para o ESBMC verificar mais código Python de verdade.

## Slide 19. Discussão (0:40)

Três pontos para discutir. Primeiro, a reexecução no CPython também filtra o ESBMC: em 19 casos ele apontou um erro que o CPython não confirmou. Então o CPython não é só uma conferência extra, ele evita falso positivo. Segundo, dos 9 defeitos que só o pipeline reproduziu, 6 dependem do valor ou do estado, como divisor igual a zero ou string vazia. Esse tipo de defeito está fora do alcance do mypy e do Pylint. Terceiro, a confirmação automática ainda se limita a exceções. Um resultado errado, sem exceção, hoje o pipeline não confirma. O ponto do CPython é importante: sem ele, esses 19 casos seriam contados como defeitos confirmados, e não são. E o ponto das exceções é o próximo desafio: muitos defeitos reais não levantam erro, eles só devolvem um valor errado, e para detectar isso o pipeline precisa de uma ideia do que seria o resultado certo. Isso é um trabalho futuro que eu considero importante.

## Slide 20. Ameaças à validade (0:35)

Os limites do estudo, com honestidade. As correções são públicas, então o LLM pode ter visto esses defeitos durante o treinamento. Os 47 defeitos também ajustaram o pipeline, então o resultado pode ser otimista. Usei um único LLM. A contagem por função não mede localização. A conferência dos achados foi feita por mim, não por um segundo revisor. As varreduras não têm gabarito. E a reprodução acontece no programa de teste, então ela não prova que o projeto de fato envia essas entradas para a função. Nada disso invalida o resultado, mas muda como ele deve ser lido. Os números mostram o que o pipeline consegue nos 47 defeitos usados, e não uma garantia para qualquer projeto. Por isso eu evito generalizar, e por isso o próximo passo é testar em defeitos novos, que não participaram do ajuste do pipeline.

## Slide 21. Conclusão (0:35)

Para concluir. O ESBMC confirmou 7 ou 8 dos 47 defeitos, e a maioria desses não foi apontada pelo mypy nem pelo Pylint. O gargalo é levar a hipótese até o ESBMC, e não achar a suspeita. Como trabalhos futuros, eu quero: montar o teste em versões cada vez mais simples até o ESBMC aceitar; usar as mensagens do mypy e do Pylint como pista para o LLM; tratar o caso de resultado errado sem exceção; e testar em defeitos que não foram usados no ajuste do pipeline, para ter uma avaliação independente. Em uma frase: o LLM ajuda a achar suspeitas, o ESBMC prova, o CPython confirma, e o maior trabalho que sobra é fazer a suspeita chegar até o ESBMC. É por aí que eu pretendo continuar o trabalho, e é isso que eu quero levar para a qualificação.

## Slide 22. Obrigada (0:06)

Obrigada. O código está no GitHub e eu fico à disposição para perguntas. Se tiverem perguntas, podem ser sobre qualquer slide; eu volto ao que precisarem.

# Se perguntarem

### Por que só 8 confirmados?

20 dos 47 pararam antes do ESBMC: 9 por tipo não inferido, 7 por construção não suportada, 2 por biblioteca externa e 2 por falha do ESBMC. É limite do método e da ferramenta; o defeito existe.

### O LLM já conhecia os defeitos?

Pode ter visto, as correções são públicas. Troquei o nome da função, o que reduz mas não elimina. Não medi.

### Qual a diferença entre reproduzido e confirmado?

Reproduzido: o CPython levanta o erro esperado. Confirmado: o ESBMC também achou a entrada. Cinco foram só reproduzidos.

### Por que o critério é por função?

Em 13 dos 47, a linha do gabarito é a vizinha da proteção que a correção inseriu. Fixei o critério em 14/11, antes da rodada de referência.

### Isso generaliza?

Não afirmo: os 47 moldaram o pipeline. Por isso, como trabalho futuro, defeitos não usados no ajuste.

### Por que Bitwuzla?

É o solver que o ESBMC usa por padrão nesse build; o Z3 só entra como reserva se o tempo esgota.

