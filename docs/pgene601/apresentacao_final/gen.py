import json
D='#1F2937'; A='#3B5B7A'; M='#6B7280'; T='#EEF2F6'
FOOT='Fernanda Alice Duarte  |  PGENE601  |  PPGINF/UFAM'
def title(sid,t): return {"id":sid+"_t","type":"text","x":0.5,"y":0.25,"w":9,"h":1.0,"text":t,"size":24,"bold":True,"color":D}
def foot(sid,n): return [{"id":sid+"_f","type":"text","x":0.5,"y":5.1,"w":6.5,"h":0.38,"text":FOOT,"size":10,"color":M},
                         {"id":sid+"_n","type":"text","x":8.7,"y":5.1,"w":0.8,"h":0.38,"text":str(n),"size":10,"color":M,"align":"END"}]
def txt(i,x,y,w,h,t,s=16,b=False,c=D,**k): 
    e={"id":i,"type":"text","x":x,"y":y,"w":w,"h":h,"text":t,"size":s,"bold":b,"color":c}; e.update(k); return e
slides=[]
def add(sid,els,n,with_title=None):
    e=([title(sid,with_title)] if with_title else [])+els+(foot(sid,n) if n else [])
    slides.append({"id":sid+"_pg","layout":"BLANK","elements":e})

# 1 Título
add("s01",[
 txt("s01_tt",0.7,0.9,8.6,1.9,"Detecção de defeitos em Python de sistemas ciberfísicos com LLM e ESBMC-Python",30,True,D),
 txt("s01_au",0.7,2.9,8.6,0.45,"Fernanda Alice Duarte",18,True,A),
 txt("s01_in",0.7,3.4,8.6,1.0,"Programa de Pós-Graduação em Informática (PPGINF), UFAM\nPGENE601, Prof. Lucas C. Cordeiro\n1 de dezembro de 2026",14,False,M)],0)

# 2 Roteiro
items=["Problema e perguntas de pesquisa","Trabalhos relacionados","Pipeline e um exemplo real","Dados e método de avaliação","Resultados (RQ1 a RQ5)","Ameaças à validade e conclusão"]
els=[]
for k,it in enumerate(items):
    col=k//3; row=k%3; x=0.7+col*4.5; y=1.5+row*1.05
    els.append({"id":f"s02_c{k}","type":"ellipse","x":x,"y":y,"w":0.5,"h":0.5,"fill":A,"text":str(k+1),"size":16,"bold":True,"color":"#FFFFFF","align":"CENTER"})
    els.append(txt(f"s02_i{k}",x+0.7,y+0.02,3.6,0.5,it,16))
add("s02",els,2,"Roteiro")

# 3 Problema
cards=[("LLM","Aponta a função e a expressão suspeita, mas sem prova de que o erro ocorre"),
       ("Verificação formal","Prova a violação com um contraexemplo, mas é difícil de aplicar a Python, linguagem dinâmica"),
       ("Análise estática","mypy e Pylint são o padrão em Python; em CPS, a verificação de código costuma se limitar a ela")]
els=[]
for k,(h,b) in enumerate(cards):
    x=0.5+k*3.05
    els.append({"id":f"s03_k{k}","type":"round_rect","x":x,"y":1.4,"w":2.85,"h":2.3,"fill":T})
    els.append(txt(f"s03_h{k}",x+0.15,1.55,2.55,0.45,h,18,True,A))
    els.append(txt(f"s03_b{k}",x+0.15,2.05,2.55,1.5,b,14))
els.append(txt("s03_p",0.5,4.0,9,0.9,"Proposta: o LLM levanta a hipótese, o ESBMC-Python tenta provar e o CPython confirma que o erro acontece no código original",16,True,D))
add("s03",els,3,"Um LLM aponta suspeitas, mas não prova que o erro acontece")

# 4 RQs
rows=[["","Pergunta"],
 ["RQ1","Em quantos dos 47 defeitos o pipeline reproduz o erro e o ESBMC confirma?"],
 ["RQ2","Como o resultado se compara ao mypy, ao Pylint e aos testes dos PRs?"],
 ["RQ3","Que mudanças no pipeline foram necessárias e o que cada uma mudou?"],
 ["RQ4","Que defeitos reais o pipeline ajudou a encontrar em projetos de terceiros?"],
 ["RQ5","Que limitações do ESBMC-Python apareceram?"]]
add("s04",[{"id":"s04_tb","type":"table","x":0.5,"y":1.35,"w":9,"size":15,"rows":rows,"header":True,"col_widths":[0.9,8.1],"col_align":["START","START"]}],4,"Cinco perguntas de pesquisa guiam a avaliação")

# 5 Correlatos
rows=[["Trabalho","Código","Como verifica","Diferença"],
 ["PyVeritas (2025)","Python","LLM traduz para C; CBMC","defeitos injetados"],
 ["Agentic Model Checking (2026)","C e Rust","LLM especifica; CBMC, ESBMC ou Kani","não trata Python"],
 ["Model-Bench (2026)","Python","LLM escreve modelo formal","programas de exercício"],
 ["Zampetti et al. (2022)","CPS","caracteriza bugs reais","não detecta"],
 ["Iavich et al. (2026)","CPS","revisão de análise estática","não trata Python"],
 ["Este trabalho","Python de CPS","ESBMC-Python direto e CPython","defeitos reais"]]
add("s05",[{"id":"s05_tb","type":"table","x":0.5,"y":1.3,"w":9,"size":13,"rows":rows,"header":True,"col_widths":[2.6,1.4,3.0,2.0],"col_align":["START","START","START","START"]}],5,"Entre os trabalhos lidos, nenhum verifica Python de CPS diretamente")

# 6 Pipeline (imagem adicionada à parte)
add("s06",[txt("s06_b",6.9,1.4,2.6,3.6,"Cinza: etapas com LLM\n\nO LLM devolve só os tipos das entradas, em JSON; o programa de teste é gerado sem LLM\n\nConfirmado: o ESBMC aponta a exceção e o CPython a reproduz no código original",14,False,D)],6,"O LLM propõe, o ESBMC verifica e o CPython confirma")

# 7 Exemplo
add("s07",[
 {"id":"s07_code","type":"rect","x":0.5,"y":1.3,"w":9,"h":0.75,"fill":T,"text":"return self.mode != 'INITIALISING' and self.gps_0.fix_type > 1 and ...","size":14,"color":D},
 {"id":"s07_tb","type":"table","x":0.5,"y":2.25,"w":9,"size":13,"rows":[
   ["Etapa","Saída real na rodada de referência"],
   ["Detecção (LLM)","fix_type pode ser None; None > 1 levanta TypeError"],
   ["Tipos (LLM, JSON)","\"self.gps_0.fix_type\": \"Optional[int]\""],
   ["ESBMC","uncaught exception: TypeError"],
   ["CPython","TypeError: '>' not supported between NoneType and int"],
   ["Veredito","Confirmado; o PR #890 corrigiu esse defeito"]],
  "header":True,"col_widths":[2.2,6.8],"col_align":["START","START"]}],7,"Exemplo: o TypeError do DroneKit confirmado do início ao fim")

# 8 Dados e método
nums=[("47","defeitos com correção aceita"),("21","projetos Python de CPS"),("3","rodadas: 16, 28 e 29/11")]
els=[]
for k,(v,l) in enumerate(nums):
    y=1.3+k*1.2
    els.append(txt(f"s08_v{k}",0.5,y,1.4,1.0,v,40,True,A))
    els.append(txt(f"s08_l{k}",2.0,y+0.15,2.8,0.8,l,15))
els.append(txt("s08_b",5.0,1.35,4.5,3.6,"Protocolos: MAVLink, CAN, UDS, Modbus, OPC UA, MQTT, GNSS, serial, GPIO e ROS 2\nModelo: Claude Sonnet 5.5; ESBMC 8.6.0\nComparação: mypy 2.1.0, Pylint 4.1.4 e testes dos PRs\nVarredura exploratória em 17 repositórios\nOs 47 também serviram para ajustar o pipeline",14,bullets=True,space_below=8))
add("s08",els,8,"47 defeitos reais de 21 projetos, avaliados em três rodadas")

# 9 RQ1
add("s09",[
 {"id":"s09_tb","type":"table","x":0.5,"y":1.3,"w":5.2,"size":14,"rows":[
   ["Rodada","Hipótese na função","Reproduzido","Confirmado"],
   ["16/11","47","13","8"],["28/11","46","11","7"],["29/11","47","11","8"]],
  "header":True,"col_widths":[1.0,1.8,1.25,1.15],"col_align":["START","END","END","END"]},
 txt("s09_big",6.0,1.25,3.5,0.8,"20 de 47",36,True,A),
 txt("s09_bl",6.0,2.05,3.5,0.7,"pararam antes da verificação (16/11)",14,True),
 txt("s09_br",6.0,2.8,3.5,1.6,"9: tipo não inferido\n7: construção não suportada\n2: biblioteca externa\n2: falha do ESBMC",14,bullets=True,space_below=4),
 txt("s09_note",0.5,3.4,5.2,1.6,"Reproduzido: o CPython levanta a exceção esperada. Confirmado: o ESBMC também a prova. A contagem por função não mede localização, pois todas as funções analisadas tinham defeito.",14,False,M)],9,"RQ1: o ESBMC confirmou 7 ou 8 dos 47 defeitos nas três rodadas")

# 10 RQ2
add("s10",[
 {"id":"s10_tb","type":"table","x":0.5,"y":1.3,"w":4.9,"size":13,"rows":[
   ["Método","Defeitos (de 47)"],["mypy, padrão","2"],["mypy, --check-untyped-defs","5 (3 descrevem)"],
   ["Pylint, padrão","8 (3 descrevem)"],["Testes dos PRs (11 com teste)","10"],["Pipeline, reproduzido","13"],["Pipeline, confirmado","8"]],
  "header":True,"col_widths":[3.0,1.9],"col_align":["START","END"]},
 txt("s10_v1",5.8,1.25,3.7,0.75,"9 de 13",28,True,A),
 txt("s10_l1",5.8,1.95,3.7,0.9,"reproduzidos pelo pipeline não apontados pelo mypy, pelo Pylint nem pelos testes",14),
 txt("s10_v2",5.8,2.9,3.7,0.75,"5 de 6",28,True,A),
 txt("s10_l2",5.8,3.6,3.7,1.3,"acertos das estáticas não reproduzidos pelo pipeline; em 4, o LLM apontou a expressão certa e o ESBMC parou",14)],10,"RQ2: o pipeline e as ferramentas estáticas acertaram defeitos diferentes")

# 11 RQ3
cards=[("34 → 44","de 50 funções localizadas com o prompt escolhido no BugsInPy, antes dos 47"),
       ("Só tipos","o programa de teste escrito pelo LLM gerava confirmações inválidas; o LLM passou a dar só os tipos"),
       ("1 de 8","confirmados dependeu do self-healing; tipos, reparo e self-healing somaram 507 de 560 chamadas")]
els=[]
for k,(h,b) in enumerate(cards):
    x=0.5+k*3.05
    els.append({"id":f"s11_k{k}","type":"round_rect","x":x,"y":1.4,"w":2.85,"h":3.2,"fill":T})
    els.append(txt(f"s11_h{k}",x+0.15,1.6,2.55,0.7,h,26,True,A))
    els.append(txt(f"s11_b{k}",x+0.15,2.4,2.55,2.0,b,14))
add("s11",els,11,"RQ3: o prompt aumentou a localização; o self-healing rendeu pouco")

# 12 RQ4
add("s12",[
 {"id":"s12_tb","type":"table","x":0.5,"y":1.3,"w":4.4,"size":14,"rows":[
   ["Hipóteses nas varreduras","169"],["com veredito do ESBMC","36"],["  confirmadas","12"],["erro só no CPython","26"],["só com o LLM","107"]],
  "header":True,"col_widths":[3.2,1.2],"col_align":["START","END"]},
 txt("s12_b",5.3,1.3,4.2,3.4,"13 issues em projetos de terceiros, mais 1 de busca manual\nOrigem: 3 do ESBMC, 1 do CPython e 9 de hipóteses do LLM conferidas à mão\n6 fechadas em 25/11; 1 corrigida por PR da autora no pymodbus\nReprodução posterior no ESBMC: erro achado sozinho em 4, assert confirmado em 7",14,bullets=True,space_below=8),
 txt("s12_note",0.5,4.5,9,0.5,"Sem gabarito, a varredura não mede precisão; cada achado foi conferido à mão antes de virar issue.",12,False,M)],12,"RQ4: as varreduras levaram a 13 issues em projetos de terceiros")

# 13 RQ5
add("s13",[
 {"id":"s13_tb","type":"table","x":0.5,"y":1.3,"w":5.4,"size":13,"rows":[
   ["Grupo de issue no ESBMC","Issues"],["Falha do próprio ESBMC","11"],["Erro de execução não detectado","11"],["Construção de Python recusada","10"],
   ["Semântica modelada de forma incorreta","6"],["Falso alarme","3"],["Contraexemplo sem a entrada","1"]],
  "header":True,"col_widths":[4.3,1.1],"col_align":["START","END"]},
 txt("s13_v1",6.3,1.3,3.2,0.8,"42 issues",32,True,A),
 txt("s13_l1",6.3,2.05,3.2,0.5,"39 fechadas em 25/11",14),
 txt("s13_v2",6.3,2.7,3.2,0.8,"6 PRs",32,True,A),
 txt("s13_l2",6.3,3.45,3.2,0.5,"da autora, integrados",14),
 txt("s13_note",6.3,4.0,3.2,1.0,"44 de 169 hipóteses das varreduras pararam em construção não suportada",14,False,M)],13,"RQ5: os limites do ESBMC-Python viraram 42 issues e 6 PRs")

# 14 Ameaças
add("s14",[txt("s14_b",0.5,1.35,9,3.6,
 "Os 47 defeitos serviram para ajustar o pipeline; não há conjunto independente\nUm único LLM nos 47 defeitos; três rodadas mostram a variação, mas não a medem\nA contagem por função não mede localização\nA leitura das mensagens e a conferência das issues foram feitas por uma pessoa\nAs varreduras não têm gabarito e não medem precisão",16,bullets=True,space_below=10)],14,"Os resultados são de desenvolvimento e de um único modelo")

# 15 Conclusão
add("s15",[
 txt("s15_h1",0.5,1.3,4.3,0.45,"O que o estudo mostrou",18,True,A),
 txt("s15_b1",0.5,1.8,4.3,3.2,"O ESBMC confirmou 7 ou 8 dos 47 defeitos, a maioria fora do alcance do mypy e do Pylint\nO gargalo é levar a hipótese ao ESBMC: 20 dos 47 pararam antes\n13 issues em terceiros, 42 issues e 6 PRs no ESBMC-Python",14,bullets=True,space_below=8),
 txt("s15_h2",5.2,1.3,4.3,0.45,"Trabalhos futuros",18,True,A),
 txt("s15_b2",5.2,1.8,4.3,3.2,"Programa de teste em versões mais simples até o ESBMC aceitar\nMensagens do mypy e do Pylint como pista para o LLM\nDefeitos de resultado errado, sem exceção\nDefeitos não usados no ajuste do pipeline",14,bullets=True,space_below=8)],15,"Conclusão e trabalhos futuros")

# 16 Perguntas
add("s16",[
 txt("s16_t",0.7,1.6,8.6,0.9,"Obrigada. Perguntas?",36,True,D),
 txt("s16_l",0.7,2.8,8.6,0.5,"github.com/feralice/llm-esbmc-pipeline",16,False,A),
 txt("s16_a",0.7,3.4,8.6,0.5,"Fernanda Alice Duarte  |  PPGINF/UFAM",14,False,M)],0)

json.dump({"slides":slides},open("spec.json","w"),ensure_ascii=False,indent=1)
print(len(slides),"slides")
