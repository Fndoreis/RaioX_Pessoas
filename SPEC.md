# SPEC — Raio-X PF (nome provisório), v1 interna

> Etapa 4 (planejamento funcional) do AF3-Planejador. **Versão 0.9, 02/12/2026**: mudança depois da aprovação, a pedido do sócio (DEC-036). São dois blocos sem gerúndio, **Dívidas** e **Investimentos**, e a poupança entra em Investimentos. A pergunta passa a ser "O brasileiro está investindo ou se endividando?". O número do mês de Investimentos é o total investido (M4, ANBIMA), e a captação manual da poupança sai da v1. Antes, versão 0.8, 02/12/2026: ajustes da autoverificação (Etapa 8) em H04, H05, H06 e H10. Antes, versão 0.7, 30/11/2026: fontes confirmadas na Etapa 6 (A5 = SGS 20541; A6 com o saldo real como número-símbolo e a captação manual opcional; A8, A9 e A10 com códigos), H09/H13/H17 ajustadas e RN07/RN11 detalhadas em [ARQUITETURA.md](ARQUITETURA.md) (DEC-031). Antes, versão 0.6: bloco Investimentos ampliado com a ANBIMA por produto, segmento e região (DEC-029; M4 redefinido, RN23, H19). Antes, versão 0.5: comparação de até 3 UFs na aba Por estado (DEC-028). Antes, versão 0.4 (29/11/2026): painel dividido em Visão geral e abas por bloco, e seletor de edição ‹ ano mês › (DEC-027). Antes, versão 0.3: v0.2 trouxe RN07/RN08 revistas e RN17–RN20 após o 1º parecer de UX; v0.3 traz o redesenho interativo pedido pelo sócio (DEC-024), H13/H14 revistas, RN21–RN22 e H18 (vídeo da edição), após o 2º parecer de UX (UX_PARECER.md).
> Base: [planejamento.md](planejamento.md) (fontes e indicadores), [DECISOES.md](DECISOES.md) (DEC-001 a DEC-021) e [BENCHMARK.md](BENCHMARK.md).
> Priorização **MoSCoW**: Must (obrigatória na v1), Should (importante; sai se apertar), Could (desejável), Won't (fora da v1).

## 1. Objetivo e critério de sucesso

Responder todo mês, para os sócios, à pergunta **"O brasileiro está investindo ou se endividando?"** com dados abertos, uma fonte em cada número e uma leitura assinada.

**Sucesso da v1 (DEC-008):** 3 edições internas **seguidas** sem erro. Erro é um número diferente da fonte oficial na mesma data de referência, ou um número sem fonte ou link. Atingido o critério, os sócios decidem se abrem ao público.

## 2. Escopo

### 2.1 Dentro da v1

- Ciclo mensal automático que coleta as 10 fontes automáticas (A1–A10).
- Formulário para digitar os indicadores manuais M1–M3, M5 e M6, com conferência por IA; M4 (ANBIMA) lido das planilhas pelo comando local (H19).
- Cálculos: deflação, variações, agregados do Tesouro Direto por UF, idade e gênero.
- Checagem automática de qualidade e de variações atípicas.
- Rascunho da leitura do mês feito por IA, revisado e assinado pelo sócio.
- Prévia, publicação por botão e histórico de edições.
- Painel interno (Cloudflare Pages + Access): veredito, dois blocos (Dívidas e Investimentos) e contexto, com fontes, selos, notas e CSV.
- Registro de erros por edição e contador de edições seguidas sem erro.

### 2.2 Fora da v1 (Won't)

Painel público e marca; nome definitivo (H1); Pix; Observatório Febraban; perguntas do leitor respondidas por IA; índice-resumo; envio por Telegram ou LinkedIn; recorte por idade e gênero no crédito (o SCR.data não tem esses campos); qualquer coleta automática da B3; publicação de microdados; importação ou alteração do RaioX_PF (DEC-019).

## 3. Indicadores da v1 (16)

| ID | Bloco | Indicador | Fonte | Natureza | Tipo |
|---|---|---|---|---|---|
| A1 | Dívidas | Endividamento ÷ renda de 12 meses (com e sem imobiliário) | BCB SGS 29037/29038 | R | Auto |
| A2 | Dívidas | Comprometimento de renda com o serviço da dívida | BCB SGS 29035 | R | Auto |
| A3 | Dívidas | Inadimplência PF > 90 dias (total e recursos livres) | BCB SGS 21084/21112 | R | Auto |
| A4 | Dívidas | Inadimplência e carteira PF por UF e por faixa de renda | BCB SCR.data | R | Auto |
| A5 | Dívidas | Saldo real de crédito PF | BCB SGS 20541 + IPCA | R | Auto |
| A6 | Investimentos | Saldo real da poupança (sai antes da ANBIMA; inclui toda a poupança) | BCB SGS 7836 + IPCA | R | Auto |
| A7 | Investimentos | Investidores ativos e novos no Tesouro Direto, por UF, idade e gênero | Tesouro Transparente | R | Auto |
| A8 | Investimentos | Cotistas PF varejo em fundos | CVM, Perfil Mensal (`NR_COTST_PF_VAREJO`, `NR_COTST_PF_PB`) | R | Auto |
| A9 | Contexto | Rendimento médio real habitual | IBGE, PNAD Contínua (SIDRA 6390 Brasil; 5436 UF) | P | Auto |
| A10 | Contexto | IPCA de 12 meses | IBGE, SIDRA 1737 | Índice | Auto |
| M1 | Dívidas | % de famílias endividadas e em atraso | CNC PEIC | P | Manual |
| M2 | Dívidas | Nº e % de adultos negativados, por UF, idade e gênero | Serasa | R (privado) | Manual |
| M3 | Investimentos | Investidores PF na B3 | B3 (digitado à mão) | R | Manual |
| M4 | Investimentos | Volume investido pelas PF e nº de contas, por produto (12 grupos), segmento (varejo tradicional, alta renda, private) e região (SP, RJ, MG, ES, Sul, Centro-Oeste, Nordeste, Norte); mensal | ANBIMA, Estatísticas de Varejo e de Private (consolidado) | R (declarado) | Manual (planilha baixada pelo sócio, lida do disco) |
| M5 | Contexto anual | % que investe e % sem reserva de emergência | ANBIMA Raio X | P | Manual |
| M6 | Dívidas | Pessoas em endividamento de risco | BCB, REF | R | Manual |

**Números-símbolo (DEC-021, P2; DEC-036):**
- **Dívidas → A2** (comprometimento de renda).
- **Investimentos → M4, total investido** pelas pessoas físicas (ANBIMA, varejo e private, inclusive poupança; R$ 9,47 tri em set/2026). A série e a variação aparecem a partir do 2º mês de planilhas. Se a planilha do mês não for baixada, o número sai com o selo de defasagem (RN18).
- A7 (Tesouro Direto) vira uma seção do bloco Investimentos. A6 (saldo real da poupança) é um número oficial do bloco.

## 4. Regras de negócio

| ID | Regra |
|---|---|
| RN01 | Todo número exibido traz: valor, unidade, **fonte (nome + link)**, **data de referência**, data da coleta e natureza (R, P ou índice). |
| RN02 | Número de pesquisa (P) leva o selo "pesquisa por amostra", com período de campo e tamanho da amostra. **P e R nunca dividem o mesmo gráfico.** |
| RN03 | Valores em R$ são mostrados também em termos reais, deflacionados pelo IPCA até o mês de referência mais recente da edição, com a base informada. |
| RN04 | A edição recebe o nome do **mês de publicação** (AAAA-MM). Cada indicador mostra o último dado disponível com a sua própria data de referência. Nada de interpolar ou estimar dados faltantes. |
| RN05 | **B3 só por digitação manual.** Nenhum código, ciclo ou IA acessa domínios `b3.com.br`. Há teste automático que procura esses domínios no código. |
| RN06 | **A IA nunca publica.** Enquanto não for aprovado, o texto aparece como "rascunho gerado por IA". O texto publicado é assinado pelos sócios. |
| RN07 | A IA só recebe os **fatos do mês** (números, datas e fontes já calculados). Todo número **e todo mês de referência** citado na leitura precisa existir nos fatos; a validação automática roda enquanto o texto é editado e aponta, em texto visível, o que não tem correspondência. As regras de arredondamento, escala, unidade e datas estão em ARQUITETURA, 6.3; a mesma validação é refeita no servidor ao publicar. |
| RN08 | Checagem de qualidade. **Bloqueiam a assinatura e a publicação:** número ou mês na leitura sem correspondência nos fatos (RN07). **Bloqueiam a publicação:** número sem fonte ou link; número sem data de referência; falha de coleta de indicador automático sem nova coleta bem-sucedida nem justificativa registrada (nesse caso o indicador aparece como "indisponível nesta edição"); leitura não assinada ou alterada depois da assinatura. **Geram alerta (não bloqueiam):** variação atípica (limites por indicador em `config`, nunca no código); data de referência igual à da edição anterior; divergência entre número digitado e a conferência da IA. |
| RN09 | Erro de edição (DEC-008) é registrado com indicador, valor publicado, valor correto, fonte e data. Um erro **zera** o contador de edições seguidas sem erro. |
| RN10 | Microdados do Tesouro Direto **não são versionados nem publicados**: só agregados. Células com menos de 20 investidores aparecem como "< 20". |
| RN11 | Teto de IA em produção: **R$ 50/mês** (DEC-013). Se a estimativa de uma chamada levar o mês acima do teto, a chamada não acontece e o sócio é avisado. A estimativa é o pior caso (entrada contada + `max_tokens`), o acumulado fica em `custos/AAAA-MM.json` e o teto em reais, com o câmbio em `config` (ARQUITETURA, 6.2). |
| RN12 | Quebras de série ganham nota fixa no gráfico (SCR.data em jan/2025; CVM com a Resolução 175; outras que surgirem). |
| RN13 | A v1 só usa os recortes do SCR.data por **UF** e **faixa de renda/porte**. |
| RN14 | O M1 (PEIC) aparece sempre com a definição de "família endividada" da CNC ao lado (BENCHMARK, E2). |
| RN15 | O veredito do mês se apoia **só em indicadores de registro (R)**, inclusive o total investido da ANBIMA (M4, registro declarado pelas instituições). Pesquisas e fontes privadas servem de contexto (BENCHMARK, E5). |
| RN16 | Chaves e tokens ficam só nos segredos do GitHub e da Cloudflare, cadastrados pelo sócio. Nunca aparecem em código, log, prévia ou CSV. |
| RN17 | Variações aparecem em **cor neutra**, com seta e texto ("subiu 0,3 ponto percentual"). Não há cor de "bom" ou "ruim"; juízo de valor só no texto assinado. Rankings por UF usam uma cor só. (UX, achado 3) |
| RN18 | **Defasagem.** Cada indicador tem frequência (mensal, trimestral, semestral, anual) e limite de idade em `config` (padrão: 3, 4, 7 e 13 meses). Acima do limite, o indicador ganha o selo "dado de X meses atrás" e gera alerta na prévia. (UX, achado 8) |
| RN19 | **Janela da edição.** A edição mostra, junto do veredito, o intervalo de referência dos indicadores de registro (ex.: "dados de nov/2026 a jan/2027"). Nenhum texto pode sugerir que os dados são do mês da edição. (UX, achado 2) |
| RN20 | Eixos e tabelas dos gráficos usam as datas reais de cada série e terminam no mês de referência do indicador. (UX, achado 1) |
| RN21 | Vídeo da edição: opcional, um por edição, publicado como **não listado** no YouTube e embutido pelo modo de privacidade (youtube-nocookie), **sem tocar sozinho**. É opinião assinada pelos sócios; os números citados precisam estar nos fatos do mês. Se houver link na prévia, o sócio confirma isso antes de publicar; sem a confirmação, a publicação fica bloqueada. Sem link, a edição mostra "sem vídeo". (DEC-025) |
| RN22 | Mapa por UF: um indicador por vez, em coroplético por quintis numa só cor (RAMPA sequencial), com legenda em intervalos e contagem de estados; o estado escolhido é realçado só pelo contorno, sem apagar os demais. Todo estado pode ser escolhido também por lista, por teclado (setas) e, no celular, por botões para os estados pequenos. (DEC-024; UX v0.3, achados 1, 5, 7–9) |
| RN23 | **ANBIMA.** As planilhas de Varejo e Private são baixadas pelo sócio no portal da ANBIMA e salvas em `dados_manuais/anbima/varejo/` e `dados_manuais/anbima/private/`. Nenhum código ou IA acessa o portal (termos proíbem coleta automatizada; reCAPTCHA). O pipeline lê os arquivos do disco, mostra a ANBIMA como fonte com crédito, não altera os valores e chama as unidades de **contas**, nunca de pessoas. O recorte regional não entra no mapa por UF. Fundos usam o volume consolidado da ANBIMA, sem os cortes do Raio-X Fundos PF. (DEC-029) |

## 5. Requisitos não funcionais

| ID | Requisito |
|---|---|
| RNF01 | Custo de infraestrutura até R$ 50/mês (DEC-009); planos gratuitos são preferidos. |
| RNF02 | O ciclo roda no GitHub Actions e também localmente no Windows, com o mesmo comando. É reprodutível: os mesmos dados de entrada geram os mesmos números. |
| RNF03 | O painel interno só abre com login do Cloudflare Access; a API **falha fechada** sem configuração. |
| RNF04 | Funciona em desktop e celular. Contraste mínimo WCAG 2.1 AA. Todo gráfico tem uma tabela equivalente acessível. |
| RNF05 | Português do Brasil; números no formato brasileiro (1.234,5) e datas dd/mm/aaaa. |
| RNF06 | Identidade visual da AF3, igual à do painel público do Raio-X Fundos PF (DEC-016, DEC-033): faixa de aviso, topo escuro com "Produzido por" e o logo da AF3, Inter e Space Grotesk, abas sublinhadas. |
| RNF07 | Falha de uma fonte não derruba o ciclo: o indicador fica "indisponível nesta edição" e a RN08 é aplicada. |
| RNF08 | Arquivos grandes (CSV do Tesouro, ~410 MB) são baixados, agregados e descartados no ciclo; nunca vão para o git. |
| RNF09 | Logs e CSV não contêm segredos nem microdados. |

## 6. Épicos e histórias

Perfis: **Sócio responsável** (quem opera e assina), **Sócio leitor** (lê a edição) e **Sistema** (ciclo automático).

### Épico E1 — Coleta automática

#### H01 — Coletar séries do BCB (SGS)
- **História:** Como sócio responsável, quero que o ciclo baixe as séries do SGS de A1, A2, A3, A5 e A6, para não digitar dados oficiais.
- **Objetivo e valor:** é o núcleo do bloco Dívidas; sem isso não há veredito.
- **Regras:** RN01, RN04, RN07 (fatos), RNF07.
- **Critérios de aceitação:**
  - Dado o ciclo de uma edição, quando ele roda, então cada série é gravada com valor, data de referência, código SGS e link.
  - Dado que uma série não responde, quando o ciclo termina, então o indicador fica "indisponível" e aparece na checagem, sem interromper as demais.
  - Dado um valor coletado, quando comparado com a consulta manual ao SGS na mesma data, então são idênticos (teste com amostra fixa).
- **Prioridade:** Must · **Dependências:** códigos confirmados na Etapa 6 (ARQUITETURA, seção 3) · **Restrições:** licença ODbL; API pública sem chave.

#### H02 — Coletar o SCR.data por UF e renda
- **História:** Como sócio leitor, quero ver a inadimplência e a carteira PF por estado e faixa de renda, para saber onde o aperto é maior.
- **Objetivo e valor:** único recorte geográfico oficial da dívida.
- **Regras:** RN01, RN12, RN13.
- **Critérios de aceitação:**
  - Dado o mês mais recente do SCR.data, quando o ciclo roda, então há um valor para cada uma das 27 UFs e para cada faixa de renda publicada.
  - Dado um gráfico que cruza jan/2025, quando exibido, então mostra a nota de quebra de metodologia.
- **Prioridade:** Must · **Dependências:** H01 (estrutura de coleta) · **Restrições:** usar só os recortes da RN13.

#### H03 — Agregar investidores do Tesouro Direto
- **História:** Como sócio leitor, quero ver quantos investidores ativos e novos o Tesouro Direto tem por UF, faixa etária e gênero, para medir quem está investindo.
- **Objetivo e valor:** seção Tesouro Direto do bloco Investimentos e único retrato demográfico automático.
- **Regras:** RN01, RN10, RNF08.
- **Critérios de aceitação:**
  - Dado o CSV do ano corrente, quando o ciclo roda, então gera totais de ativos e de novos no mês por UF, faixa etária (até 24, 25–34, 35–44, 45–59, 60+) e gênero, excluindo pessoas jurídicas (data de adesão 1900), instituições de caridade (gênero "N") e idades "00*".
  - Dado um agregado com menos de 20 investidores, quando exibido, então aparece "< 20".
  - Dado o fim do ciclo, quando se inspeciona o repositório, então nenhum microdado foi versionado.
- **Prioridade:** Must · **Dependências:** nenhuma · **Restrições:** arquivo de ~410 MB; contar investidores por código único (há uma linha por instituição).

#### H04 — Coletar cotistas PF em fundos (CVM)
- **História:** Como sócio leitor, quero o número de cotistas PF varejo em fundos, para completar o bloco Investimentos.
- **Objetivo e valor:** segunda medida de investimento, de registro.
- **Regras:** RN01, RN12.
- **Critérios de aceitação:**
  - Dado o Perfil Mensal mais recente, quando o ciclo roda, então soma os cotistas PF varejo do mês e grava a data de referência.
  - Dado o total calculado, quando comparado com o mesmo total no Raio-X Fundos PF do mesmo mês, então a diferença é zero ou explicada.
- **Prioridade:** Should · **Dependências:** colunas confirmadas na Etapa 6 (`NR_COTST_PF_VAREJO`, `NR_COTST_PF_PB`) · **Restrições:** copiar a lógica, sem importar o RaioX_PF.

#### H05 — Coletar renda e inflação (IBGE)
- **História:** Como sócio leitor, quero a renda real e o IPCA, para separar "ganhou menos" de "gastou mais".
- **Objetivo e valor:** contexto e deflator de todos os valores.
- **Regras:** RN01, RN02 (A9 é pesquisa), RN03.
- **Critérios de aceitação:**
  - Dado o ciclo, quando roda, então grava o IPCA de 12 meses e o rendimento médio real habitual (trimestre móvel) com data de referência e tabela SIDRA.
  - Dado o rendimento da PNAD, quando exibido, então tem o selo de pesquisa por amostra.
- **Prioridade:** Must (IPCA) / Should (renda) · **Dependências:** tabelas confirmadas na Etapa 6 (SIDRA 1737, 6390, 5436) · **Restrições:** API pública.

### Épico E2 — Camada manual

#### H06 — Digitar indicadores manuais
- **História:** Como sócio responsável, quero digitar os indicadores M1–M3, M5 e M6 num formulário com campo de fonte, para incluí-los sem mexer em código.
- **Objetivo e valor:** traz o contexto que não pode ou não deve ser automatizado.
- **Regras:** RN01, RN02, RN05, RN14.
- **Critérios de aceitação:**
  - Dado o formulário, quando um valor é salvo, então é obrigatório informar link, data de referência, natureza e, se for pesquisa, período de campo e amostra.
  - Dado um valor sem link, quando se tenta salvar, então o formulário recusa.
  - Dado um indicador manual sem atualização no trimestre, quando a edição é montada, então ele aparece com a última data de referência, em destaque.
- **Prioridade:** Must · **Dependências:** nenhuma · **Restrições:** B3 sem nenhuma automação (RN05).

#### H07 — Conferir a digitação com IA
- **História:** Como sócio responsável, quero que a IA confira o que digitei, para pegar erros de digitação antes da prévia.
- **Objetivo e valor:** substitui a segunda pessoa na maioria dos casos (DEC-014).
- **Regras:** RN05, RN08, RN11.
- **Critérios de aceitação:**
  - Dado um valor digitado, quando a conferência roda, então a IA aponta variação atípica contra o valor anterior, soma ou percentual incoerente e unidade suspeita.
  - Dado um indicador da B3, quando a conferência roda, então a IA usa só os valores digitados e o histórico, sem acessar sites.
  - Dado um alerta da conferência, quando o sócio quiser, então pode marcar "pedir checagem a outro sócio", e isso fica registrado.
- **Prioridade:** Should · **Dependências:** H06, H09 · **Restrições:** teto de IA (RN11).

#### H19 — Ler as planilhas da ANBIMA do disco
- **História:** Como sócio responsável, quero salvar as planilhas de Varejo e Private da ANBIMA numa pasta e ver o painel montar o bloco Investimentos sozinho, para não digitar dezenas de números por mês.
- **Objetivo e valor:** alimenta o número do mês de Investimentos (total investido) e o bloco por produto, segmento e região, sem coleta automatizada.
- **Regras:** RN01, RN14, RN23.
- **Critérios de aceitação:**
  - Dadas as duas planilhas do mês nas pastas, quando o pipeline roda, então extrai volume (R$ milhões) e nº de contas por produto, segmento e região, e a soma dos produtos confere com o total de cada segmento.
  - Dada uma planilha com layout diferente do esperado ou com total que não fecha, quando o pipeline roda, então a ANBIMA fica de fora da edição com alerta na prévia, sem números parciais.
  - Dada uma planilha ausente no mês, quando a edição é montada, então o bloco usa o último mês lido com o selo de defasagem (RN18).
  - Dado o segundo mês lido, quando a edição é montada, então aparece a variação mensal por produto e segmento.
- **Prioridade:** Must · **Dependências:** H06 · **Restrições:** nenhum acesso ao portal da ANBIMA (RN23).

### Épico E3 — Cálculo e qualidade

#### H08 — Calcular derivados e checar qualidade
- **História:** Como sistema, quero calcular valores reais, variações e checagens, para que a prévia já mostre o que está bom e o que precisa de atenção.
- **Objetivo e valor:** garante as RN01–RN04 antes de qualquer leitura.
- **Regras:** RN03, RN04, RN08, RN12.
- **Critérios de aceitação:**
  - Dado um valor em R$, quando calculado, então existe também a versão real, com a base do IPCA indicada.
  - Dado um número sem fonte ou sem data, quando a checagem roda, então a publicação fica bloqueada e o motivo aparece.
  - Dado uma variação fora do limite configurado, quando a checagem roda, então gera um alerta sem bloquear.
  - Dado o fim do cálculo, quando se olha a saída, então existe um arquivo de "fatos do mês" com todos os números, datas e fontes.
- **Prioridade:** Must · **Dependências:** H01–H06 · **Restrições:** limites em `config`, nunca no código.

### Épico E4 — Leitura do mês com IA

#### H09 — Gerar o rascunho da leitura e o veredito
- **História:** Como sócio responsável, quero um rascunho da leitura do mês, com uma frase-veredito, para revisar em vez de escrever do zero.
- **Objetivo e valor:** reduz o trabalho mensal; o veredito responde à pergunta central.
- **Regras:** RN06, RN07, RN11, RN15.
- **Critérios de aceitação:**
  - Dado os fatos do mês, quando o rascunho é gerado, então tem uma frase-veredito e um parágrafo por bloco (Dívidas, Investimentos), cada número com a fonte.
  - Dado um número no rascunho que não está nos fatos, quando a validação roda, então ele é marcado e a prévia mostra o aviso.
  - Dado o veredito, quando verificado, então só cita indicadores de registro.
  - Dado que o teto mensal de IA seria ultrapassado, quando se pede o rascunho, então ele não é gerado e o sócio é avisado.
- **Prioridade:** Must · **Dependências:** H08 · **Restrições:** Anthropic, `claude-opus-5-5`, esforço `medium`, saída estruturada, sem ferramentas nem web (DEC-031); chave cadastrada pelo sócio (RN16).

#### H10 — Editar e assinar a leitura
- **História:** Como sócio responsável, quero editar o rascunho e assiná-lo, para que o texto publicado seja dos autores.
- **Objetivo e valor:** autoria humana e responsabilidade pelo conteúdo.
- **Regras:** RN06.
- **Critérios de aceitação:**
  - Dado o rascunho, quando o sócio edita e aprova, então a edição guarda o texto final, o autor e a data, e o selo "rascunho" sai.
  - Dado um texto não aprovado, quando se tenta publicar, então a publicação é recusada.
- **Prioridade:** Must · **Dependências:** H09 · **Restrições:** assinatura pelo workflow `assinar` (texto, sha256 e apelido do sócio; ARQUITETURA, seção 4).

### Épico E5 — Prévia e publicação

#### H11 — Ver a prévia da edição
- **História:** Como sócio responsável, quero uma prévia completa da edição com checagens e alertas, para decidir se publico.
- **Objetivo e valor:** ponto único de homologação (DEC-017).
- **Regras:** RN08, RN21.
- **Critérios de aceitação:**
  - Dado o fim do ciclo, quando a prévia é aberta, então mostra o painel como ficará, a lista de bloqueios e alertas e o rascunho da leitura.
  - Dado que há bloqueios, quando a prévia é exibida, então o botão de publicar fica desativado e diz o motivo.
  - Dado um link de vídeo salvo, quando a prévia é exibida, então o vídeo pode ser assistido nela e a publicação só é liberada com a confirmação da RN21.
- **Prioridade:** Must · **Dependências:** H08, H09 · **Restrições:** acesso só pelo Access.

#### H12 — Publicar por botão
- **História:** Como sócio responsável, quero publicar a edição com um botão, para homologar sem passos técnicos.
- **Objetivo e valor:** fecha o ciclo mensal.
- **Regras:** RN06, RN08.
- **Critérios de aceitação:**
  - Dado uma prévia sem bloqueios e com leitura assinada, quando o sócio publica, então a edição fica visível no painel interno com a data de publicação.
  - Dado uma edição publicada, quando se olha o histórico, então ela e as anteriores podem ser consultadas.
- **Prioridade:** Must · **Dependências:** H10, H11 · **Restrições:** nenhuma publicação pública na v1.

### Épico E6 — Painel interno

#### H13 — Ver a edição: veredito, blocos e contexto
- **História:** Como sócio leitor, quero abrir a edição e ler o veredito, os números-símbolo e os dois blocos, para entender o mês em poucos minutos.
- **Objetivo e valor:** é o produto.
- **Regras:** RN01–RN04, RN10, RN14, RN15, RN17–RN20.
- **Critérios de aceitação:**
  - Dado uma edição publicada, quando aberta, então a aba **Visão geral** mostra só o essencial: manchete (1ª frase do veredito), os 2 números-símbolo em cartões com link para o bloco (A2 com gráfico interativo; o total investido com a divisão por segmento e, a partir do 2º mês, a série), um cartão de contexto (IPCA e renda), um retrato resumido por estado (mini mapa + 3 maiores e 3 menores) e o CSV.
  - Dado a navegação, quando o leitor escolhe uma aba, então há uma aba por bloco (**Dívidas**, **Investimentos**), cada uma com o número do mês em destaque (Investimentos traz também a seção do Tesouro Direto), os números oficiais do bloco e, separadas, as pesquisas do bloco; e a aba **Por estado** com o mapa completo (H14). Prévia, Dados manuais e Histórico ficam agrupados como "Gestão".
  - Dado o seletor de edição, quando usado, então funciona como ‹ ano ▾ mês ▾ ›: as setas vão para a edição anterior ou seguinte (desativadas nas pontas), e meses sem edição aparecem desativados.
  - Dado qualquer aba de leitura, quando aberta num computador, então cabe em cerca de duas telas de rolagem.
  - Dado um número-símbolo, quando o leitor toca nele ou no ⓘ ao lado de qualquer número, então abre uma janela com fonte, link, data de referência, data da coleta e natureza (registro administrativo, registro privado ou pesquisa).
  - Dado um gráfico de série, quando o leitor passa o mouse, toca ou usa as setas do teclado, então vê o mês e o valor de cada ponto; e há sempre uma tabela equivalente.
  - Dado a primeira carga, quando o painel abre, então números e gráficos animam uma vez só; com "reduzir movimento" ligado, nada anima.
  - Dado a edição, quando aberta, então o veredito mostra a janela de referência (RN19) e cada número-símbolo mostra o seu mês de referência.
  - Dado um celular, quando a edição é aberta, então todo o conteúdo é legível sem rolagem horizontal.
- **Prioridade:** Must · **Dependências:** H12; protótipo aprovado (Etapa 5): `prototipo/index.html` v0.9 (DEC-036, aprovado na DEC-037) + `prototipo/mapa_br.js` + `prototipo/anbima_dados.js` · **Restrições:** RNF04, RNF06.

#### H14 — Ver recortes por UF
- **História:** Como sócio leitor, quero clicar no meu estado num mapa do Brasil e ver inadimplência (A4), investidores no Tesouro Direto (A7) e negativados (M2) do estado comparados ao Brasil, para entender onde estou.
- **Objetivo e valor:** é a peça interativa pedida pelo sócio (DEC-024).
- **Regras:** RN02 (M2 e A4 nunca no mesmo gráfico), RN10, RN22.
- **Critérios de aceitação:**
  - Dado o mapa, quando o leitor escolhe um indicador, então o mapa pinta só esse indicador, com legenda em intervalos e referência; e o ranking dos 27 estados existe em tabela.
  - Dado um estado escolhido (clique, toque, lista, teclado ou botão de estado pequeno), quando o painel do estado abre, então mostra cada indicador com valor, posição entre 27, traço do Brasil e um ⓘ de fonte por indicador; o Serasa aparece como "registro privado, digitado à mão".
  - Dado o estado escolhido, quando o perfil do Tesouro Direto é exibido, então mostra gênero e faixas de idade, com tabela idade × gênero em números absolutos e "< 20" para grupos pequenos (RN10).
  - Dado um leitor de tela, quando um estado é escolhido, então só uma frase curta é anunciada (estado, valor, posição).
  - Dado um celular de 375 px, quando o mapa é usado, então todos os estados são alcançáveis com alvos de pelo menos 44 px e existe um atalho "Ver meu estado" no topo.
  - Dado o modo "Comparar até 3 estados", quando o leitor escolhe estados (mapa, botões, lista ou teclado), então cada um recebe uma cor categórica e um número fixos (1 azul, 2 laranja, 3 verde-água), marcados no mapa, que não mudam quando outro estado sai; e o painel mostra, por indicador, uma barra por estado com valor, posição entre 27 e o traço do Brasil, mais mulheres e idade dos investidores do Tesouro e uma tabela com tudo.
  - Dado que já há 3 estados, quando o leitor tenta pôr um 4º, então nada muda e o aviso "Limite de 3 estados: remova um para pôr outro" aparece e é anunciado.
  - Dado a comparação, quando exibida, então não há frase de juízo ("melhor" ou "pior"), só valores, posição, maior e menor (RN17).
- **Prioridade:** Must (era Should; mudou pela DEC-024) · **Dependências:** H02, H03, H06; malha das UFs do IBGE (DEC-025) · **Restrições:** idade e gênero só onde a fonte tiver.

### Épico E7 — Transparência e controle

#### H15 — Baixar os dados da edição
- **História:** Como sócio leitor, quero baixar um CSV com os números da edição, para usar em aula ou análise.
- **Objetivo e valor:** transparência e cumprimento da ODbL (DEC-021, P3).
- **Regras:** RN01, RN10, RNF09.
- **Critérios de aceitação:**
  - Dado uma edição publicada, quando o CSV é baixado, então tem uma linha por número, inclusive os por UF e por faixa de renda, com recorte, valor numérico, unidade, fonte, link, data de referência, natureza e licença.
  - Dado o CSV, quando inspecionado, então não contém microdados nem segredos.
- **Prioridade:** Should · **Dependências:** H12 · **Restrições:** licença de cada fonte indicada na linha.

#### H16 — Registrar erros e contar edições sem erro
- **História:** Como sócio responsável, quero registrar erros encontrados depois da publicação e ver o contador de edições seguidas sem erro, para saber quando a v1 atinge o critério de abertura.
- **Objetivo e valor:** mede o sucesso da v1 (DEC-008).
- **Regras:** RN09.
- **Critérios de aceitação:**
  - Dado um erro informado numa edição, quando registrado, então a edição mostra a correção com data e o contador volta a zero.
  - Dado três edições seguidas sem erro registrado, quando o painel é aberto, então mostra "critério de abertura atingido".
- **Prioridade:** Must · **Dependências:** H12 · **Restrições:** nenhuma.

#### H17 — Controlar o custo de IA
- **História:** Como sócio responsável, quero ver quanto a IA gastou no mês, para respeitar o teto de R$ 50.
- **Objetivo e valor:** cumpre a DEC-013.
- **Regras:** RN11.
- **Critérios de aceitação:**
  - Dado cada chamada de IA, quando concluída, então o custo estimado (tokens × preço da tabela em `config`) é somado ao mês.
  - Dado o mês corrente, quando a prévia é aberta, então mostra o gasto acumulado e o teto.
- **Prioridade:** Must · **Dependências:** H07, H09 · **Restrições:** quando o custo real não puder ser observado, mostrar "estimado".

### Épico E8 — Vídeo da edição

#### H18 — Assistir ao vídeo da edição
- **História:** Como sócio leitor, quero uma aba com o vídeo curto em que os sócios comentam a edição, para entender o mês sem ler tudo.
- **Objetivo e valor:** pedido do sócio (DEC-024); dá voz à leitura assinada.
- **Regras:** RN21.
- **Critérios de aceitação:**
  - Dado uma edição com link de vídeo, quando a aba "Vídeo da edição" é aberta, então o player do YouTube (youtube-nocookie) aparece com título da edição, sem tocar sozinho, com legendas disponíveis.
  - Dado uma edição sem link, quando a aba é aberta, então mostra "Esta edição não tem vídeo".
  - Dado o histórico, quando consultado, então cada edição mostra se tem vídeo, e a aba permite trocar entre os vídeos das edições.
- **Prioridade:** Should · **Dependências:** H11, H12 · **Restrições:** o vídeo fica no canal do YouTube dos sócios (não listado); o painel guarda só o link.

## 7. Rastreabilidade

| Indicador / decisão | Histórias |
|---|---|
| A1, A2, A3, A5, A6 | H01, H08 |
| A4 | H02, H14 |
| A7 | H03, H14 |
| A8 | H04 |
| A9, A10 | H05, H08 |
| M1–M6 | H06, H07, H14 (M2), H19 (M4) |
| DEC-029 e DEC-036 (Investimentos com ANBIMA) | H19, H13 |
| DEC-031 (arquitetura, fontes, IA) | H01, H09, H11, H17, H19 |
| DEC-008 (sucesso) | H16 |
| DEC-012/013 (IA) | H07, H09, H17 |
| DEC-015/017 (ambiente, homologação) | H11, H12, H13 |
| DEC-018 (veredito) | H09, H13 |
| DEC-021 (número-símbolo, CSV) | H13, H15 |
| DEC-024 (redesenho interativo) | H13, H14, H18 |
| DEC-027 (abas por bloco, seletor ‹ ano mês ›) | H13 |
| DEC-028 (comparação de até 3 UFs) | H14 |
| DEC-025 (malha IBGE, vídeo) | H14, H18, H11 |

## 8. Histórias de baixo valor eliminadas

- Alertas automáticos por Telegram: os sócios abrem a prévia de qualquer forma. Fica para a fase aberta.
- Filtros livres por modalidade de crédito: contraria o BENCHMARK E3.
- Comparação automática com o Raio-X Fundos PF além da conferência do H04: sem valor para a pergunta central.

## 9. Pendências que não bloqueiam a especificação

**Resolvidas na Etapa 6 (30/11/2026), ver ARQUITETURA.md, seção 3:** A5 = SGS 20541; captação de A6 sem série aberta (vira manual opcional); A9 = SIDRA 6390/5436; A8 = colunas `NR_COTST_PF_VAREJO`/`NR_COTST_PF_PB`; M6 semestral (interpretação). Lista original, conforme H2:
- código SGS do saldo de crédito PF (A5);
- fonte da captação líquida da poupança (A6);
- tabelas SIDRA da PNAD (A9);
- colunas de cotistas PF no Perfil Mensal da CVM (A8);
- periodicidade do REF (M6).
