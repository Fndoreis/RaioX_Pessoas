# CONFORMIDADE — Raio-X PF (nome provisório)

> Etapa 8 (autoverificação da especificação) e seção 10 das instruções do AF3-Planejador. Versão 0.2, 02/12/2026: mudança depois da aprovação (DEC-036). Antes, versão 0.1, 02/12/2026.
> Responsável pelo registro: AF3-Planejador. Verificação feita pelo próprio Planejador, sem independência; a revisão independente da Etapa 9 não se aplica (projeto Padrão, DEC-003).

## 1. Autoverificação da especificação (Etapa 8)

| Verificação | Estado | Evidência |
|---|---|---|
| Requisitos sem contradição entre si | **Concluída, com correções** | A varredura de 02/12/2026 achou textos desatualizados, todos corrigidos: SPEC v0.8 (H04, H05, H06 e H10) e ARQUITETURA v0.4 (ANBIMA pelo comando local, workflow `anbima` retirado, "repositório privado" → público, cota do Actions). Tensão registrada, não contradição: v1 interna (DEC-007) × repositório público (DEC-032). O painel e a divulgação seguem internos; o código e os documentos são públicos, com o aviso de versão de teste |
| Toda história no padrão mínimo, com critério de aceitação verificável | **Concluída** | 19 histórias (H01–H19). Todas têm história, objetivo e valor, regras, critérios no formato dado/quando/então (60 cenários), prioridade, dependências e restrições |
| Dependências identificadas | **Concluída** | Nas histórias (SPEC), nos incrementos (PLAN, seção 4) e nas tarefas do sócio (T0.4, T0.5, T3.2, T5.2, T7.3, T7.4) |
| Nenhuma decisão estrutural pendente | **Concluída** | DEC-031 a DEC-034. Fontes confirmadas (ARQUITETURA, seção 3); ANBIMA resolvida no PLAN, seção 2. O que resta como [I] é conferência de detalhe na implementação (cotas, comportamento do openpyxl com defusedxml, Access nas URLs de preview), com teste previsto, e não decisão |
| Protótipo alinhado à especificação | **Concluída** | Protótipo v0.9 aprovado (DEC-037) e citado na H13: blocos Dívidas e Investimentos, total investido como número do mês. Antes, v0.8 aprovada (DEC-034). Investimentos com a ANBIMA (H19), mapa e comparação (H14, RN22), vídeo (H18), prévia e gestão (H10–H12, H16, H17) |
| Orçamentos compatíveis com escopo e prazo | **Concluída** | Infraestrutura: R$ 0/mês previstos, teto R$ 50 (DEC-009). IA: ~R$ 17/mês previstos, teto R$ 50 (DEC-013), com trava antes da chamada (RN11). Prazo livre (DEC-011) |
| Confidencialidade e fornecedores autorizados registrados | **Concluída** | DEC-006: só dados públicos e agregados; Anthropic na execução, OpenAI na auditoria. DEC-032: nada de e-mail, segredo, microdado ou planilha original no repositório público, com teste (S-SEG) |
| Hipóteses explícitas e aceitas | **Concluída** | H1–H4 aceitas pelo sócio em 29/11/2026 (DECISOES). Interpretações marcadas como [I] na ARQUITETURA, com teste ou medição previstos |

## 2. Obrigações do planejamento (seção 10)

| Obrigação | Etapa | Estado | Referência | Responsável | Data |
|---|---|---|---|---|---|
| Fontes normativas consultadas, ou indisponibilidade declarada e regra provisória autorizada | 2 | **Concluída**: as fontes normativas não foram localizadas; regra provisória autorizada | DEC-001 | Sócio responsável | 29/11/2026 |
| Beneficiário e sócio responsável confirmados | 1 | **Concluída** | DEC-002; CONTEXTO | Sócio responsável | 29/11/2026 |
| Classificação registrada e confirmada conforme alçada | 1 | **Concluída**: Projeto Padrão | DEC-003 | Sócio responsável | 29/11/2026 |
| Confidencialidade e fornecedores autorizados verificados | 1 | **Concluída** | DEC-006, DEC-032 | Sócio responsável | 29/11 e 02/12/2026 |
| Investigação com perguntas mínimas respondidas | 2 | **Concluída** | planejamento.md; DEC-004 a DEC-019 | Planejador + sócio | 29/11/2026 |
| Discovery e benchmark com análise crítica | 3 | **Concluída** | BENCHMARK.md; DEC-020, DEC-021 | Planejador | 29/11/2026 |
| Especificação funcional (SPEC) | 4 | **Concluída** | SPEC.md v0.9 | Planejador | 02/12/2026 |
| Protótipo com UX convocado e aprovação registrada | 5 | **Concluída** | UX_PARECER.md (2 pareceres independentes); DEC-030, DEC-034 | Planejador, UX, sócio | 02/12/2026 |
| Planejamento técnico com especialistas e dois orçamentos | 6 | **Concluída** | ARQUITETURA.md v0.4; parecer de Arquitetura e Segurança (seção 11); DEC-031 a DEC-033 | Planejador + especialista | 02/12/2026 |
| Plano de execução e testes, com QA, UX e auditoria previstos | 7 | **Concluída** | PLAN.md, TESTS.md | Planejador | 02/12/2026 |
| Autoverificação | 8 | **Concluída** | Este arquivo, seção 1 | Planejador | 02/12/2026 |
| Revisão independente do plano | 9 | **Não aplicável**: projeto Padrão, não Crítico | DEC-003 | — | — |
| Aprovação do plano pelo sócio | 10 | **Concluída** | DEC-035; RESUMO_EXECUTIVO.md | Sócio responsável | 02/12/2026 |
| Alteração depois da aprovação (seção 7): impacto, artefatos, classificação, nova aprovação, adendo | 10 | **Concluída**: impacto analisado, artefatos atualizados, classificação mantida (Padrão), aprovação (DEC-037) e pacote v1.1 gerado | DEC-036, DEC-037 | Planejador; aprovação: sócio | 02/12/2026 |
| Pacote portátil e estados da transferência | 10 | **Gerado e disponibilizado; confirmação pendente** | DECISOES, "Estado da transferência"; tags `planejamento-v1.0` e `planejamento-v1.1` (vigente) | Planejador; confirmação: sócio ou DEV | 02/12/2026 |

## 3. Limitações declaradas

- As fontes normativas da AF3 (CONSTITUICAO, METODOLOGIA e calibrações) continuam indisponíveis. Vale a regra provisória da DEC-001, só para esta iniciativa.
- As verificações deste arquivo são do próprio Planejador. As validações independentes desta iniciativa foram:
  - os dois pareceres de UX;
  - o parecer de Arquitetura e Segurança.
- O consumo de IA do planejamento não é observável por aqui. Ele usa as assinaturas (DEC-013).
