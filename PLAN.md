# PLAN — Raio-X PF (nome provisório), v1 interna

> Etapa 7 (plano de execução) do AF3-Planejador. Versão 0.2, 02/12/2026: blocos Dívidas e Investimentos (DEC-036). Antes, versão 0.1, 02/12/2026.
> Base: [SPEC.md](SPEC.md) v0.9 (H01–H19, RN01–RN23, RNF01–RNF09), [ARQUITETURA.md](ARQUITETURA.md) v0.5, protótipo v0.9 (DEC-036). Testes em [TESTS.md](TESTS.md).
> **[P]** = padrão do Planejador, contestável.

## 1. Como ler

- A implementação vai em **8 incrementos (I0–I7)**. Cada um termina com algo que se vê funcionando e com os testes dele verdes.
- Cada tarefa (T) aponta as histórias (H), as regras (RN/RNF) e os testes (ver TESTS.md) que cobre.
- **Quem faz:**
  - **DEV**: o AF3-DEV.
  - **Sócio**: só o que exige conta, segredo ou decisão.
- O agente nunca cadastra segredos nem cria contas.

## 2. Decisão de execução: planilhas da ANBIMA

**[P]** O sócio continua baixando as duas planilhas no portal e salvando em `dados_manuais/anbima/` no seu computador. Essa pasta fica fora do git (DEC-032).

Depois, ele roda **um comando local**:

```
python -m raiox_pessoas anbima
```

O comando:
1. aplica as proteções do parser (ARQUITETURA 7.3);
2. extrai só os números;
3. confere as somas;
4. grava `manual/anbima/AAAA-MM.json`, com crédito à ANBIMA;
5. faz o commit desse JSON.

O ciclo no Actions lê o JSON e nunca vê o arquivo `.xlsx`. Assim não se redistribui o arquivo, não entra um novo serviço (bucket) nem um novo token, e o RNF02 (rodar localmente) já é exigido.

Alternativa descartada: um bucket privado no Cloudflare R2 com upload pela aba. Exigiria mais um serviço, mais um token e mais código.

## 3. Incrementos

### I0 — Fundação

| T | Tarefa | Quem | Cobre |
|---|---|---|---|
| T0.1 | Estrutura do pacote `raiox_pessoas` (Python 3.12), `pyproject`, `requirements` com hash, `config/` (fontes, ia, socios por apelido) | DEV | RNF02 |
| T0.2 | Workflow `testes` em todo push/PR: lint, testes unitários, teste de domínios proibidos (`b3.com.br`), checagem de e-mail e segredo no diff | DEV | RN05, RNF09, DEC-032 |
| T0.3 | Mover o protótipo v0.9 para `site/` como base do painel, com os dados lidos de `edicoes/` (ainda fictícios) | DEV | H13 |
| T0.4 | Projeto no Cloudflare Pages ligado ao repositório. Access no domínio **e** nas URLs de preview | **Sócio** (DEV orienta) | RNF03, E4 |
| T0.5 | Proteção do ramo `main`: só por PR ou pelos workflows; checagens obrigatórias | **Sócio** | ARQUITETURA 7.2 |

**Pronto quando:** o painel fictício abre com login no Pages e o workflow `testes` passa.

### I1 — Coleta do BCB e do IPCA (Brasil)

| T | Tarefa | Quem | Cobre |
|---|---|---|---|
| T1.1 | Cliente SGS genérico (`config/fontes.yaml`): A1 (29037/29038), A2 (29035), A3 (21084/21112), A5 (20541), A6 (7836) | DEV | H01, RN01, RN04 |
| T1.2 | IPCA (SIDRA 1737) e deflação de valores em R$ | DEV | H05, RN03 |
| T1.3 | `fatos.json` com o esquema da ARQUITETURA 9.1; estado `ok`, `defasado` ou `indisponivel` | DEV | RN04, RN18, RNF07 |
| T1.4 | Critério de disponibilidade por fonte e rodada leve diária | DEV | ARQUITETURA 9.4 |

**Pronto quando:** `python -m raiox_pessoas ciclo --mes AAAA-MM` gera `fatos.json` real para A1–A3, A5, A6 e A10, local e no Actions.

### I2 — Demais fontes automáticas

| T | Tarefa | Quem | Cobre |
|---|---|---|---|
| T2.1 | SCR.data: inadimplência e carteira PF por UF e por faixa de renda | DEV | H02, RN13 |
| T2.2 | Tesouro Direto: leitura em blocos do CSV, agregados por UF, idade e gênero, "< 20", descarte do arquivo | DEV | H03, RN10, RNF08 |
| T2.3 | CVM Perfil Mensal: cotistas PF varejo e private | DEV | H04 |
| T2.4 | PNAD (SIDRA 6390 e 5436): rendimento real, com o selo de pesquisa | DEV | H05, RN02 |
| T2.5 | Medir o tempo do ciclo completo no Actions; se passar de 60 min, rever T2.2 | DEV | ARQUITETURA 8.1 |

### I3 — Camada manual

| T | Tarefa | Quem | Cobre |
|---|---|---|---|
| T3.1 | Function de entrada: JWT do Access, lista de e-mails em variável secreta convertida em apelido, POST + Origin, limites de tamanho; falha fechada | DEV | RNF03, ARQUITETURA 7.1 |
| T3.2 | Token fine-grained (`actions:write`, só este repositório, 90 dias) cadastrado como segredo da Function | **Sócio** | RN16, E9 |
| T3.3 | Aba "Dados manuais" real: M1, M2 (tabela colada), M3, M5 e M6, com link obrigatório; workflow `dados-manuais` valida o esquema e grava `manual/AAAA-MM.json` | DEV | H06, RN01, RN02, RN14 |
| T3.4 | Comando local `anbima` (seção 2) com o parser endurecido e a extração por rótulo (base: `ferramentas/prototipo/`) | DEV | H19, RN23 |

### I4 — Painel com dados reais

| T | Tarefa | Quem | Cobre |
|---|---|---|---|
| T4.1 | Visão geral, abas e seletor ‹ ano mês › lendo `edicoes/` | DEV | H13, RN04, RN19 |
| T4.2 | Gráficos com datas reais, tabela equivalente, cor neutra nas variações, notas de quebra | DEV | RN12, RN17, RN20, RNF04 |
| T4.3 | Mapa por UF e comparação de até 3 estados | DEV | H14, RN22 |
| T4.4 | Investimentos com a ANBIMA: total investido como número do mês; produto, segmento e região | DEV | H19, RN23 |
| T4.5 | CSV da edição, com crédito às fontes | DEV | H15 |
| T4.6 | Renderização só com `textContent`; links manuais de domínios permitidos | DEV | ARQUITETURA 6.1 |

### I5 — IA

| T | Tarefa | Quem | Cobre |
|---|---|---|---|
| T5.1 | Cliente Anthropic (`claude-opus-5-5`, esforço `medium`, saída estruturada, sem ferramentas, `fallbacks`) | DEV | E8 |
| T5.2 | `ANTHROPIC_API_KEY` como segredo do GitHub; limite de gasto no console | **Sócio** | RN16, RN11 |
| T5.3 | Teto: estimativa do pior caso antes, `custos/AAAA-MM.json` depois, teto em R$ com câmbio em `config` | DEV | H17, RN11 |
| T5.4 | Checagem do mês e conferência da digitação | DEV | H08, H07 |
| T5.5 | Rascunho e veredito (só indicadores de registro) | DEV | H09, RN06, RN15 |
| T5.6 | Validador de números (ARQUITETURA 6.3), no navegador e em Python | DEV | RN07 |

### I6 — Prévia, assinatura e publicação

| T | Tarefa | Quem | Cobre |
|---|---|---|---|
| T6.1 | Aba "Prévia": fatos, checagem, rascunho editável, lista de bloqueios e alertas | DEV | H11, RN08 |
| T6.2 | Workflow `assinar` (texto, sha256, apelido) | DEV | H10, RN08 |
| T6.3 | Workflow `publicar`: refaz RN07, RN08 e RN21 no servidor e grava `publicado.json` | DEV | H12, RN06 |
| T6.4 | Vídeo da edição (youtube-nocookie, sem tocar sozinho, confirmação) | DEV | H18, RN21 |
| T6.5 | Histórico, erratas, registro de erros e contador de edições seguidas sem erro | DEV | H16, RN09 |

### I7 — Homologação e 1ª edição interna

| T | Tarefa | Quem | Cobre |
|---|---|---|---|
| T7.1 | Ciclo de ponta a ponta com dados reais de um mês já fechado; conferência número a número com as fontes | DEV + QA | DEC-008 |
| T7.2 | Validação de QA (contexto separado) e de UX (contexto separado) | QA, UX | TESTS 5 |
| T7.3 | Auditoria independente por OpenAI, com os artefatos originais | **Sócio** aciona | DEC-006 |
| T7.4 | 1ª edição interna publicada pelo sócio; começa a contagem de 3 edições sem erro | **Sócio** | DEC-008 |

## 4. Dependências

```
I0 ──► I1 ──► I2 ──┐
  │                ├──► I4 ──► I5 ──► I6 ──► I7
  └──► I3 ─────────┘
```

- **I3** precisa só do I0. As Functions (T3.1) e o comando local (T3.4) independem da coleta.
- **I4** precisa de fatos reais (I1, I2) e da camada manual (I3).
- **I5** precisa do `fatos.json` completo e do validador de números (T5.6). T5.6 pode adiantar.
- Bloqueios do sócio, por incremento: T0.4 e T0.5 (I0), T3.2 (I3), T5.2 (I5), T7.3 e T7.4 (I7).

## 5. Estimativa e orçamento

- **[I]** Esforço de implementação: 8 incrementos de tamanho pequeno a médio. O I2 (Tesouro e SCR.data) e o I6 (fluxo de publicação) são os maiores. O prazo é livre (DEC-011).
- **Desenvolvimento:** usa as assinaturas atuais (DEC-013), sem custo extra.
- **Infraestrutura:** R$ 0/mês previstos, teto de R$ 50 (DEC-009).
- **IA em produção:** ~R$ 17/mês previstos, teto de R$ 50 (DEC-013). Durante o desenvolvimento, as chamadas de teste da IA contam no mesmo teto. Por isso usam fatos pequenos e poucas rodadas.

## 6. Rastreabilidade (história → tarefas)

| História | Tarefas | Testes (TESTS.md) |
|---|---|---|
| H01 | T1.1, T1.3 | U-SGS, C-SGS |
| H02 | T2.1 | C-SCR, U-AGR |
| H03 | T2.2 | U-TD, C-TD, P-TD |
| H04 | T2.3 | C-CVM |
| H05 | T1.2, T2.4 | U-DEF, C-SIDRA |
| H06 | T3.3 | S-FN, U-MAN, E2E-MAN |
| H07 | T5.4 | IA-CHK |
| H08 | T1.3, T5.4 | U-QUAL, IA-CHK |
| H09 | T5.5, T5.6 | U-NUM, IA-RAS |
| H10 | T6.2 | I-ASS |
| H11 | T6.1 | E2E-PRV |
| H12 | T6.3 | I-PUB, S-PUB |
| H13 | T0.3, T4.1, T4.2 | E2E-PAI, A11Y |
| H14 | T4.3 | E2E-UF |
| H15 | T4.5 | U-CSV |
| H16 | T6.5 | I-ERR |
| H17 | T5.3 | U-TETO |
| H18 | T6.4 | E2E-VID |
| H19 | T3.4, T4.4 | S-XLSX, U-ANB |
