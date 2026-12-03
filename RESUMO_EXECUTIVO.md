# Resumo executivo — Raio-X PF (nome provisório)

> Etapa 10 do AF3-Planejador: o plano para a aprovação do sócio. Versão 1.1, 02/12/2026, com a mudança da DEC-036. A versão 1.0 foi aprovada na DEC-035.
> **EM DESENVOLVIMENTO · versão de teste com dados não finais · não use para decisões**

## Objetivo

Responder todo mês, primeiro para os sócios, à pergunta **"O brasileiro está investindo ou se endividando?"**. Cada número vem de dados abertos e tem fonte, e a leitura do mês é assinada.

**Sucesso da v1:** 3 edições internas seguidas sem erro. Depois disso, os sócios decidem se abrem ao público (DEC-008).

## Escopo

**Dentro da v1:**
- 16 indicadores em dois blocos, **Dívidas** e **Investimentos** (a poupança está em Investimentos), mais o contexto (SPEC, seção 3).
- Coleta automática do BCB, IBGE, Tesouro e CVM.
- Camada manual com fonte: CNC, Serasa, B3, ANBIMA e Relatório de Estabilidade Financeira (REF) do BCB.
- Rascunho e checagem por IA, revistos e assinados pelo sócio.
- Prévia e publicação por botão.
- Mapa por estado com comparação de até 3 estados.
- CSV da edição, vídeo opcional e registro de erros.

**Fora da v1:** painel público e marca definitiva, Pix, Observatório Febraban, perguntas do leitor respondidas por IA, coleta automática da B3 ou da ANBIMA, microdados, envio por Telegram ou LinkedIn.

## Protótipo

`prototipo/index.html` **v0.9, aprovado** (DEC-037; substitui a v0.8 da DEC-034):
- identidade visual da AF3;
- visão geral e abas;
- seletor ‹ ano mês ›;
- mapa clicável;
- Investimentos com os dados reais da ANBIMA de set/2026: o total investido (R$ 9,47 tri) é o número do mês.

## Arquitetura

- **Ciclo:** em Python no GitHub Actions; o repositório público é a única fonte de verdade.
- **Painel:** estático, no Cloudflare Pages com login do Access.
- **IA:** Anthropic Opus 5.5, sem web e sem ferramentas. Há uma trava que recusa qualquer número do texto que não exista nos dados do mês.
- **ANBIMA:** comando local, e só os números vão ao repositório.

Detalhes em ARQUITETURA.md v0.4.

## Orçamentos

| Linha | Teto | Previsto |
|---|---|---|
| Entregável (infraestrutura) | R$ 50/mês | **R$ 0/mês** (planos grátis) |
| Consumo de IA em produção | R$ 50/mês | **~R$ 17/mês**, com trava antes de cada chamada |
| Desenvolvimento e auditoria | Assinaturas atuais | Sem custo extra |

## Principais riscos

| Risco | Tratamento |
|---|---|
| Número errado publicado | Trava de números, conferência de 100% na 1ª edição, QA, auditoria |
| Mudança de layout ou atraso de fonte | Testes de contrato, selo de defasagem, a fonte nunca derruba o ciclo |
| Segurança do painel e das entradas | Login do Access validado, token mínimo, parser endurecido, nada sensível no repositório público |
| Custo de IA | Teto em R$ conferido antes da chamada |

## Sequência

```
I0 Fundação → I1 BCB/IPCA → I2 demais fontes ─┐
         └──► I3 Camada manual ───────────────┴► I4 Painel real → I5 IA → I6 Prévia/Publicar → I7 Homologação e 1ª edição
```

Prazo livre (DEC-011). Detalhes em PLAN.md e TESTS.md.

## O que depende do sócio

**Agora:** nada. O plano foi aprovado (DEC-035) e a mudança da DEC-036 também (DEC-037). Falta só confirmar o recebimento do pacote v1.1 no ambiente do AF3-DEV.

**Ao longo da execução:**
- ligar o Cloudflare Pages e o Access (T0.4);
- proteger o ramo principal (T0.5);
- cadastrar o token da Function (T3.2) e a chave da Anthropic com limite de gasto (T5.2);
- acionar a auditoria pela OpenAI (T7.3);
- publicar a 1ª edição (T7.4).

**Todo mês:** baixar as planilhas da ANBIMA e rodar um comando; digitar a camada manual; revisar, assinar e publicar. São cerca de 30 minutos.

## Estado da metodologia

- Etapas 0 a 8 concluídas (CONFORMIDADE.md).
- Etapa 9 não se aplica (projeto Padrão).
- Etapa 10: plano aprovado (DEC-035), mudança aprovada (DEC-037) e pacote v1.1 gerado, que substitui o v1.0.
