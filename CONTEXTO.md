# CONTEXTO — Raio-X PF (nome provisório)

> Índice da iniciativa. Atualizado pelo AF3-Planejador.

## Identificação

| Campo | Valor |
|---|---|
| Iniciativa | Raio-X PF (nome provisório; ver D1 em planejamento.md) |
| Pasta | `RaioX_Pessoas` (repositório público no GitHub, DEC-032) |
| Contexto | AF3 |
| Beneficiário | Atividade interna AF3 (confirmado pelo sócio em 29/11/2026) |
| Sócio responsável | Usuário desta sessão (sócio HB/AF3) |
| Classificação | **Projeto Padrão**, confirmado pelo sócio em 29/11/2026 |
| Metodologia | METODOLOGIA.md **indisponível**; regra provisória autorizada (ver DECISOES.md, DEC-001) |
| Projeto relacionado | Raio-X Fundos PF (pasta `RaioX_PF`), **somente consulta, não alterar** |

## Estado do planejamento

| Etapa | Estado |
|---|---|
| 0 — Retomada | Concluída (não havia CONTEXTO.md anterior) |
| 1 — Contextualização e classificação | Concluída (DEC-001 a DEC-007) |
| 2 — Investigação | Concluída (DEC-008 a DEC-019; hipóteses H1–H4 aceitas; perguntas mínimas no lugar de PERGUNTAS_OBRIGATORIAS.md, conforme DEC-001) |
| 3 — Discovery e benchmark | Concluída (BENCHMARK.md v0.1; P1 decidida na DEC-020, P2/P3 adotadas na DEC-021) |
| 4 — Planejamento funcional (SPEC.md) | Concluída: SPEC.md (hoje v0.9, DEC-036), 19 histórias em 8 épicos, todas no padrão mínimo; padrões em DEC-022 |
| 5 — Protótipo e UX | Concluída: v0.2 rejeitada pelo sócio; redesenho interativo (DEC-024/025); 2º parecer de UX tratado na v0.4 (DEC-026); painel dividido em abas na v0.5 (DEC-027); comparação de até 3 UFs na v0.6 (DEC-028); Investindo com ANBIMA por produto, segmento e região na v0.7 (DEC-029); **v0.7 aprovada pelo sócio em 30/11/2026 (DEC-030); v0.8 com a identidade AF3 aprovada em 02/12/2026 (DEC-034)** |
| 6 — Planejamento técnico | Concluída (DEC-034): ARQUITETURA.md v0.4 com parecer de Arquitetura e Segurança tratado (DEC-031); repositório público criado em 02/12/2026 (DEC-032); modelo Opus 5.5 confirmado (DEC-033) |
| 7 — Plano de execução e testes | Concluída: PLAN.md (8 incrementos, rastreabilidade) e TESTS.md (estratégia, DoD, QA, UX, auditoria OpenAI) |
| 8 — Autoverificação | Concluída: CONFORMIDADE.md (textos desatualizados corrigidos no SPEC v0.8 e na ARQUITETURA v0.4) |
| 9 — Revisão independente | Não aplicável (Padrão) |
| 10 — Aprovação e transferência | Plano aprovado em 02/12/2026 (DEC-035). Pacote `AF3_RaioX_PF_planejamento_v1.0_2026-12-02` gerado e disponibilizado; **transferência aguardando confirmação** do sócio ou do DEV. **Mudança depois da aprovação (DEC-036):** blocos Dívidas e Investimentos, protótipo v0.9, **aprovada** (DEC-037). Pacote `AF3_RaioX_PF_planejamento_v1.1_2026-12-02` gerado e disponibilizado (substitui o v1.0); **transferência confirmada** pelo AF3-DEV em 02/12/2026 |

## Execução (AF3-DEV)

| Incremento | Estado | Evidência |
|---|---|---|
| I0 — Fundação | **Em andamento**: T0.1–T0.3 no `main` (PR #1, CI verde). T0.4 (Cloudflare Pages + Access) **concluída** em 05/12/2026: painel em `https://raiox-pessoas.pages.dev`, só com login (TESTS 6). Pendente do sócio: T0.5 (proteção do `main`) | DEC-038, DEC-043; workflow `testes` |
| I1 — Coleta do BCB e do IPCA | **Concluído**: T1.1–T1.4 mesclados no `main` (PR #2). Ciclo de 2026-12 rodado no GitHub Actions pelo botão em 05/12/2026, com sucesso (TESTS 6) | DEC-039; `raiox_pessoas/ciclo.py`; workflows `ciclo-mensal` e `contratos` |
| I2 — Demais fontes automáticas | **Concluído**: T2.1–T2.4 mesclados no `main` (PRs #4 e #5). T2.5: ciclo completo no Actions em 29 min 28 s (TESTS 6). Critério de "ativo" do Tesouro confirmado pelo sócio (DEC-040 a) | DEC-040; `raiox_pessoas/scr.py`, `cvm.py`, `tesouro.py`, `ibge.py` |
| I3 — Camada manual | **Concluído**: T3.1 (Functions), T3.3 (esquema, workflow `dados-manuais` e aba "Dados manuais") e T3.4 (comando `anbima`) mesclados no `main` (PR #7). T3.2 (token) cadastrada pelo sócio em 05/12/2026; API do painel respondendo com login (TESTS 6). Os botões que disparam workflows ainda não foram usados em produção. DEC-041 (vínculos externos da ANBIMA) aceita pelo sócio | DEC-041, DEC-042, DEC-043; `raiox_pessoas/anbima.py`, `manual.py`; `painel_api/`; `functions/api/` |
| I4 — Painel com dados reais | **Concluído**: T4.1–T4.6 mesclados no `main` (PR #9); A11Y com axe-core (DEC-045). Vídeo, Prévia e Histórico seguem como protótipo até I5–I7 | DEC-044, DEC-045; `site/index.html`; testes E2E-PAI, E2E-UF, U-CSV, S-XSS, A11Y |
| I5 — IA | **Em andamento**: T5.1, T5.3–T5.6 feitos com cliente falso (DEC-046). Pacote `anthropic` 2.17.0 travado. Faltam: chave da Anthropic e limite de gasto (T5.2, sócio) e as rodadas reais IA-CHK e IA-RAS | DEC-046; `raiox_pessoas/ia.py`, `raiox_pessoas/numeros.py`, `site/numeros.js`; testes U-TETO, U-NUM, S-INJ |
| I6 — Prévia, assinatura e publicação | **Feito no código** (T6.1–T6.5, DEC-047): prévia em `edicoes/`, workflows `assinar`, `publicar`, `registrar-erro` e `rascunho`, rotas da API e abas Prévia, Vídeo e Histórico com dados reais. A primeira edição real depende do ciclo do mês e, para o rascunho da IA, da chave (T5.2) | DEC-047; `raiox_pessoas/publicacao.py`; testes I-ASS, I-PUB, S-PUB, I-ERR, E2E-PRV, E2E-VID, A11Y |
| I7 — Homologação e 1ª edição interna | **Em andamento**: T7.1 concluído: ciclo real de 2026-11 e conferência de todos os números com as fontes (119 pelas APIs e 232 pelos arquivos brutos), 0 divergências; 2 defeitos do painel achados e corrigidos (DEC-048). T7.2 feito (QA e UX independentes: pronto com ressalvas; achados altos corrigidos, o resto em DEC-049). Faltam: dados manuais (M1–M3, M5, M6), (as 3 edições de teste já saíram, DEC-050) T7.2 (QA e UX), T7.3 (auditoria, sócio) e T7.4 (publicação, sócio) | DEC-048; `ferramentas/conferir_fontes.py` e `ferramentas/conferir_arquivos_grandes.py`; TESTS 5 |

## Artefatos

| Artefato | Versão | Data | Observação |
|---|---|---|---|
| planejamento.md | 0.2 | 29/11/2026 | Pergunta central, público, inventário de fontes, 16 indicadores (M6 pela DEC-020), riscos |
| CONTEXTO.md | 0.1 | 29/11/2026 | Este arquivo |
| DECISOES.md | 2.0 | 05/12/2026 | Decisões DEC-001 a DEC-050 (DEC-038 a DEC-050: detalhes da execução), estado da transferência; hipóteses H1–H4 aceitas |
| SPEC.md | 0.9 | 02/12/2026 | Blocos Dívidas e Investimentos (DEC-036). Escopo, 16 indicadores (M4 redefinido; fontes confirmadas), regras RN01–RN23, requisitos não funcionais RNF01–RNF09, histórias H01–H19 |
| prototipo/index.html | 0.9 | 02/12/2026 | Blocos Dívidas e Investimentos; total investido (ANBIMA) como número do mês; contexto na Visão geral (DEC-036), aprovado (DEC-037). Antes, v0.8: Identidade visual da AF3 (DEC-033) sobre a v0.7 aprovada. Protótipo navegável descartável, dados fictícios (exceto ANBIMA, real de set/2026); visão geral + abas por bloco, mapa clicável, comparação de até 3 UFs, Investindo por produto/segmento/região, gráficos interativos, aba de vídeo, seletor ‹ ano mês ›. Abrir por servidor local (`.claude/launch.json`) |
| prototipo/anbima_dados.js | 1.0 | 30/11/2026 | Volume e contas da ANBIMA (Varejo + Private, ref. set/2026) extraídos das planilhas do sócio |
| dados_manuais/anbima/ | — | 30/11/2026 | Planilhas de Varejo e Private baixadas pelo sócio (camada manual, RN23) |
| ARQUITETURA.md | 0.5 | 02/12/2026 | Captação da poupança retirada (DEC-036). Etapa 6: arquitetura, fontes confirmadas, IA, segurança, custos, contratos e parecer de Arquitetura e Segurança |
| CONFORMIDADE.md | 0.2 | 02/12/2026 | Mudança da DEC-036. Autoverificação (Etapa 8) e obrigações da seção 10 |
| RESUMO_EXECUTIVO.md | 1.1 | 02/12/2026 | Plano para aprovação do sócio (Etapa 10), com a mudança da DEC-036 |
| PLAN.md | 0.2 | 02/12/2026 | DEC-036 (T3.3, T4.4). Incrementos I0–I7, tarefas, dependências, rastreabilidade; ANBIMA por comando local |
| TESTS.md | 0.2 | 02/12/2026 | Protótipo v0.9. Estratégia de testes, casos por regra, conferência dos números, DoD, QA/UX/auditoria |
| ferramentas/prototipo/ | — | 30/11/2026 | `anbima_extrai.py` e `ler_xlsx.py`: lógica de extração da ANBIMA usada no protótipo, base para o DEV |
| prototipo/mapa_br.js | 1.0 | 29/11/2026 | Malha das UFs do IBGE convertida em SVG (DEC-025) |
| UX_PARECER.md | 2.3 | 30/11/2026 | Dois pareceres de UX independentes (v0.1 e v0.3) e tratamento dos achados |
| BENCHMARK.md | 0.1 | 29/11/2026 | Referências nacionais e internacionais; adotar, evitar, diferenciar; propostas P1–P3 |

## Confidencialidade e fornecedores

Só dados públicos e agregados. IA autorizada: Anthropic (planejamento e execução) e OpenAI (auditoria). Ver DEC-006.

## Publicação

V1 interna, só para os sócios; abertura ao público decidida depois (DEC-007).
