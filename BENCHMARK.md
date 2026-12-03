# BENCHMARK — Raio-X PF (nome provisório)

> Etapa 3 (Discovery e benchmark) do AF3-Planejador, versão 0.1, 29/11/2026.
> Rótulos: **[F]** fato verificado na fonte citada · **[I]** interpretação do Planejador · **[H]** hipótese a validar.
> A pesquisa foi feita por buscas na web em 29/11/2026. Os painéis interativos **não foram abertos nem navegados**; a descrição deles vem das páginas oficiais e de matérias. Onde só há matéria de imprensa, isso está indicado.

## 1. Referências analisadas

### 1.1 Internacionais

| Referência | O que é | Pontos fortes | Limitações | Fonte |
|---|---|---|---|---|
| **NY Fed — Quarterly Report on Household Debt and Credit** | Relatório trimestral sobre dívida das famílias nos EUA: saldo total, por modalidade e inadimplência. Seções em gráficos interativos e PDF para baixar | [F] Edição do 3T26 saiu em 10/11/2026, com dívida total recorde de US$ 19,105 tri. [F] Mesmas seções toda edição; release curto com a manchete do trimestre. [F] Avisa quebras de série (troca do score de crédito para VantageScore 4.0 no 1T26) | [I] Mostra só dívida, não poupança nem investimento. [I] Uma única base (birô Equifax) dá coerência, mas não permite cruzar com renda | [release 3T26](https://www.newyorkfed.org/newsevents/news/research/2026/20261110); [PDF 3T26](https://www.newyorkfed.org/medialibrary/interactives/householdcredit/data/pdf/hhdc_2026q3.pdf) |
| **Fed — SHED (Economic Well-Being of U.S. Households)** | Pesquisa anual por amostra sobre o bem-estar financeiro das famílias | [F] Um indicador-símbolo fácil de lembrar: 63% pagariam uma despesa inesperada de US$ 400 com dinheiro (2025, igual a 2024). [F] Período de campo informado (out/2025) | [F] Anual. [I] Por ser pesquisa, não se soma a registros administrativos; o próprio Fed a publica separada do relatório de dívida | [sumário executivo](https://www.federalreserve.gov/publications/2026-economic-well-being-of-us-households-in-2025-executive-summary.htm); [página SHED](https://www.federalreserve.gov/consumerscommunities/shed.htm) |
| **Fed — Distributional Financial Accounts (DFA)** | Distribuição trimestral da riqueza das famílias desde 1989, com gráficos interativos, tabelas e CSV | [F] Recortes por renda, **idade, geração**, escolaridade e raça. [F] Dados brutos para baixar | [F] Revisões grandes para trás quando a pesquisa-base muda (SCF, out/2023). [I] Exige uma base de patrimônio que o Brasil não tem em frequência trimestral | [visão geral](https://www.federalreserve.gov/releases/z1/dataviz/dfa) |
| **FCA — Financial Lives Survey (Reino Unido)** | Pesquisa grande e bienal sobre a vida financeira dos consumidores | [F] Métricas de resultado acompanhadas ao longo do tempo pela FCA. [I] Bom modelo de "resiliência financeira" como conceito | [F] Bienal (última edição completa de 2024, publicada em mai/2025). [I] Frequência baixa para um painel mensal | [principais achados 2024](https://www.fca.org.uk/publication/financial-lives/financial-lives-survey-2024-key-findings.pdf); [métricas FCA](https://www.fca.org.uk/data/fca-outcomes-metrics-2025-2030/consumers) |

### 1.2 Nacionais

| Referência | O que é | Pontos fortes | Limitações | Fonte |
|---|---|---|---|---|
| **BCB — séries de endividamento e comprometimento de renda** | Séries oficiais mensais (SGS 29037/29038/29035), comentadas na nota de Estatísticas Monetárias e de Crédito | [F] Oficiais, mensais, com API | [I] Não há painel que junte dívida, poupança e investimento. [F] Saem até 8 semanas depois do mês | [SGS 29037](https://dadosabertos.bcb.gov.br/dataset/29037-endividamento-das-familias-com-o-sistema-financeiro-nacional-em-relacao-a-renda-acumulada-dos); [nota jun/2026](https://www.bcb.gov.br/content/estatisticas/hist_estatisticasmonetariascredito/202606_Texto_de_estatisticas_monetarias_e_de_credito.pdf) |
| **BCB — Relatório de Estabilidade Financeira (endividamento de risco)** | Pessoas com pelo menos dois sinais de dificuldade: atraso acima de 90 dias, dívida acima de 50% da renda, uso de várias modalidades caras, renda restante abaixo da linha de pobreza | [F] 20,3 milhões em jun/2026, 17% dos devedores, alta de 75% em 5 anos (REF de 27/10/2026). [I] É o indicador oficial mais próximo de "aperto" no nível da pessoa | [H] Parece semestral (edições de maio e outubro); periodicidade não confirmada. [F] O número veio de matérias e do PDF do REF; a tabela não foi conferida | [REF out/2026](https://www.bcb.gov.br/content/publicacoes/ref/202610/RELESTAB202610-refPub.pdf); [matéria](https://sbtnews.sbt.com.br/noticia/economia/bc-endividamento-de-risco-avanca-75-em-cinco-anos) |
| **Febraban — Índice de Saúde Financeira do Brasileiro (I-SFB)** | Índice de 0 a 100 feito com apoio técnico do BCB, aplicado todo ano a cerca de 5 mil pessoas, mais uma calculadora individual | [F] Medido desde 2020. [I] A calculadora pessoal gera engajamento | [F] Valores de 2023 divergem entre materiais (56,2 e 57,2). [I] Índice composto, difícil de explicar e de auditar; anual | [I-SFB 2024 (Meu Bolso em Dia)](https://meubolsoemdia.com.br/Materias/indice-saude-financeira-2024); [boxe BCB](https://www.bcb.gov.br/content/publicacoes/boxe_relatorio_de_economia_bancaria/reb2023b9p.pdf) |
| **CNC — PEIC** | Pesquisa mensal: % de famílias endividadas e inadimplentes | [F] Mensal, manchete simples (82% endividadas em 2026). [I] Muito citada pela imprensa | [I] "Endividado" inclui quem só usa cartão de crédito em dia, o que infla a manchete. [F] A imprensa diverge sobre o mês do recorde | Ver planejamento.md, seção 3.2 |
| **Serasa — Mapa da Inadimplência** | Contagem mensal de CPFs negativados, com perfil | [F] Recortes por UF, idade e gênero; série de 10 anos. [I] Formato muito usado pela imprensa regional | [I] Base privada, com interesse comercial; sem dados abertos | Ver planejamento.md, seção 3.2 |
| **ANBIMA — Raio X do Investidor Brasileiro** | Pesquisa anual (Datafolha) sobre comportamento de investimento | [F] 9ª edição em abr/2026. [I] Marca forte e consolidada | [F] Anual. [I] **Usa o mesmo nome "Raio X"** | [página](https://www.anbima.com.br/pt_br/especial/raio-x-do-investidor-brasileiro.htm) |
| **"Monitor do endividamento"** (artigo acadêmico, Revista do CLAD) | Painel interativo com dados do SCR por ocupação, renda e modalidade | [F] Mostra que o endividamento muda muito conforme a ocupação e a renda (segundo o artigo) | [F] Painel **não acessado**: só o artigo foi lido. [I] Não é oficial; atualização incerta | [artigo](https://revista.clad.org/ryd/article/download/443/584/3693) |
| **Blog do IBRE/FGV** | Análises de economistas sobre endividamento | [I] Interpretação de qualidade e com contexto | [I] Texto, não série; sem regularidade | [post](https://blogdoibre.fgv.br/posts/precisamos-falar-sobre-o-endividamento-e-inadimplencia-das-familias) |

## 2. Análise crítica

### 2.1 O espaço está vazio?

[I] **Sim, para a pergunta escolhida.** Existem séries oficiais (BCB), pesquisas (CNC, ANBIMA, Febraban), contagens privadas (Serasa) e análises (IBRE). Nenhuma referência encontrada junta, **num só lugar e todo mês**, dívida, poupança e investimento das pessoas físicas, com uma leitura que responda "para onde está indo o dinheiro". O diferencial está em **juntar e interpretar**, não em gerar dados novos.

[I] **Alternativa de não desenvolver:** acompanhar à mão a nota do BCB, a PEIC e o Mapa da Serasa resolve o uso interno, mas não gera a série histórica própria nem a leitura consistente que a v1 quer validar. O custo de desenvolver é baixo, porque o padrão do Raio-X Fundos PF já existe. **Recomendação: desenvolver.**

### 2.2 O que adotar

| # | Prática | Inspirada em | Como aplicar |
|---|---|---|---|
| A1 | **Mesmas seções, na mesma ordem, toda edição**, com uma manchete do período | NY Fed | Veredito + Endividando + Poupando + Investindo, sempre iguais (DEC-018) |
| A2 | **Aviso de quebra de série** no gráfico | NY Fed (troca de score), DFA (revisões) | Nota fixa nas séries do SCR.data (jan/2025) e da CVM (Resolução 175) |
| A3 | **Pesquisa publicada à parte, com campo e amostra** | SHED vs. relatório de dívida do Fed | Selo "pesquisa por amostra" e nada de gráfico misto (já previsto em planejamento.md) |
| A4 | **Um número-símbolo fácil de lembrar** por bloco | SHED (US$ 400) | Ex.: "comprometimento de renda" em Endividando; "investidores ativos no TD" em Investindo. Escolher na Etapa 4 |
| A5 | **Dados para baixar** junto com o gráfico | DFA, NY Fed | CSV dos agregados da edição. Atende também à atribuição da ODbL |
| A6 | **Indicador de vulnerabilidade com critério explícito** | BCB, endividamento de risco | Candidato a indicador manual semestral (ver 2.5) |

### 2.3 O que evitar

| # | Armadilha | Visto em | Por quê |
|---|---|---|---|
| E1 | **Índice composto próprio** | I-SFB | Difícil de explicar, auditar e defender. Confirma a decisão de não ter índice-resumo (DEC-018) |
| E2 | **Manchete de "% endividados" sem definição** | Imprensa sobre a PEIC | 82% "endividados" inclui cartão pago em dia; sem definição, induz alarme. Toda manchete da leitura deve trazer o conceito |
| E3 | **Filtros demais** (vira catálogo) | Painéis do SCR | Até 700 mil séries no SCR.data. A v1 mostra só os recortes que respondem à pergunta (UF e renda) |
| E4 | **Comparar números de fontes diferentes como se medissem o mesmo** | CNC 82% × Febraban 39% | Já é o risco 2 do planejamento |
| E5 | **Depender de uma fonte que não é aberta** para a manchete | Serasa | O veredito do mês deve se apoiar só em fontes abertas e automáticas; Serasa e CNC entram como contexto |

### 2.4 Onde diferenciar

1. **A pergunta única e o veredito assinado.** Nenhuma referência nacional responde, todo mês, se o brasileiro está poupando, investindo ou se endividando. [I]
2. **Dívida e investimento lado a lado.** O NY Fed e o Monitor mostram só dívida; a ANBIMA, só investimento. [I]
3. **Fonte e mês de referência em cada número**, herdados do Raio-X Fundos PF. Nas referências nacionais, a data costuma ficar implícita. [I]
4. **Investidores por UF, idade e gênero com dado aberto do Tesouro Direto.** Hoje esse retrato só aparece em material da B3, que não pode ser coletado. [F] para as colunas da base; [I] para o diferencial.

### 2.5 Ajustes que proponho no escopo (dependem de aprovação; ver H3)

| Proposta | Motivo | Efeito na lista de 15 |
|---|---|---|
| P1 — **Trocar M1 (CNC PEIC) por "endividamento de risco" do BCB (REF)**, ou manter a PEIC só na leitura, sem número no painel | Indicador oficial, de registro e com critério explícito; evita a manchete inflada (E2). [H] Semestral, a confirmar | Total continua 15 |
| P2 — **Ter sempre um número-símbolo por bloco** (A4) | Facilita a leitura e a citação | Nenhum: escolhido entre os indicadores existentes |
| P3 — **CSV para baixar** em cada edição (A5) | Transparência e cumprimento da ODbL | Nenhum |

## 3. Viabilidade, riscos e custos (visão do benchmark)

- [I] **Viável** com fontes abertas e o padrão técnico do Raio-X Fundos PF. Infraestrutura cabe em R$ 50/mês; o rascunho de IA, em R$ 50/mês (estimativas a detalhar na Etapa 6).
- [I] Risco novo: o **REF do BCB** parece semestral. Usado como indicador, fica velho por até 6 meses e precisa mostrar a data de referência com destaque.
- [I] Risco confirmado: **nome**. "Raio X" já é marca da ANBIMA numa pesquisa sobre o mesmo público. Decidir antes da abertura ao público (H1).
