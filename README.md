# Raio-X PF (nome provisório)

> **⚠ EM DESENVOLVIMENTO · versão de teste com dados não finais · não use para decisões**

Painel mensal que responde à pergunta **"O brasileiro está poupando, investindo ou se endividando?"**. Ele usa dados abertos e agregados (Banco Central, IBGE, Tesouro Transparente, CVM) e uma camada de contexto digitada à mão, sempre com a fonte citada (ANBIMA, CNC, Serasa, B3).

## Situação

O projeto está em **planejamento**, pela metodologia AF3. Ainda não há ciclo de coleta nem painel em funcionamento.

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

## Ver o protótipo

```
python -m http.server 8765 --bind 127.0.0.1 --directory prototipo
```

Depois abra http://127.0.0.1:8765.

## Fontes e créditos

- Mapa: malha das UFs do IBGE (API de malhas v3).
- Investimentos por produto, segmento e região: ANBIMA, Estatísticas de Varejo e de Private (consolidado da indústria). A informação é pública e o crédito é da ANBIMA. Os valores não foram alterados.
- Dados do Banco Central sob licença ODbL.
- Os dados da B3 nunca são coletados de forma automatizada.
