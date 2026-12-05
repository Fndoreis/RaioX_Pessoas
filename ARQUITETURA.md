# ARQUITETURA — Raio-X PF (nome provisório), v1 interna

> Etapa 6 (planejamento técnico e viabilidade) do AF3-Planejador. **Versão 0.5, 02/12/2026**: blocos Dívidas e Investimentos (DEC-036). A captação manual da poupança sai (seção 3.1) e o total investido da ANBIMA vira número do mês, sem mudança de arquitetura, custo ou risco. Antes, versão 0.4, 02/12/2026: ajustes da autoverificação (Etapa 8): ANBIMA pelo comando local do PLAN.md, workflow `anbima` retirado, textos de "repositório privado" corrigidos. Antes, versão 0.3, 02/12/2026: repositório **público** (DEC-032), sem e-mails nos arquivos, aviso de versão de teste no painel, planilhas da ANBIMA fora do git por ora. Antes, versão 0.2, 30/11/2026: achados do parecer de Arquitetura e Segurança tratados (seção 11). Antes, versão 0.1: primeira proposta.
> Base: [SPEC.md](SPEC.md) v0.9, protótipo v0.9 aprovado (DEC-037), [DECISOES.md](DECISOES.md) e [planejamento.md](planejamento.md).
> Legenda: **[F]** fato verificado (com a fonte e a data), **[I]** interpretação a conferir no desenvolvimento, **[P]** padrão do Planejador, contestável.

## 1. Resumo

O sistema é um **ciclo mensal em Python no GitHub Actions**:
1. coleta as fontes abertas e lê a camada manual;
2. calcula os indicadores e grava os agregados no repositório;
3. pede à IA a checagem e o rascunho da leitura;
4. monta a **prévia**.

O sócio edita, assina e publica por botão. O **git é a única fonte de verdade**: fatos, leitura assinada, publicação e custo de IA ficam em arquivos versionados. O painel é **estático**, servido pelo **Cloudflare Pages com login do Cloudflare Access**, com a interface do protótipo v0.7.

O desenho é o do Raio-X Fundos PF (H4, DEC-015). Os padrões são **copiados**, sem importar nem alterar nada do RaioX_PF (DEC-005, DEC-019).

```
 Fontes abertas (APIs)              Camada manual                       Sócio
 BCB SGS · SCR.data · Tesouro ·     formulário (M1–M3, M5, M6) ──┐      edita, assina,
 CVM · IBGE                         ANBIMA (comando local → JSON) ┤      publica
          │                                                       │        ▲
          ▼                                                       ▼        │
 ┌──────── GitHub Actions (Python 3.12) ─────────────────────────────────┐ │
 │ coletar → validar → calcular → fatos.json → IA (checagem + rascunho)  │ │
 │ → prévia.  Workflows: ciclo-mensal · dados-manuais · assinar        │ │
 │ · publicar (refaz RN07/RN08/RN21 no servidor)                         │ │
 └───────────────┬───────────────────────────────────────────────────────┘ │
                 ▼                                                         │
  Repositório público: edicoes/AAAA-MM/ (estado canônico) ──► Pages (build a cada push)
                                                             + Access (login) + Functions
                                                               (só disparam workflows) ─┘
```

## 2. Decisões estruturais

| # | Tema | Escolha |
|---|---|---|
| E1 | Linguagem | Python 3.12. Dependências com hash travado: `requests`, `pandas` (CSV do Tesouro), `openpyxl` + `defusedxml` (planilhas), `anthropic`. |
| E2 | Orquestração | GitHub Actions, com quatro workflows: `ciclo-mensal`, `dados-manuais`, `assinar` e `publicar` (mais o `testes`, de CI). Todos estão no mesmo grupo de `concurrency`, para que cron, botão e push não colidam nos commits. |
| E3 | Estado | **Só o git** (seção 4). Não há banco nem KV. |
| E4 | Painel | Site estático (HTML/JS do protótipo, sem framework). O Cloudflare Pages faz o **build pela integração Git a cada push** no ramo principal, então não há token do Cloudflare no Actions. O Access protege o domínio de produção **e as URLs de preview** `*.<projeto>.pages.dev` (verificado em 05/12/2026, DEC-043). |
| E5 | Functions | Só **disparam workflows** (`workflow_dispatch`), sem gravar nada. Requisitos de segurança na seção 7. |
| E6 | Camada manual | Formulário da aba "Dados manuais" → Function → workflow `dados-manuais`, que valida o esquema e grava `manual/AAAA-MM.json`. |
| E7 | ANBIMA | As planilhas ficam **só no computador do sócio** (`dados_manuais/anbima/`, fora do git, DEC-032). Um **comando local** aplica o parser endurecido (seção 7.3), extrai os números e faz o commit só de `manual/anbima/AAAA-MM.json` (PLAN.md, seção 2). A lógica de extração do protótipo está em `ferramentas/prototipo/` e é a base do DEV. Não há upload pela aba na v1. |
| E8 | IA | API da **Anthropic**, `claude-opus-5-5`, pensamento adaptativo, esforço `medium`, saída estruturada validada por esquema, sem ferramentas e sem web. |
| E10 | Repositório | **Público** no GitHub (DEC-032). Tudo o que entra no git é público: segredos, e-mails, microdados e as planilhas originais da ANBIMA ficam fora. [I] Em repositório público, o Actions não tem limite de minutos e a proteção de ramo está no plano grátis. O painel mostra "EM DESENVOLVIMENTO · versão de teste com dados não finais · não use para decisões" até a decisão de abrir ao público (DEC-008). |
| E9 | Segredos | `ANTHROPIC_API_KEY` (segredo do GitHub) e o token de disparo de workflow (segredo da Function). Os dois são cadastrados pelo sócio; o agente nunca os vê. |

Alternativas descartadas:

| Tema | Descartada | Motivo |
|---|---|---|
| Orquestração | VM com cron | Custo e manutenção |
| Estado | KV como estado | Cria uma segunda fonte de verdade |
| Painel | Framework SPA | Sem ganho para uma página |
| Painel | Deploy por wrangler | Exige mais um token |
| Functions | Commit direto pela Function | Exigiria um token com `contents:write` |
| ANBIMA | Robô no portal | Proibido pelos termos (RN23) |
| ANBIMA | Upload pela aba | Amplia o poder do token |
| IA | Modelo menor | Fica a critério do sócio |

## 3. Fontes confirmadas nesta etapa

Verificadas em 30/11/2026 pelas APIs públicas (H2):

| Ind. | Fonte e acesso | Último dado visto | Estado |
|---|---|---|---|
| A1 | SGS 29037 / 29038 | 29037: set/2026 = 50,02% | **[F]** confirmado |
| A2 | SGS 29035 | set/2026 = 26,64% | **[F]** confirmado |
| A3 | SGS 21084 / 21112 | out/2026 = 6,13% / 8,20% | **[F]** confirmado |
| A4 | SCR.data (CSV no portal de dados abertos do BCB) | — | **[F]** verificado na Etapa 3; o layout é lido no desenvolvimento |
| A5 | **SGS 20541** ("Saldo da carteira de crédito - Pessoas físicas - Total") | out/2026 = R$ 4,72 tri (20540 + 20541 = 20539) | **[F]** **resolvido** |
| A6 | SGS 7836 (saldo da poupança) | out/2026 = R$ 1,01 tri | **[F]** saldo confirmado; captação: seção 3.1 |
| A7 | Tesouro Transparente (CKAN) `investidores-do-tesouro-direto` | — | **[F]** confirmado. Também existem `vendas-`, `resgates-`, `estoque-` e `operacoes-do-tesouro-direto`, fora da v1 |
| A8 | CVM `perfil_mensal_fi_AAAAMM.csv`, colunas `NR_COTST_PF_VAREJO` e `NR_COTST_PF_PB` | arquivo 202610 | **[F]** **resolvido** |
| A9 | SIDRA **6390** (Brasil, trimestre móvel, variável 5933) e **5436** (UF, trimestral) | 6390 até ago–out/2026; 5436 até o 3º tri/2026 | **[F]** **resolvido** |
| A10 | SIDRA **1737**, variação em 12 meses | out/2026 | **[F]** confirmado |
| M6 | BCB, Relatório de Estabilidade Financeira | REF out/2026 | **[I]** semestral; digitado, com o selo de defasagem (RN18) |

### 3.1 Captação líquida da poupança (A6)

**[F]** O catálogo de dados abertos do BCB tem saldos (7836, 1835) e faixas de saldo e de clientes (25109–25145). Não tem série de depósitos, retiradas ou captação. **[I]** A captação aparece no relatório mensal de poupança do BCB.

**Decidido (DEC-036):** não há mais bloco de poupança. A6 é o **saldo real da poupança**, número oficial do bloco Investimentos. **[P]** A captação líquida sai da v1, porque a ANBIMA (poupança entre os produtos) e o saldo do BCB já cobrem a poupança. Ela não se calcula como variação do saldo, porque essa variação inclui rendimentos.

## 4. Estado no git (canônico)

```
config/                      fontes.yaml (códigos, disponibilidade, limites de variação), ia.yaml (teto em R$, câmbio, modelo), socios.yaml (só apelidos dos sócios; os e-mails autorizados ficam numa variável secreta da Function, nunca no repositório)
dados/brutos/AAAA-MM/        respostas pequenas das APIs (o CSV do Tesouro nunca é versionado)
manual/AAAA-MM.json          camada manual digitada (esquema na seção 9.2)
manual/anbima/AAAA-MM.json   números extraídos das planilhas da ANBIMA, com crédito (as planilhas ficam fora do git)
edicoes/AAAA-MM/
  fatos.json                 fatos do mês: só ids de lista fechada, números, unidades, datas e códigos de fonte (seção 9.1)
  checagem.json              alertas da IA e da validação
  leitura.json               texto, números citados, sha256 do texto, autor (apelido do sócio), data, estado: rascunho | assinada
  publicado.json             quem publicou, quando, sha256 da leitura e dos fatos
custos/AAAA-MM.json          custo de IA acumulado no mês (seção 6.2)
site/                        painel; os dados de cada edição são gerados a partir de edicoes/
```

- **Assinar** (workflow `assinar`): grava o texto editado, recalcula a RN07 e guarda o sha256 e o autor.
- **Publicar** (workflow `publicar`):
  - refaz **no servidor** todas as checagens que bloqueiam (RN07, RN08 e RN21);
  - confere que o sha256 da leitura é o da assinatura (RN08: "alterada depois da assinatura");
  - grava `publicado.json`.

  O push resultante faz o Pages publicar.
- **Autor dos commits:** o bot do repositório. A pessoa vai **dentro** dos arquivos e na mensagem do commit pelo **apelido** (a Function valida o e-mail do Access e o converte em apelido). **Nenhum e-mail entra no repositório**, que é público (DEC-032).

## 5. Fluxo mensal

1. **Disponibilidade.** A partir do dia 10, uma rodada leve por dia útil consulta só a data da última observação de cada fonte (critério em `config/fontes.yaml`). Ela não baixa arquivos grandes. Quando todas as fontes previstas estão disponíveis, ou o sócio aperta "Gerar o mês", o ciclo completo roda.
2. **Coleta** de A1–A10 com tolerância a falha por fonte (RNF07). O CSV do Tesouro (~410 MB) é lido em blocos, só com as colunas necessárias, e descartado no runner (RNF08).
3. **Camada manual:** `manual/AAAA-MM.json` e o JSON extraído da ANBIMA. Se faltar algo, vale o último mês, com o selo de defasagem.
4. **Validação:** esquema, faixas plausíveis, soma da ANBIMA, datas de referência (RN04, RN18).
5. **Cálculo:** deflação pelo IPCA, variações, agregados do Tesouro (contagens menores que 20 viram "< 20", RN10) e CSV da edição.
6. **IA:** checagem e rascunho (seção 6).
7. **Prévia:** o sócio edita e **assina**, confirma o vídeo (RN21) e **publica**.
8. **Registro** de erros por edição e do contador de edições seguidas sem erro (DEC-008).

## 6. IA em produção

### 6.1 Chamadas

| Chamada | Quando | Entrada | Saída (esquema) |
|---|---|---|---|
| Conferência da digitação (H07) | Ao salvar a camada manual | Valores digitados + histórico do indicador | Lista de alertas `{id, tipo, mensagem}` |
| Checagem do mês (H08) | No ciclo | `fatos.json` + 15 meses de histórico | Lista de alertas |
| Rascunho (H09) | No ciclo | `fatos.json` + checagem | `{veredito, texto, numeros_citados:[{id_fato, valor_exibido}]}` |

**Contra injeção de prompt:**
- Texto livre do formulário (notas, nomes de fonte, URLs) e rótulos das planilhas **não vão ao prompt**. Os fatos levam só ids de uma lista fechada (`config/fontes.yaml`), números, unidades, datas e códigos de fonte.
- A IA não tem ferramentas nem acesso à web (DEC-014, RN23).
- O painel mostra tudo com `textContent`, nunca `innerHTML`, com o texto da IA ou do formulário.
- Links da camada manual só com `https` e domínio de uma lista permitida em `config`.

### 6.2 Teto (RN11)

- O teto fica em **reais** em `config/ia.yaml` (R$ 50), junto com o câmbio usado e a data do câmbio. O sócio atualiza o câmbio quando quiser.
- **Antes** de cada chamada, o código estima o **pior caso**: a contagem de tokens da entrada mais `max_tokens` de saída, ao preço do modelo. Se o acumulado de `custos/AAAA-MM.json` mais essa estimativa passar do teto, a chamada não acontece e a prévia avisa.
- **Depois** de cada chamada, o custo real (`usage`) é somado em `custos/AAAA-MM.json`.
- Recomendação: o sócio também fixa um limite de gasto no console da Anthropic.
- Se a API recusar ou falhar, a prévia sai sem rascunho, com aviso, e o sócio escreve o texto. O ciclo não para.

### 6.3 Trava de números (RN07): regras de normalização

Um número citado é aceito quando corresponde a um fato pelo `id_fato` **e** o valor exibido bate com o valor do fato pelas regras abaixo:

| Situação | Regra |
|---|---|
| Arredondamento | Aceito se o exibido for o valor do fato arredondado para 0, 1 ou 2 casas ("50%" e "50,0%" valem para 50,02%). Truncar não vale ("50%" não vale para 50,6%) |
| Escala | "mil", "mi"/"milhões", "bi"/"bilhões", "tri"/"trilhões" são convertidos antes da comparação |
| Percentual × ponto percentual | Variação de taxa só em "p.p."; variação de valor só em "%". Unidade trocada é recusada |
| Datas | Mês por extenso ou abreviado ("outubro de 2026", "out/26") é convertido para AAAA-MM e precisa ser a data de referência do fato |
| Número fora da lista | Qualquer número no texto que não esteja em `numeros_citados` é recusado (o validador procura números no texto todo) |
| Exceções | Anos isolados (2026) e numerais de ordem até 10 ("três blocos") não são checados |

## 7. Segurança

### 7.1 Functions e Access

- Toda Function valida o JWT `Cf-Access-Jwt-Assertion`: assinatura pelas chaves públicas do time, `aud` e `iss`. O e-mail precisa estar na lista de autorizados, guardada como **variável secreta da Function** (o repositório é público).
- Só aceitam `POST` com `Origin` igual ao domínio do painel (contra CSRF).
- Sem configuração, **falham fechadas** (RNF03).
- O token de disparo é **fine-grained, só deste repositório, só `actions:write`**, com validade de 90 dias e rotação pelo sócio (alternativa: GitHub App com o mesmo escopo).
- Os inputs enviados ao workflow são JSON pequeno. O tamanho é checado na Function e o esquema de novo em Python.

### 7.2 Workflows

- `permissions: contents: read` no topo. Escrita só no job que commita. `ANTHROPIC_API_KEY` só no job da IA.
- Inputs e nomes de arquivo **nunca** são interpolados com `${{ }}` dentro de `run:`. Eles passam por `env` e são validados em Python.
- Actions fixadas por SHA; `requirements` com `--require-hashes`.
- **Proteção do ramo:** Em repositório público, a proteção de ramo está no plano grátis; o sócio a liga em T0.5. Além disso, a garantia vem do próprio desenho: só os workflows commitam no ramo principal, e `publicar` refaz as checagens.

### 7.3 Planilhas da ANBIMA (arquivo não confiável)

1. **Nome** validado por regex (`Estatistica_de_(Varejo|Private)(_V\d+)?_\d{6}_[0-9a-f]+\.xlsx`) e pasta correta.
2. **Pré-checagem com `zipfile`, antes de abrir:**
   - arquivo até 2 MB;
   - até 200 entradas;
   - soma descompactada até 50 MB;
   - recusar `vbaProject.bin`, `.xlsm` e `externalLinks/`.
3. **Leitura** com `openpyxl` (`read_only=True`, `data_only=True`) e `defusedxml` instalado. [I] O openpyxl usa o defusedxml quando ele está presente; isso é conferido em teste.
4. O parser roda no computador do sócio, sem segredos. Só o JSON validado vai ao repositório; o ciclo no Actions nunca abre um `.xlsx`.
5. A extração é por **rótulo**, não por posição, e a soma dos produtos é conferida com o total (H19). O protótipo `ferramentas/prototipo/anbima_extrai.py` tem essa lógica com um leitor só da biblioteca padrão. A produção troca o leitor e mantém as regras.

### 7.4 Demais pontos

- Só dados públicos e agregados (DEC-006). Microdados do Tesouro não saem do runner. Logs e CSV não contêm segredos (RNF09).
- RN05: um teste procura `b3.com.br` em todo o código, na configuração e nos workflows (exceto nos textos de citação da fonte, marcados em `config`).
- Revisão dos termos de uso das fontes manuais a cada 6 meses (B3, ANBIMA, Serasa).

## 8. Custos

### 8.1 Orçamento do entregável (infraestrutura, teto R$ 50/mês, DEC-009)

| Item | Uso estimado | Custo |
|---|---|---|
| GitHub público + Actions | **[I]** Actions sem cobrança em repositório público. Previsto: ~15 rodadas leves (1–2 min cada), 1–3 ciclos completos (o agregado do Tesouro é o mais pesado, a medir no 1º teste), workflows curtos | R$ 0 |
| Cloudflare Pages + Access + Functions | **[I]** Access grátis até 50 usuários; Functions e builds muito abaixo dos limites grátis | R$ 0 |
| Domínio | Não precisa (`pages.dev`) | R$ 0 |
| **Total estimado** | | **R$ 0/mês** |

O desenvolvimento usa as assinaturas atuais (DEC-013). Se o 1º ciclo completo passar de ~60 min, a agregação do Tesouro é revista antes de seguir.

### 8.2 Orçamento de consumo de IA (teto R$ 50/mês, DEC-013)

**[F]** Preço da Anthropic por milhão de tokens: Opus 5.5 US$ 4 entrada / US$ 20 saída; Sonnet 5.5 US$ 2 / US$ 10; Haiku 5.5 US$ 0,10 / US$ 0,50. A Batch API dá 50% de desconto, com resposta em até 24 h.

**[I]** Uma chamada típica tem ~20 mil tokens de entrada e até ~6 mil de saída, contando o pensamento. Isso dá ~US$ 0,20 no Opus 5.5. Com até 15 chamadas no mês (ciclo, refações e conferências de digitação), o gasto fica em **~US$ 3 (~R$ 17)**, abaixo do teto de R$ 50.

## 9. Contratos para o DEV (esboço; o DEV detalha e testa)

### 9.1 `edicoes/AAAA-MM/fatos.json`

```json
{"edicao":"2027-01","gerado_em":"2027-01-12T10:00:00Z",
 "fatos":[{"id":"A2","nome":"Comprometimento de renda","valor":26.64,"unidade":"%","ref":"2026-09",
           "fonte":"BCB_SGS_29035","natureza":"R","var_12m":{"valor":0.4,"unidade":"p.p."},
           "estado":"ok"}],
 "por_uf":{"A4":{"SP":{"valor":5.1,"unidade":"%","ref":"2026-09"}}}}
```

`estado` pode ser `ok`, `defasado` ou `indisponivel`. Não há texto livre. O contrato detalhado no I0 e no I1 (`serie`, `var`, `ref_inicio`, `base_ipca`, `por_renda`, `por_uf`) está em `raiox_pessoas/edicao.py` e é testado em `tests/test_edicao.py` (DEC-038).

### 9.2 `manual/AAAA-MM.json`

Um registro por indicador, com:
- `valor` (ou tabela por recorte), `unidade` e `ref`;
- `natureza`, `link` (https, domínio permitido) e `periodo_campo`/`amostra` para pesquisa;
- `autor` (apelido do sócio, nunca o e-mail) e `data`.

**M2 por UF, idade e gênero:** o formulário aceita colar uma tabela CSV de 3 colunas (`recorte,categoria,valor`). Ela é validada contra as categorias da lista fechada (27 UFs, faixas etárias da H03, gêneros da fonte).

### 9.3 Functions (todas `POST`, JSON, Access obrigatório)

| Rota | Dispara | Corpo |
|---|---|---|
| `/api/gerar` | `ciclo-mensal` | `{mes}` |
| `/api/manual` | `dados-manuais` | `{mes, registros:[...]}` (até 64 KB) |
| `/api/assinar` | `assinar` | `{mes, texto, numeros_citados}` (até 32 KB) |
| `/api/publicar` | `publicar` | `{mes, sha256_leitura, video_confirmado}` |
| `/api/situacao` (GET) | — | Lê o estado do último disparo pela API do GitHub (só leitura) |

### 9.4 Disponibilidade das fontes

O critério de cada fonte fica em `config/fontes.yaml`: a data da última observação precisa ser maior ou igual à referência esperada para a edição (ex.: SGS mensais = mês da edição − 2; SIDRA 6390 = trimestre móvel terminado no mês − 1). Fonte que não chega até o dia 25 entra como `defasado`.

## 10. Riscos

| Risco | Impacto | Tratamento |
|---|---|---|
| ANBIMA muda o layout da planilha | M4 fora da edição | Extração por rótulo; checagem de soma; alerta e último mês com o selo (H19) |
| Fonte do BCB/IBGE muda de código ou atrasa | Indicador indisponível | RNF07, RN18; teste de contrato por fonte |
| CSV do Tesouro cresce além do runner | Ciclo falha | Leitura em blocos; medir no 1º teste (seção 8.1) |
| IA cita número inexistente | Erro na edição (DEC-008) | Trava RN07 (seção 6.3) no navegador **e** no `publicar` |
| Injeção de prompt ou XSS por dado digitado | Texto adulterado | Seção 6.1: ids fechados, `textContent`, links de domínios permitidos |
| Token da Function vaza | Disparo indevido de workflows | Escopo mínimo (`actions:write`, um repositório), validade de 90 dias, checagens refeitas no servidor |
| Planilha maliciosa | Execução ou negação de serviço no runner | Seção 7.3 |
| Câmbio sobe | Teto de IA atingido antes | Teto em R$ com câmbio em `config`; folga de ~3× |
| Repositório não criado | Bloqueia a Etapa 7 em diante | Decisão do sócio (seção 12) |

## 11. Parecer de Arquitetura e Segurança (30/11/2026)

Especialista convocado em contexto separado, com os artefatos originais. Veredito: **"aprovável com ajustes"**, com 3 achados altos, 5 médios e 2 baixos. Tratamento:

| # | Gravidade | Achado | Tratamento nesta versão |
|---|---|---|---|
| 1 | Alta | Estado da prévia e da publicação em duas fontes (KV × git); assinatura sem vínculo ao texto | Git canônico, KV removido, sha256 e autor na leitura, `publicar` refaz as checagens (seção 4) |
| 2 | Alta | Functions disparando workflows | JWT do Access, lista de sócios, POST + Origin, token mínimo com rotação, Access nas URLs de preview (7.1, E4) |
| 3 | Alta | Upload de xlsx e lógica de extração ausente no projeto | Upload só pelo GitHub web; parser endurecido em job sem segredos (7.3); protótipo copiado para `ferramentas/prototipo/` |
| 4 | Média | Permissões e injeção nos workflows; proteção de ramo contraditória | Seção 7.2 |
| 5 | Média | Injeção de prompt e XSS | Seção 6.1 |
| 6 | Média | RN07 sem regra de normalização | Seção 6.3 |
| 7 | Média | Teto de IA medido depois; acumulado sem lugar; H07 fora da conta; câmbio fixo | Seção 6.2 e 8.2 |
| 8 | Média | SPEC e DECISOES desatualizados | SPEC v0.7 e DEC-031 |
| 9 | Baixa | Cotas e forma de deploy | Rodadas leves de disponibilidade; build do Pages pela integração Git; medir o 1º ciclo (8.1) |
| 10 | Baixa | Excessos e contratos faltando | KV e upload pela aba retirados; contratos na seção 9 |

## 12. Decisões que dependem do sócio

1. ~~Criar o repositório~~: **criado público em 02/12/2026** (DEC-032). Planilhas da ANBIMA: resolvido no PLAN.md, seção 2 (comando local, só o JSON vai ao git).
2. ~~Modelo da IA~~: **Opus 5.5 confirmado pelo sócio em 02/12/2026** (DEC-033).
3. ~~Captação da poupança~~: sai da v1 (DEC-036, seção 3.1).

O resto está decidido acima como padrão contestável.
