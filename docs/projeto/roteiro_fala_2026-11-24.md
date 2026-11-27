# Roteiro de fala: reunião de 24/11/2026

Atualização de 16 a 23 de novembro. Tempo: 15 minutos. O roteiro cobre 16 slides, uns 13 minutos e meio, com folga de um minuto e meio. Os outros 6 slides ficam como reserva (pulados na apresentação) para o caso de pergunta.
O texto é um apoio para falar com as próprias palavras. Foi montado com apoio de IA a partir dos registros do projeto.

## 1. Capa e 2. Roteiro (30 s)
Bom dia. Vou contar o que fiz entre 16 e 23 de novembro. A ordem é: o que mudei no pipeline, como ele chama o ESBMC, a comparação de prompts, a literatura que li, o que rodei na Amazon e na AWS, as issues que abri e, no fim, como está o artigo.

## 3. Alterações no pipeline (1) (1 min 15 s)
Comecei pelas mudanças no pipeline. Cada linha da tabela tem o problema que havia e como ficou. A primeira é a revisão de contrato: o ESBMC confirmava erros com entradas que ninguém usa de verdade, então passei a pedir para o LLM conferir se um chamador real do projeto chegaria naquela entrada. Depois veio a segunda pergunta: quando o ESBMC não consegue provar, o LLM diz se existe uma entrada válida que causa o erro. Também passei a buscar duplicatas no GitHub e a listar os testes do projeto que citam a função. Um exemplo: o merge_dicts do botocore já tinha PR de outra pessoa, e três de quatro hipóteses do aws-sdk-pandas só caíram quando li os testes. Cada mudança tem um teste automatizado que falha sem ela.

## 4. Alterações no pipeline (2) (45 s)
O segundo grupo é mais de infraestrutura. Nomes importados só para checagem de tipos recusavam a função, e agora 5 de 6 casos do PyAthena passam. Atributos de classes importadas ganharam um stub, que é um substituto do código de outra biblioteca. O modo isolado baixou cada chamada ao LLM de 87 mil para 16 mil tokens. E o relatório agora registra o commit do repositório e do pipeline. Ainda não medi se isso aumenta os casos que o ESBMC decide.

## 5. Exemplo: nome importado só para tipos: reserva
O import de URL fica dentro de um if TYPE_CHECKING, que só vale para o verificador de tipos. O pipeline copiava a função com a anotação url: URL, mas sem o import. O nome não existia no teste e a verificação parava. Agora a anotação sai do teste, e a função faz a mesma coisa.

## 6. Exemplo: valor lido de uma classe importada: reserva
Err é uma classe de outro módulo, no PyAthena é o S3ClientError(e).os_error. O stub cobria Err(e), mas não o .code lido do resultado, e a hipótese era recusada. Agora o .code também ganha um stub.

## 7. Exemplo de ponta a ponta (1 min 30 s)
Para mostrar o caminho completo, peguei uma função real, o chunkify do aws-sdk-pandas. A descrição de cada etapa aqui é minha, para ilustrar. O LLM lê a função, aponta uma divisão por max_length e diz que max_length é um inteiro. O programa monta um teste que chama a função com um valor qualquer. O ESBMC procura e encontra max_length igual a zero. O CPython roda essa entrada no código original e reproduz o ZeroDivisionError. Por fim, a revisão de contrato julga plausível, porque o to_sql com chunksize zero chega nessa entrada. Existem também a triagem e o reparo, que só entram quando precisam.

## 8. Como o pipeline chama o ESBMC (1 min 20 s)
Sobre como o ESBMC é chamado. A primeira chamada é esta, com unwind 5, que é só o limite inicial de laço, ou seja, quantas voltas de cada laço o ESBMC examina. Como sei que foi curto? O próprio ESBMC avisa na saída: na lista de propriedades aparece um FAILED com a mensagem "unwinding assertion loop" e nenhuma falha real. Se o único FAILED é esse, ele está dizendo que o laço poderia rodar mais voltas do que o limite permite, então não dá para concluir. Aí o pipeline refaz com 10 e 20, e depois com incremental-bmc e k-induction. Se aparece uma falha de verdade, como uma divisão por zero, o pipeline não aumenta nada: é um candidato a bug. Se o laço está dentro de uma biblioteca, dá um limite de 64 só para ele. Se estoura os 180 segundos, troca o solver e tenta uma vez com 300. E quando acha uma falha, gera o teste em Python. O que mudou nesta semana foi a versão e o solver: os 47 bugs e os 14 casos novos rodaram no 8.6.0 com Bitwuzla, e os scans da Amazon no 8.7.0, compilado do master em 22 de novembro, com Z3.

## 9. Variantes do prompt de detecção: reserva
A base pede hipóteses de bug com expressão e linha. A A1 deixa a hipótese seguir mesmo sem contexto, a A2 acrescenta um checklist de entradas, a A12 mostra os chamadores da função e a A23 aceita "nenhum achado". O prompt em uso é a base com A1, A2 e A12.

## 10. Comparação de prompts (1 min 15 s)
Testei três mudanças de prompt. A A23 aceita "nenhum achado" como resposta, e com ela as funções com bug conhecido que recebem hipótese caíram de 47 para 33 de 49. Por isso não adotei. A revisão de contrato foi de 4 para 8 de 8 defeitos reais mantidos na segunda versão, e essa eu adotei. Um cuidado: a segunda versão foi ajustada olhando os mesmos 8 casos, então é resultado de desenvolvimento, não de generalização. O esqueleto do JSON foi de 9 para 12 de 16, mas com 16 casos isso não se distingue de variação.

## 11. Variante A23: reserva
Nas funções do PyAthena sem bug conhecido, a A23 baixou as hipóteses de 22 para 3 em 40 funções. Mas nas funções com bug conhecido caiu de 47 para 33 de 49. O filtro fica depois da detecção, na revisão de contrato.

## 12. Revisão de contrato nos scans (45 s)
Nos scans, a revisão de contrato foi usada em quatro lotes. Foram 13 confirmados pelo ESBMC e ela marcou 11 como falso positivo. Os dois que saíram plausíveis foram o chunkify, que é real mas estreito, e o SigV4Auth.scope, que na verdade é falso, porque o add_auth levanta um erro antes. Conferi tudo à mão no CPython.

## 13. Base na literatura (45 s)
Sobre a literatura, quatro trabalhos usam um LLM para julgar os alarmes de um analisador estático: LLift, IRIS, LLM4PFA e ZeroFalse. É a mesma ideia da revisão de contrato, mas aplicada a Java e C. O Model-Bench inspirou o esqueleto do JSON. Nos resumos que li, nenhum trata de Python nem de deixar o LLM responder "nenhum achado". Importante: li só os resumos, exceto o Model-Bench, que li inteiro.

## 14. Varreduras na Amazon/AWS (45 s)
Na Amazon e na AWS foram 280 funções em seis repositórios, as 40 primeiras do ranking de cada lote. Então é uma amostra do topo, não uma varredura completa. O ESBMC provou falha no teste em 17 casos, mas nenhum era defeito do projeto: eram entradas que um chamador real não produz. Por isso não abri issue por eles. Um detalhe: o registro de 22 de novembro diz 16 e a soma dos relatórios dá 17, porque o aws-lambda-builders entrou depois.

## 15. Exemplo de saída do modo scan (1 min)
Este é um trecho real do resumo do scan do botocore. No cabeçalho, quantas funções foram lidas e o veredito de cada hipótese. Depois as retidas pela LLM: são candidatos que o ESBMC não decidiu, com uma entrada concreta para reproduzir no código real. O merge_dicts, ali, é o defeito real do botocore. E por último os confirmados isolados, com a marca da revisão de contrato. Neste lote os cinco saíram como provável falso positivo.

## 16. Hipóteses retidas com entrada concreta (45 s)
Retida quer dizer: o ESBMC não provou, mas o LLM aponta uma entrada válida que causa o erro. Foram 9 casos nos seis scans: um defeito real, três reais de pouco alcance, quatro descartados e um que não conferi. O real é o merge_dicts, que já tinha PR de outra pessoa. E a issue do botocore, a 3884, veio de eu ler um falso positivo, não de uma confirmação.

## 17. Issues e pull requests (30 s)
Nas issues em projetos de terceiros: python-can e cantools já fecharam, com PRs de outras pessoas mesclados. No paho-mqtt, quem respondeu confirmou o bug e abriu o PR 981. As duas do donkeycar estão abertas, ainda sem resposta. E a do botocore tem o PR 3885, de outra pessoa.

## 18. ESBMC: issues e correções da semana (1 min)
No ESBMC abri cinco issues do frontend Python. Três já fecharam em 18 de novembro: um falso TypeError ao reatribuir um dict, um crash no pop do resultado de um método e a falta de suporte a datetime.replace com tzinfo None. Duas estão abertas, entre elas um crash que achei no boto3. Tive três PRs mesclados: a leitura de lista concatenada, o desempacotamento de parâmetro sem tipo e um ajuste de CI. No total são 42 issues abertas por mim, 39 fechadas, e 6 PRs mesclados.

## 19. Pylint: reserva
Nos 47 bugs, 8 mensagens do Pylint caem na linha do gabarito, mas só 3 tratam do defeito. A leitura de quais tratam do defeito é minha, sem segundo avaliador. O pipeline reproduziu 13.

## 20. Estado do artigo (45 s)
Sobre o artigo: a introdução e os resultados estão escritos. O método tem roteiro e os dados reunidos. Fundamentação, discussão, ameaças à validade e conclusão ainda faltam. Todos os números têm a fonte registrada.

## 21. Próximos passos (1 min)
Os próximos passos são escrever as seções que faltam e finalizar o artigo e a apresentação da disciplina, com datas a confirmar. E tenho três decisões que queria conversar: repetir a rodada dos 47 ou manter uma só e declarar o limite; se os 14 casos novos entram no artigo como conjunto fora da amostra; e se o estudo de campo fica nos projetos ciberfísicos, onde os mantenedores respondem, ou inclui a Amazon e a AWS.

## 22. Referências: reserva
Fica para consulta.

## Perguntas que a banca pode fazer
Por que só 1 de 14 nos casos novos? O conjunto é pequeno: o intervalo de confiança de 95% para 1 de 14 vai de 1% a 31%, e os 47 foram usados para ajustar o pipeline, então a diferença entre os dois não é estatisticamente distinguível.
O que garante que um "confirmado" é um bug real? O ESBMC provou a falha, o CPython reproduziu e a função original foi preservada. Mas isso vale para o teste: por isso existe a revisão de contrato, que nos scans marcou 11 de 13 como falso positivo.
A revisão de contrato generaliza? Não sei. Ela foi ajustada olhando os mesmos 8 casos que a avaliam, então é resultado de desenvolvimento. O próximo passo é medir em casos novos.
Por que não adotou a A23? Ela cortou os alarmes, mas perdeu 14 funções com bug conhecido e não ganhou nenhuma.
Por que 17 confirmados e nenhuma issue na Amazon e na AWS? Eram entradas que um chamador real não produz, como chaves de resposta que o serviço sempre devolve.
Qual a diferença para os trabalhos relacionados? Os que li usam LLM para filtrar alarmes de analisadores estáticos em Java e C. Aqui o verificador é um model checker, o código é Python e a confirmação passa por reprodução no CPython. Li só os resumos, então a comparação ainda é preliminar.
Por que unwind 5 e 180 segundos? O 5 é só o limite inicial. Sei que foi curto quando o único FAILED na saída do ESBMC é um "unwinding assertion", e aí ele sobe para 10 e 20. Os 180 segundos são o tempo por chamada, com uma segunda tentativa de 300 segundos.
Quais as ameaças à validade? Uma rodada só dos 47, um só modelo, um só avaliador para a leitura das mensagens do Pylint, e os 47 usados no desenvolvimento. Só a rodada de 6 de novembro é fora da amostra.
Quanto custa? Na rodada dos 47 foram 560 chamadas ao LLM e 11,4 milhões de tokens, o equivalente a US$ 42 de API. O modo isolado reduziu cada chamada de 87 mil para 16 mil tokens.
