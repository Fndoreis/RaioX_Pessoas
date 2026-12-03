# Raio-X PF (nome provisório) — planejamento inicial

> Documento de trabalho, versão 0.1 (29/11/2026). Ainda não há código.
> O projeto irmão "Raio-X Fundos PF" (`RaioX_PF`) serve só de consulta: a estrutura dele (ciclo automático, prévia, publicação por botão, leitura do mês escrita pelos autores, uma fonte em cada número) pode ser reaproveitada.

---

## 1. Pergunta central (escolhida)

**"O brasileiro está investindo ou se endividando?"**

> Até 02/12/2026 a pergunta era "O brasileiro está poupando, investindo ou se endividando?". Mudou a pedido do sócio (DEC-036).

A 1ª versão só mostra o que ajuda a responder essa pergunta. O que não ajuda (Pix, juros por modalidade, apostas, golpes) fica para versões futuras.

A resposta é montada em dois blocos, sempre na mesma ordem (DEC-036):

| Bloco | O que mostra |
|---|---|
| **Dívidas** | Tamanho da dívida, quanto da renda ela consome e quanto está atrasado |
| **Investimentos** | Quanto as pessoas físicas têm investido, inclusive na poupança, e onde; quantas investem (Tesouro Direto, fundos, B3) |
| **Contexto** | Renda real e inflação, para separar o efeito de "ganhou menos" do de "gastou mais" |

Ressalva importante: **não existe uma série mensal oficial de "taxa de poupança das famílias"**. Cada bloco responde por indicadores aproximados, e o painel precisa dizer isso com clareza.

## 2. Público e formato (escolhidos)

- **Atualização (29/11/2026, DEC-007):** a **v1 é interna**, só para os sócios. O público geral e a imprensa serão o alvo da fase aberta, a ser decidida depois.
- **Leitor principal (fase aberta):** público geral e imprensa. Linguagem simples, sem jargão. Cada número traz a fonte e a data de referência.
- **Frequência:** **edição mensal** com os dados automáticos (Banco Central, IBGE, Tesouro e CVM) e **camada de contexto trimestral**, digitada à mão (B3, Serasa, CNC e ANBIMA).
- **Formato provável:** painel público no mesmo modelo do Raio-X Fundos PF (GitHub Pages), com uma "leitura do mês" escrita pelos autores. Se terá painel interno na Cloudflare, ainda está em aberto (ver seção 5).

## 3. Inventário de fontes

Legenda — **Natureza:** **R** = registro administrativo (conta todo mundo que está no cadastro); **P** = pesquisa por amostra (estima a partir de entrevistas). R e P **não** se comparam diretamente.

### 3.1 Fontes abertas e automáticas

| Fonte | O que oferece | Periodicidade e defasagem | Recorte | Acesso | Natureza | Termos de uso |
|---|---|---|---|---|---|---|
| **BCB: SGS, endividamento e comprometimento de renda** | Dívida das famílias ÷ renda de 12 meses ([29037](https://dadosabertos.bcb.gov.br/dataset/29037-endividamento-das-familias-com-o-sistema-financeiro-nacional-em-relacao-a-renda-acumulada-dos)); a mesma razão sem crédito imobiliário ([29038](https://dadosabertos.bcb.gov.br/dataset/29038-endividamento-das-familias-com-o-sistema-financeiro-nacional-exceto-credito-habitacional-em-r)); comprometimento de renda com o serviço da dívida ([29035](https://dadosabertos.bcb.gov.br/pt_BR/dataset/29035-comprometimento-de-renda-das-familias-com-o-servico-da-divida-com-o-sistema-financeiro-nacion)), com juros ([29033](https://dadosabertos.bcb.gov.br/dataset/29033-comprometimento-de-renda-das-familias-com-juros-da-divida-com-o-sistema-financeiro-nacional--)) e com amortização ([29036](https://dadosabertos.bcb.gov.br/dataset/29036-comprometimento-de-renda-das-familias-com-amortizacao-da-divida-com-o-sistema-financeiro-naci)) | Mensal; sai **até 8 semanas** após o mês | Só Brasil | API SGS (JSON/CSV) | R | ODbL (Open Data Commons) — [catálogo ODbL do portal](https://dadosabertos.bcb.gov.br/dataset/?license_id=odc-odbl) |
| **BCB: SGS, inadimplência PF** | % da carteira PF com atraso > 90 dias: total ([21084](https://dadosabertos.bcb.gov.br/dataset/21084-inadimplencia-da-carteira-de-credito---pessoas-fisicas---total)), recursos livres ([21112](https://dadosabertos.bcb.gov.br/dataset/21112-inadimplencia-da-carteira-de-credito-com-recursos-livres---pessoas-fisicas---total)) e direcionados (21145) | Mensal, desde mar/2011 | Só Brasil; por modalidade | API SGS | R | ODbL |
| **BCB: SGS, saldo de crédito PF** | Saldo da carteira de crédito às pessoas físicas | Mensal | Só Brasil; por modalidade | API SGS | R | ODbL. *Código da série a confirmar (provável 20541).* |
| **BCB: SCR.data** | Carteira, inadimplência e ativo problemático PF, com ~700 mil séries ([dataset](https://dadosabertos.bcb.gov.br/dataset/scr_data); [metodologia](https://www.bcb.gov.br/content/estabilidadefinanceira/scr/scr.data/scr_data_metodologia.pdf)) | Mensal, desde jun/2012; disponível ~30 dias após o fechamento | **UF**, ocupação PF (aposentado, autônomo, empresário, MEI, outros), **porte/renda**, modalidade. *Sem idade nem gênero.* | CSV no portal de dados abertos | R | ODbL. Atenção: a metodologia mudou em jan/2025 (ativo problemático). |
| **BCB: SGS, poupança** | Saldo da poupança SBPE + rural ([7836](https://dadosabertos.bcb.gov.br/dataset/7836-saldo-mensal-de-depositos-de-poupanca-sbpe-e-rural)); saldo no agregado M2 ([1835](https://dadosabertos.bcb.gov.br/dataset/1835-sgs)) | Mensal | Só Brasil | API SGS | R | ODbL. *A captação líquida não apareceu como série no SGS; a variação do saldo **inclui os rendimentos**, então não serve como captação. Confirmar a fonte (provavelmente o relatório mensal de poupança do BCB).* |
| **Tesouro Transparente: Investidores do Tesouro Direto** | Cadastro de todos os investidores desde 2002 ([dataset](https://www.tesourotransparente.gov.br/ckan/dataset/investidores-do-tesouro-direto); [dicionário](https://www.tesourotransparente.gov.br/ckan/dataset/48a7fd9d-78e5-43cb-bcba-6e7dcaf2d741/resource/9243a43c-31cd-4984-8129-55768fb780f5/download/Investidores.pdf)). Colunas: data de adesão, estado civil, **gênero**, profissão, **idade**, **UF**, cidade, situação da conta (ativo/desativado), operou nos últimos 12 meses | Arquivo gerado todo mês; sai até o 5º dia útil | **UF, idade, gênero**, profissão | CSV anual (2026: ~410 MB; base completa: ~860 MB GZ) | R | ODbL. Os dados vêm de arquivos da B3, mas quem os publica é a STN, sob licença aberta. |
| **Tesouro Transparente: vendas, resgates e estoque do TD** | Fluxo de dinheiro entrando e saindo do Tesouro Direto | Mensal | A confirmar | CSV ([busca por tag](https://www.tesourotransparente.gov.br/ckan/dataset?tags=Tesouro+Direto)) | R | ODbL. *Conjuntos ainda não verificados um a um.* |
| **CVM: Perfil Mensal de fundos** | Número de cotistas por tipo de investidor (inclui PF varejo e PF private), por fundo ([dataset](https://dados.cvm.gov.br/dataset/fi-doc-perfil_mensal)) | Mensal | Só Brasil; por classe de fundo | CSV (`perfil_mensal_fi_AAAAMM.csv`) | R | Dados abertos CVM. O Raio-X Fundos PF já usa essa base: dá para **reaproveitar o tratamento** sem duplicar o painel. |
| **IBGE: PNAD Contínua (SIDRA)** | Rendimento médio real habitual, desocupação ([página da pesquisa](https://www.ibge.gov.br/estatisticas/sociais/trabalho/9173-pesquisa-nacional-por-amostra-de-domicilios-continua-trimestral.html)) | Trimestre móvel (mensal); trimestral para UF | **UF, sexo, idade** (em tabelas diferentes) | API SIDRA (`servicodados.ibge.gov.br`) | **P** (amostra domiciliar, mas é a estatística oficial) | Dado público, com citação da fonte. *Termos específicos da API não localizados; números das tabelas a confirmar (6389 e outras).* |
| **IBGE: IPCA (SIDRA)** | Inflação de 12 meses, usada para deflacionar valores | Mensal | Brasil e regiões metropolitanas | API SIDRA | R/índice | Idem |
| **BCB: Estatísticas do Pix** | Quantidade e valor de transações, inclusive PF, por município ([dataset](https://dadosabertos.bcb.gov.br/dataset/pix)) | Mensal, desde nov/2020 | Município, PF/PJ | API OData | R | ODbL. **Fora da 1ª versão**: Pix não responde à pergunta central. |

### 3.2 Camada de contexto manual (digitada à mão, sempre com link)

| Fonte | O que oferece | Periodicidade | Recorte | Acesso | Natureza | Termos de uso |
|---|---|---|---|---|---|---|
| **B3: Perfil pessoa física** e relatório trimestral "Uma análise da evolução dos investidores na B3" | Número de investidores PF, saldo mediano, perfil por gênero, idade e UF ([página](https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/consultas/mercado-a-vista/perfil-pessoas-fisicas/perfil-pessoa-fisica/)) | Mensal (página) / trimestral (relatório) | Gênero, idade, UF | Página web; PDF com números em imagem | R | **Proíbe coleta automatizada, inclusive por IA.** Só entra digitado à mão, com a fonte citada. O relatório do 3T26 tem erros de revisão (ex.: "R$ 81 milhões" de investidores; saldo mediano +4% numa página e −9% em outra): **conferir cada número antes de usar**. O simulador "A Grana do Vizinho" foi descartado. |
| **Serasa: Mapa da Inadimplência** | Nº de inadimplentes (negativados), % da população adulta, dívida média, perfil ([página](https://www.serasa.com.br/limpa-nome-online/blog/mapa-da-inadimplencia-e-renogociacao-de-dividas-no-brasil/); [imprensa](https://www.serasa.com.br/imprensa/10-anos-do-mapa-de-inadimplencia/)) | Mensal; série desde 2016 | **UF, faixa etária, gênero**, setor credor | Página web e releases | R (base privada de birô de crédito) | Empresa privada com interesse comercial (Limpa Nome). Citar como "segundo a Serasa". *Termos de reprodução não localizados; não automatizar.* |
| **CNC: PEIC** | % de famílias endividadas, com contas em atraso e sem condição de pagar | Mensal | Brasil; faixas de renda (até 10 SM / acima); capitais | PDF / release | **P** (amostra nas capitais) | Uso com citação. Conferir os números no PDF da CNC, não na imprensa (há divergência entre veículos). |
| **ANBIMA: Boletim de Varejo e Private** | Saldo investido pelas PF (R$ 9,1 tri no 1º sem/26), por segmento ([release](https://www.anbima.com.br/pt_br/noticias/investimentos-das-pessoas-fisicas-crescem-6-4-e-somam-r-9-1-trilhoes-no-1-semestre-de-2026.htm)) | Semestral | Segmento (varejo, alta renda, private), produto; regiões | Release + ANBIMA Data | R (dado declarado pelas instituições) | Uso com citação. *Verificar se o ANBIMA Data permite exportação e reuso.* |
| **ANBIMA: Raio X do Investidor Brasileiro** | % que investe, reserva de emergência, produtos usados ([página](https://www.anbima.com.br/pt_br/especial/raio-x-do-investidor-brasileiro.htm)) | **Anual** (9ª edição: abr/2026, campo nov-dez/2025, 5.832 entrevistas) | Idade, gênero, classe, região | PDF | **P** | Uso com citação. **Conflito de nome** com o projeto (ver seção 5). |
| **BCB: Relatório de Cidadania Financeira / endividamento de risco** | Pessoas em endividamento de risco, recortes por idade e renda ([RCF 2025](https://www.bcb.gov.br/content/cidadaniafinanceira/documentos_cidadania/RIF/relatorio_de_cidadania_financeira_2025.pdf); [série Cidadania 8](https://aprendervalor.bcb.gov.br/content/cidadaniafinanceira/documentos_cidadania/serie_cidadania/serie_cidadania_financeira_8_endividamento_risco_2ed.pdf)) | Irregular / anual | **Idade**, renda, gênero, raça | PDF | R | Público, com citação. É a única fonte oficial com **idade** para o endividamento. |
| **Febraban: Observatório Febraban** (com Ipespe) | Percepção sobre finanças, endividamento declarado (39% em jun/2025) ([PDF jul/2025](https://cmsarquivos.febraban.org.br/Arquivos/documentos/PDF/observatorio%20julho%202025.pdf)) | Irregular; o tema muda a cada edição | Região, renda, idade | PDF | **P** | Uso com citação. **Fora da 1ª versão**: o tema não é fixo e não forma série. |

## 4. Indicadores da 1ª versão (15)

### 4.1 Automáticos (10)

| # | Bloco | Indicador | Fonte | Recorte na v1 |
|---|---|---|---|---|
| A1 | Endividando | Endividamento das famílias ÷ renda de 12 meses (com e sem imobiliário) | BCB SGS 29037 / 29038 | Brasil |
| A2 | Endividando | Comprometimento de renda com o serviço da dívida | BCB SGS 29035 *(confirmar a versão com ajuste sazonal)* | Brasil |
| A3 | Endividando | Inadimplência PF > 90 dias (total e recursos livres) | BCB SGS 21084 / 21112 | Brasil |
| A4 | Endividando | Inadimplência e saldo PF **por UF** e por faixa de renda | BCB SCR.data | **UF**, renda, ocupação |
| A5 | Endividando | Saldo de crédito PF, em termos reais | BCB SGS *(código a confirmar)* + IPCA | Brasil |
| A6 | Poupando | Saldo real da poupança e captação líquida do mês | BCB SGS 7836 + fonte da captação *(a confirmar)* | Brasil |
| A7 | Investindo | Investidores ativos no Tesouro Direto e novos no mês | Tesouro Transparente | **UF, idade, gênero** |
| A8 | Investindo | Cotistas PF (varejo) em fundos | CVM Perfil Mensal | Brasil |
| A9 | Contexto | Rendimento médio real habitual | IBGE PNAD Contínua | Brasil; **UF, sexo e idade** no trimestre |
| A10 | Contexto | IPCA de 12 meses (deflator de todos os valores) | IBGE SIDRA | Brasil |

### 4.2 Manuais (5) — atualizados por trimestre, digitados com link

| # | Bloco | Indicador | Fonte | Natureza |
|---|---|---|---|---|
| M1 | Endividando | % de famílias endividadas e com contas em atraso | CNC PEIC | P |
| M2 | Endividando | Nº e % de adultos negativados, por UF, idade e gênero | Serasa Mapa da Inadimplência | R (privado) |
| M3 | Investindo | Nº de investidores PF na B3 (total e por gênero e idade) | B3, digitado à mão | R |
| M4 | Investindo | Volume e contas das PF por produto, segmento e região (mensal) | ANBIMA, Estatísticas de Varejo e de Private (planilha baixada pelo sócio) | R (declarado) |
| M5 | Contexto anual | % que investe e % sem reserva de emergência | ANBIMA Raio X do Investidor | P |
| M6 | Endividando | Pessoas em endividamento de risco (nº e % dos devedores) | BCB, Relatório de Estabilidade Financeira ([REF out/2026](https://www.bcb.gov.br/content/publicacoes/ref/202610/RELESTAB202610-refPub.pdf)); provavelmente semestral, a confirmar | R |

> M6 acrescentado em 29/11/2026 (DEC-020). A v1 passa a ter 16 indicadores, com aprovação expressa do sócio.

Regra de exibição: **todo número de pesquisa (P) leva um selo "pesquisa por amostra"**, com período de campo e tamanho da amostra, e **nunca fica no mesmo gráfico** que um número de registro (R).

## 5. Riscos e decisões em aberto

### Riscos

1. **A pergunta é maior que os dados.** *(Atenuado em 02/12/2026, DEC-036: a poupança entrou em Investimentos.)* Não há série mensal de poupança das famílias. "Poupando" depende de saldo e captação da poupança mais o fluxo de investimento: é uma aproximação, e o painel precisa dizer isso.
2. **Comparar o que não se compara.** Endividamento do BCB (dívida ÷ renda), CNC (% de famílias que se dizem endividadas) e Serasa (CPFs negativados) medem coisas diferentes. Os números parecem contraditórios (ex.: CNC ~82% de famílias "endividadas" contra 39% na Febraban). É preciso explicar a diferença, ou o leitor vai concluir que uma fonte está errada.
3. **Defasagens diferentes.** O endividamento do BCB sai até 8 semanas depois; SCR.data ~30 dias; PNAD em trimestre móvel; ANBIMA semestral. Cada número precisa mostrar o **mês de referência**, não o mês da edição.
4. **Recortes desiguais.** Idade e gênero só existem no Tesouro Direto, PNAD, Serasa, B3 e nos relatórios do BCB. O crédito por UF (SCR.data) não tem idade nem gênero. Um "retrato por estado, idade e gênero" completo não fecha só com fontes automáticas.
5. **B3.** Coleta automatizada proibida, inclusive por IA. Relatório com erros de revisão. Tudo à mão, com conferência dupla.
6. **Serasa** é empresa privada com interesse comercial na inadimplência. Os termos de reprodução não foram localizados. Usar só como contexto, com atribuição clara.
7. **Volume do Tesouro Direto.** O CSV anual tem ~410 MB. O ciclo no GitHub Actions precisa baixar, agregar e descartar, sem versionar o arquivo bruto.
8. **ODbL.** A licença do BCB e do Tesouro exige atribuição e, para bases derivadas publicadas, compartilhamento nos mesmos termos. Definir como cumprir isso (ex.: publicar os agregados com a mesma licença).
9. **Mudanças de metodologia.** SCR.data mudou em jan/2025 e a CVM se adaptou à Resolução 175. Quebras de série precisam de nota no gráfico.
10. **Virar catálogo.** 15 indicadores já é o teto. Qualquer novo precisa responder à pergunta central ou espera a v2.

### Decisões em aberto

| # | Decisão | Opções / observação |
|---|---|---|
| D1 | **Nome definitivo** | "Raio-X PF" confunde com o "Raio X do Investidor Brasileiro" da ANBIMA e com o "Raio-X Fundos PF". Ideias para avaliar: "Termômetro do Bolso", "Bolso Brasileiro", "Painel do Bolso". |
| D2 | Como apresentar a resposta | Um veredito do mês ("mais dívida que poupança") escrito pelos autores, ou só os três blocos, sem síntese? Um índice-resumo foi descartado por ora. |
| D3 | Dia de publicação | Depende da última fonte automática do mês (o endividamento do BCB pode atrasar a edição). |
| D4 | Painel interno na Cloudflare | Reaproveitar o modelo do Raio-X Fundos PF (Pages + Access + KV para prévia e botão) ou começar só com o painel público? |
| D5 | Relação com o Raio-X Fundos PF | Painel separado que linka para o outro, ou seção nova dentro do mesmo site? |
| D6 | Quem digita a camada manual e quando | Definir responsável e calendário trimestral, com conferência por uma segunda pessoa. |
| D7 | Fontes ainda a confirmar | Código SGS do saldo de crédito PF; fonte da captação líquida da poupança; tabelas SIDRA; datasets de vendas e resgates do TD; termos da Serasa e do ANBIMA Data. |
| D8 | Repositório git | A pasta ainda não é um repositório. Criar (e se será público ou privado) depende do OK dos sócios. |

---

*Fontes verificadas na web em 29/11/2026. Números citados aqui são exemplos para dimensionar o projeto, não dados do painel.*

## Resolvido (30/11/2026): ampliar o bloco Investindo (DEC-029, protótipo v0.7)

Pedido do sócio: incluir fundos (com os critérios do Raio-X Fundos PF), ações (B3), CDB, poupança, LCI, LCA e outros, usando também as estatísticas de Varejo e Private da ANBIMA. Levantado até agora:
- **Fundos:** ~~reaproveitar o universo do Raio-X Fundos PF~~. **Decisão do sócio em 30/11/2026:** não usar os cortes do Raio-X Fundos PF; como o painel só trabalha com dados consolidados, vale o volume de fundos das pessoas físicas publicado pela ANBIMA (Varejo e Private).
- **ANBIMA Varejo e Private:** volume das pessoas físicas por produto (títulos públicos, ações, CDB, LCI, LCA, CRI/CRA, debêntures, fundos, ETFs) e por segmento (varejo tradicional, alta renda, private). O último comunicado é de 03/09/2026, com referência jun/2026 (R$ 9,1 tri). Não há recorte por UF. Publicação **mensal** (informado pelo sócio em 30/11/2026). O portal data.anbima.com.br proíbe acesso automatizado e usa reCAPTCHA: os arquivos são baixados **pelo sócio** e salvos em `dados_manuais/anbima/varejo/` e `dados_manuais/anbima/private/`; o agente só lê os arquivos locais.
- **Termos da ANBIMA (versão de 01/07/2026):** permitem reproduzir conteúdo público com crédito, sem alterar os dados e com a isenção de responsabilidade; **proíbem coleta automatizada** (spider ou mineração de dados). Consequência: a ANBIMA entra na **camada manual** (digitada pelo sócio), como a B3.
- **B3:** o RaioX_PF guarda uma base do "Radar do Investidor" baixada à mão (alocação por região, gênero e idade em Tesouro, fundos/FII/ETF, ações/BDR, CDB/RDB e outros de renda fixa). Também entra na camada manual (DEC-014).
- **Poupança (saldo):** BCB, via SGS (código a confirmar na Etapa 6).
- Feito: aba Investindo redesenhada com os números reais de set/2026 (R$ 9,47 tri; varejo tradicional R$ 3,04 tri, alta renda R$ 3,53 tri, private R$ 2,90 tri); DEC-029; SPEC v0.6 (M4, RN23, H19). Para a Etapa 6: como o pipeline lê as planilhas (a lógica de extração do protótipo serve de base) e o código SGS da poupança.
