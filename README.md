# Raio-X PF (nome provisório)

> **⚠ EM DESENVOLVIMENTO · versão de teste com dados não finais · não use para decisões**

Painel mensal que responde à pergunta **"O brasileiro está investindo ou se endividando?"**. Ele usa dados abertos e agregados (Banco Central, IBGE, Tesouro Transparente, CVM) e uma camada de contexto digitada à mão, sempre com a fonte citada (ANBIMA, CNC, Serasa, B3).

## Situação

O planejamento foi aprovado (pacote v1.1) e a **execução** concluiu o **I1** (Banco Central e IPCA) e o **I2** (SCR.data, Tesouro Direto, CVM e PNAD); o **I3** (camada manual: formulário, Functions e comando da ANBIMA) está em revisão. A coleta real das fontes abertas já roda (`python -m raiox_pessoas ciclo --mes AAAA-MM`; o Tesouro Direto baixa ~900 MB; o ciclo leva cerca de 30 min no Actions), mas o painel ainda mostra edições **fictícias** em `edicoes/`, exceto os números da ANBIMA.

- O protótipo navegável (`prototipo/`) usa **números fictícios**, exceto o bloco de investimentos da ANBIMA. Esse bloco traz números das Estatísticas de Varejo e de Private de set/2026, com crédito à ANBIMA.
- Os documentos de planejamento estão na raiz:

| Documento | Conteúdo |
|---|---|
| [CONTEXTO.md](CONTEXTO.md) | Índice e estado das etapas |
| [planejamento.md](planejamento.md) | Pergunta central, fontes e indicadores |
| [BENCHMARK.md](BENCHMARK.md) | Referências comparáveis |
| [SPEC.md](SPEC.md) | Requisitos, regras e histórias |
| [ARQUITETURA.md](ARQUITETURA.md) | Planejamento técnico |
| [PLAN.md](PLAN.md) | Plano de execução |
| [TESTS.md](TESTS.md) | Estratégia de testes |
| [CONFORMIDADE.md](CONFORMIDADE.md) | Autoverificação |
| [RESUMO_EXECUTIVO.md](RESUMO_EXECUTIVO.md) | Plano para aprovação |
| [DECISOES.md](DECISOES.md) | Registro de decisões |
| [UX_PARECER.md](UX_PARECER.md) | Pareceres de UX |

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `raiox_pessoas/` | Código Python 3.12 (validação, geração dos dados do painel, varredura de segurança) |
| `config/` | Fontes, IA, sócios (só apelidos) e lista fechada de indicadores |
| `edicoes/AAAA-MM/` | Fatos e leitura de cada edição (hoje fictícios) |
| `manual/` | Valores digitados na aba "Dados manuais" (`AAAA-MM.json`, gravados pelo workflow `dados-manuais`) |
| `manual/anbima/` | Números extraídos das planilhas da ANBIMA, com crédito (as planilhas ficam fora do git) |
| `functions/api/`, `painel_api/` | Functions do Cloudflare Pages (login do Access, apelido, disparo de workflow) |
| `site/` | Painel estático; `site/dados/edicoes.js` é gerado a partir de `edicoes/` |
| `prototipo/` | Protótipo v0.9 aprovado, guardado como referência |
| `tests/` | Testes (pytest e Playwright) |

## Rodar localmente

```
python -m venv .venv
.venv/Scripts/python -m pip install --require-hashes -r requirements-dev.txt
.venv/Scripts/python -m playwright install chromium
.venv/Scripts/python -m raiox_pessoas validar
.venv/Scripts/python -m raiox_pessoas site
.venv/Scripts/python -m pytest
python -m http.server 8765 --bind 127.0.0.1 --directory site
```

Testes das Functions: `node --test tests/functions/*.test.mjs`.

**ANBIMA (todo mês, no computador do sócio):** baixe no portal as planilhas de Varejo e de Private. Salve em `dados_manuais/anbima/varejo/` e `dados_manuais/anbima/private/`, que ficam fora do git. Depois rode `python -m raiox_pessoas anbima`. O comando confere as planilhas, grava `manual/anbima/AAAA-MM.json` e faz o commit local. Para só gravar, sem commit, use `--sem-commit`. Em seguida rode `python -m raiox_pessoas site` e `git push`.

Depois abra http://127.0.0.1:8765. Depois de mudar `edicoes/`, `config/` ou `manual/anbima/`, rode `python -m raiox_pessoas site` e faça o commit de `site/dados/edicoes.js` (o CI confere).

## Fontes e créditos

- Mapa: malha das UFs do IBGE (API de malhas v3).
- Investimentos por produto, segmento e região: ANBIMA, Estatísticas de Varejo e de Private (consolidado da indústria). A informação é pública e o crédito é da ANBIMA. Os valores não foram alterados.
- Dados do Banco Central sob licença ODbL.
- Os dados da B3 nunca são coletados de forma automatizada.
