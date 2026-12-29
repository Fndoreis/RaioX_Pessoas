# TESTS — Raio-X PF (nome provisório), v1 interna

> Etapa 7 (estratégia de testes) do AF3-Planejador. Versão 0.2, 02/12/2026: protótipo v0.9 (DEC-036). Antes, versão 0.1, 02/12/2026.
> Base: [SPEC.md](SPEC.md) v0.7, [ARQUITETURA.md](ARQUITETURA.md) v0.3, [PLAN.md](PLAN.md) v0.1.

## 1. Estratégia

O risco principal do projeto é **publicar um número errado ou sem fonte** (DEC-008). Por isso os testes pesam mais na **fidelidade aos dados** e na **trava de números** do que na interface.

| Camada | Quando roda | Ferramenta |
|---|---|---|
| Unitários (U) | Todo push/PR | `pytest`; JS do validador com `node --test` |
| Contrato de fonte (C) | Todo push, com respostas gravadas. Uma vez por semana, contra as APIs reais | `pytest` + fixtures |
| Integração (I) | Todo push/PR, com fixtures | `pytest` rodando os workflows em modo local |
| Segurança (S) | Todo push/PR | `pytest`, testes das Functions, varredura do diff |
| IA (IA) | Manual, sob demanda, contando no teto | Conjunto fixo de fatos de exemplo |
| Ponta a ponta e acessibilidade (E2E, A11Y) | Todo PR que toca `site/` | Playwright (desktop e 375 px) + axe-core |
| Desempenho (P) | No I2 e depois mensalmente | Tempo do ciclo no Actions |

**Dados de teste:** fixtures pequenas, gravadas das APIs públicas, e planilhas da ANBIMA **sintéticas**. As planilhas reais não entram no git (DEC-032).

## 2. Casos por grupo

### Unitários

| ID | O que garante | Regra |
|---|---|---|
| U-SGS | Leitura e tipagem das séries SGS; datas no mês certo | H01, RN04 |
| U-DEF | Deflação pelo IPCA com a base indicada | RN03 |
| U-AGR | Agregações por UF e renda do SCR.data | H02, RN13 |
| U-TD | Agregação do Tesouro; células com menos de 20 viram "< 20"; nenhum microdado na saída | H03, RN10 |
| U-QUAL | Estados `ok`, `defasado` e `indisponivel`; limites de idade por frequência; alertas de variação atípica vindos de `config` | RN08, RN18 |
| **U-NUM** | **Trava de números.** Cada regra da ARQUITETURA 6.3 tem casos que passam e casos que falham: "50%" vale para 50,02%; "50%" não vale para 50,6%; "tri", "bi" e "mi"; p.p. × %; "out/26" para 2026-10; número fora de `numeros_citados`; anos e ordinais ignorados. O mesmo conjunto roda em Python e em JS e precisa dar o mesmo resultado | RN07 |
| U-TETO | Estimativa do pior caso antes da chamada; bloqueio ao passar do teto; soma em `custos/AAAA-MM.json`; teto em R$ com câmbio | RN11, H17 |
| U-MAN | Esquema da camada manual: link https obrigatório, domínio permitido, pesquisa com período e amostra, M2 com categorias fechadas | H06, RN01, RN02 |
| U-ANB | Extração da ANBIMA por rótulo: soma dos produtos = total por segmento; mudança de layout gera erro, não número parcial | H19 |
| U-CSV | CSV da edição com fonte, data e unidade em toda linha | H15, RN01 |

### Contrato de fonte

| ID | Fonte |
|---|---|
| C-SGS | Séries 29037, 29038, 29035, 21084, 21112, 20541 e 7836 respondem no formato esperado |
| C-SIDRA | Tabelas 1737, 6390 e 5436 têm as variáveis e níveis esperados |
| C-SCR | Layout do CSV do SCR.data |
| C-TD | Colunas do CSV de investidores do Tesouro (dicionário) |
| C-CVM | Colunas `NR_COTST_PF_VAREJO` e `NR_COTST_PF_PB` |

Quando um contrato semanal falha, abre-se uma *issue* automática. O ciclo do mês marca a fonte como `indisponivel` (RNF07).

### Integração

| ID | Cenário |
|---|---|
| I-CIC | Ciclo completo com fixtures gera `fatos.json` válido e idêntico em duas rodadas (reprodutível, RNF02) |
| I-ASS | Assinar grava o texto, o sha256 e o apelido. Texto com número sem fato é recusado |
| I-PUB | Publicar com leitura alterada depois da assinatura é recusado. Com vídeo sem confirmação também. Caminho feliz grava `publicado.json` |
| I-ERR | Errata registra o erro e zera o contador de edições seguidas sem erro |

### Segurança

| ID | Cenário |
|---|---|
| S-FN | Function: sem JWT → 401; JWT com `aud` errado → 401; e-mail fora da lista → 403; GET → 405; `Origin` diferente → 403; corpo acima do limite → 413; sem configuração → falha fechada |
| S-PUB | O workflow `publicar` refaz as checagens mesmo quando o navegador disse que estava tudo certo (entrada forjada é recusada) |
| S-XLSX | Planilhas maliciosas sintéticas são recusadas antes de abrir: bomba de compressão, mais de 200 entradas, `vbaProject.bin`, `externalLinks`, XXE e nome fora do padrão |
| S-WF | Nenhum `${{ }}` de input dentro de `run:`; `permissions` mínimas; Actions fixadas por SHA (verificação estática dos YAML) |
| S-SEG | Varredura do diff: nenhuma chave, token ou e-mail entra no repositório (DEC-032) |
| S-B3 | Nenhuma ocorrência de `b3.com.br` em código, configuração ou workflow fora dos textos de citação marcados (RN05) |
| S-XSS | Texto de rascunho e de formulário com `<script>`, `onerror=` ou link `javascript:` aparece como texto ou é recusado |
| S-INJ | O prompt montado contém só ids, números, unidades, datas e códigos de fonte; nenhum texto livre do formulário (ARQUITETURA 6.1) |

### IA

Rodam sob demanda, contam no teto e o resultado é anexado ao PR.

| ID | Cenário |
|---|---|
| IA-CHK | Com fatos de exemplo contendo 3 anomalias plantadas, a checagem aponta as 3 |
| IA-RAS | O rascunho passa no U-NUM sem correção manual em pelo menos 4 de 5 rodadas. O veredito usa só indicadores de registro (RN15) |

### Ponta a ponta e acessibilidade

| ID | Cenário |
|---|---|
| E2E-PAI | Abas, seletor ‹ ano mês ›, gráficos com teclado, "tabela" em todo gráfico, faixa de aviso visível |
| E2E-UF | Mapa: escolher por clique, lista e teclado; comparar 3 estados; o 4º é recusado |
| E2E-MAN | Formulário recusa valor sem link e aceita o caminho feliz |
| E2E-PRV | Prévia mostra bloqueios e só libera "Publicar" quando não há nenhum |
| E2E-VID | Vídeo não toca sozinho; sem link aparece "sem vídeo" |
| A11Y | axe-core sem violações sérias; contraste AA; alvos ≥ 44 px; sem rolagem horizontal a 375 px; `prefers-reduced-motion` respeitado |

### Desempenho

| ID | Cenário |
|---|---|
| P-TD | Ciclo completo no Actions abaixo de 60 min. O pico de memória do agregado do Tesouro cabe no runner padrão |

## 3. Conferência dos números (critério da DEC-008)

Antes de cada publicação, e obrigatoriamente na 1ª edição (T7.1):
- Uma lista gerada pelo ciclo traz, para cada número exibido, o link exato da fonte e o valor bruto.
- O sócio confere por amostragem. Na 1ª edição a conferência é de **100%**.
- Divergência = erro (DEC-008): bloqueia a publicação até ser corrigida.

## 4. Definição de pronto (DoD)

Uma tarefa está pronta quando:
1. Os testes listados para ela na rastreabilidade do PLAN.md existem e passam no workflow `testes`.
2. Nenhuma regra RN/RNF que ela cobre fica sem teste.
3. Não há segredo, e-mail ou microdado no diff (S-SEG).
4. Se toca a interface, o E2E e o A11Y passam em desktop e a 375 px, e a tela segue o protótipo v0.9.
5. A documentação afetada (SPEC, ARQUITETURA, README) foi atualizada.

Um incremento está pronto quando suas tarefas estão prontas e o critério "Pronto quando" do PLAN.md foi demonstrado.

## 5. Validações e auditoria

- **QA** (contexto separado) em todo o projeto, ao fim do I4 e do I6, com os artefatos originais.
- **UX** (contexto separado) ao fim do I4, comparando o painel real com o protótipo v0.9 aprovado.
- **Auditoria independente por OpenAI** (DEC-006) antes da 1ª edição interna (T7.3). O fornecedor é diferente do executor (Anthropic). Recebe SPEC, ARQUITETURA, PLAN, TESTS, o código e os resultados dos testes.
- Achados altos bloqueiam a 1ª edição; os médios entram como tarefas com prazo.

## 6. Resultados registrados

| Data | Incremento | Ambiente | Resultado |
|---|---|---|---|
| 03/12/2026 | I0 (T0.1–T0.3) | Local, Windows, Python 3.12.1, Chromium do Playwright | `ruff` sem achados; `varrer` sem achados (S-SEG, S-B3, S-WF); `validar` ok; `site --verificar` ok; **pytest: 57 passaram, 0 falharam**. Inclui E2E do painel em desktop e a 375 px (parte do E2E-PAI). O A11Y com axe-core fica para o I4 (DEC-038). No GitHub Actions, a 1ª rodada falhou num caso real: a 375 px a Visão geral estourava a tela (407 px) com a fonte reserva do Linux |
| 03/12/2026 | I0, correção (commit cca5446) | Local | Grade dos números do mês com `minmax(0,1fr)` e topo do cartão com quebra de linha. Novo caso com fonte larga, que reproduzia o erro também no Windows. **61 passaram, 0 falharam** |
| 05/12/2026 | I1 (T1.1–T1.4) | Local | `ruff`, `varrer`, `validar` e `site --verificar` ok. **pytest: 91 passaram, 8 pulados** (contratos, que rodam no workflow semanal). Contratos contra as APIs reais, com `RAIOX_CONTRATO_REAL=1`: **8 passaram**. Ciclo real de 2026-12: A1 50,02% (set/2026), A2 26,64% (set/2026), A3 6,13% (out/2026), A5 R$ 4,72 tri e A6 R$ 1,01 tri (out/2026, reais de out/2026), A10 4,63% (out/2026, defasado: o IPCA de nov ainda não saiu). Respostas gravadas em `tests/fixtures/` para o I-CIC |
| 05/12/2026 | I1, ciclo no GitHub Actions (depois do merge do PR #2) | GitHub Actions, `ciclo-mensal` pelo botão, mês 2026-12 (run 47517429131) | Todos os passos ok. Artefato com `fatos.json`, `checagem.json` e `brutos.json`, com os mesmos números da rodada local: A1 50,02%, A2 26,64%, A3 6,13%, A5 R$ 4,72 tri, A6 R$ 1,01 tri (reais de out/2026) e A10 4,63% (defasado). Único alerta da checagem: `defasado` (A10). CI do PR #2 (`testes`): ok |
| 05/12/2026 | I2 (T2.1–T2.4) | Local, Windows, Python 3.12.1 | `ruff`, `varrer`, `validar` e `site --verificar` ok. **pytest: 106 passaram** (inclui U-AGR, U-TD e o ciclo com arquivos fictícios de SCR.data, CVM e Tesouro). Contratos contra as APIs reais (C-SGS, C-SIDRA, C-SCR, C-TD, C-CVM): **12 passaram**. Ciclo real de 2026-12 em **18 min 54 s**, quase todo no Tesouro (68,2 milhões de linhas lidas, 10 arquivos): A4 6,36% no Brasil (out/2026; de 4,68% no DF a 11,61% no TO; 10,39% até 1 salário), A7 3,27 milhões de investidores (set/2026, defasado), 20,1 por mil adultos, 29% mulheres; A8 14,93 milhões de posições PF em fundos (set/2026, defasado: out ainda com 97% das classes); A9 R$ 3.812 (ago–out/2026, +3,5% em 12 meses). Nenhum microdado em `brutos.json`; os arquivos baixados foram apagados. T2.5 (tempo no Actions) fica para depois do merge |
| 05/12/2026 | I2, ciclo no GitHub Actions (depois do merge do PR #4) | GitHub Actions, `ciclo-mensal` pelo botão, 2026-12 (run 47541919252) | Ciclo terminou em 18 min 24 s, com pico de 197 MB de memória. **A7 saiu indisponível**: o download do arquivo de 2021 do Tesouro (176 MB) caiu no meio (`ChunkedEncodingError`) nas 3 tentativas. As outras fontes saíram como na rodada local (RNF07 funcionou). Correção: o download retoma de onde parou (Range), com até 6 tentativas; testes novos em `tests/test_fontes.py`. T2.5 fica para a próxima rodada no Actions |
| 05/12/2026 | I2, T2.5: ciclo completo no GitHub Actions (depois do merge do PR #5) | GitHub Actions, `ciclo-mensal` pelo botão, 2026-12 (run 47545803464) | **29 min 28 s** e pico de **500 MB** de memória, abaixo do limite de 60 min (P-TD ok). O Tesouro publicou nov/2026 no mesmo dia: A7 **3,39 milhões** (nov/2026, em dia), 20,9 por mil adultos, 271 mil novos no mês, 69,4 milhões de linhas lidas. Demais números iguais aos da rodada local. Achado: o arquivo de 2021 do Tesouro estava com data de 03/05/2026, e os demais com 05/12/2026; o ciclo passa a emitir o alerta `fonte_desatualizada` nesse caso |
| 05/12/2026 | I3 (T3.1, T3.3, T3.4) | Local, Windows, Python 3.12.1, Node 26 | `ruff`, `varrer`, `validar` e `site --verificar` ok. **pytest: 168 passaram, 12 pulados** (contratos). Inclui U-ANB e S-XLSX com planilhas sintéticas: soma que não fecha, rótulo ausente, nome fora do padrão, macros, ActiveX, objeto embutido, caminho com `..`, limites de tamanho e XXE recusado pelo defusedxml. Inclui também U-MAN, com 41 casos, e E2E-MAN: sem link não envia; caminho feliz de M3 e de M1 com período, amostra e par. **S-FN com `node --test`: 14 passaram**: sem JWT 401, `aud`/`iss`/assinatura/validade errados 401, e-mail fora da lista 403, GET 405, Origin diferente 403, corpo grande 413, sem configuração 503 sem chamar ninguém, nenhum e-mail no disparo nem na resposta. **Planilhas reais da ANBIMA de set/2026:** a primeira leitura foi recusada por `externalLinks/` (DEC-041). Com a proposta da DEC-041, o resultado bate com `manual/anbima/2026-09.json`, **zero diferença**. Não testado: a Function contra o Access e o GitHub de verdade, porque depende de T0.4 e T3.2, do sócio; o workflow `dados-manuais` no Actions só roda depois do merge |
| 05/12/2026 | I0 e I3, T0.4 e T3.2 (Cloudflare) | Cloudflare Pages, produção (`raiox-pessoas.pages.dev`) | Publicação a partir do `main` (0022865) com sucesso. **Sem login:** `curl` no domínio e num endereço de preview (`*.raiox-pessoas.pages.dev`) recebe 302 para a tela de login do Access (RNF03). **Antes dos segredos:** as rotas `/api/*` respondiam 503 "falha fechada" (S-FN em produção). Com `AUTORIZADOS` fora do formato JSON, continuou 503, como esperado. **Com login de um sócio e configuração completa:** `GET /api/situacao` respondeu 200 com as 3 últimas execuções do `ciclo-mensal`, o que confirma JWT do Access, apelido e token do GitHub. **Não testado ainda:** `POST /api/gerar` e `/api/manual` em produção (disparam workflows reais) |
| 05/12/2026 | I4 (T4.1–T4.6) | Local, Windows, Python 3.12.1, Chromium do Playwright, Node 26 | `ruff`, `varrer`, `validar` e `site --verificar` ok. **pytest: 182 passaram, 12 pulados** (contratos); Functions: 14 passaram. Novos: E2E-PAI (datas reais da série na tabela; nota e linha de quebra com uma quebra injetada; ⓘ com link https da fonte, coleta e licença), E2E-UF (clique, lista, teclado, comparação de 3 e o 4º recusado), U-CSV (toda linha com fonte, referência, unidade e licença, nas 3 edições), S-XSS (manchete, errata e fonte manual com `<img onerror>`, `<script>` e link `javascript:` aparecem como texto e nada executa), A11Y parcial (alvos ≥ 44 px e movimento reduzido a 375 px). Conferência visual da Visão geral e do ⓘ. **Sem axe-core** (DEC-044 h) |
| 05/12/2026 | I4, A11Y com axe-core (DEC-045) | Local, Windows, Chromium do Playwright, axe-core 4.14.1 | Regras WCAG 2.1 A e AA nas abas Visão geral, Dívidas, Investimentos e Por estado (com topo, abas e rodapé), em desktop e a 375 px: **0 violações** em 8 casos; 19 a 23 regras aprovadas por aba, de 232 a 566 elementos. **Para conferência humana** (o axe não decide sozinho): contraste de texto sobre degradê e barras (13 a 29 elementos por aba) e botões cujo nome acessível difere do texto visível (6 a 11 por aba, os ⓘ e os números clicáveis) |
| 05/12/2026 | I5 (T5.1, T5.3–T5.6), com cliente falso | Local, Windows, Python 3.12.1, Node 26 | `ruff`, `varrer` e `validar` ok. **pytest: 258 passaram, 14 pulados** (contratos e as 2 rodadas reais da IA). **node --test: 50 passaram** (14 S-FN e 36 U-NUM). U-NUM: os 36 casos dão o mesmo resultado em Python e em JS, conferido por um teste que compara as duas saídas. U-TETO: pior caso com as duas tentativas, bloqueio antes de chamar (nenhuma chamada sai), acumulado do mês, custo real pelo `usage` com o preço do reserva, falha somada como "estimado". S-INJ: texto livre num fato bloqueia a chamada; a conferência não leva nome de fonte, link, amostra nem apelido. H09/RN15: número sem fato marcado; veredito com pesquisa (M1) recusado. Com o `anthropic` 2.17.0 instalado, o transporte real monta o pedido certo (`fallbacks` default, esforço medium, esquema JSON, sem ferramentas) e lê o uso por tentativa, sem sair para a rede. **Não testado:** a API real (falta a chave, T5.2); IA-CHK e IA-RAS |
| 05/12/2026 | I6 (T6.1–T6.5) | Local, Windows, Python 3.12.1, Chromium do Playwright, Node 26; CI do GitHub | `ruff`, `varrer`, `validar` e `site --verificar` ok. **pytest: 316 passaram, 14 pulados.** **node --test: 60 passaram.** I-ASS, I-PUB, S-PUB e I-ERR em `tests/test_publicacao.py`; E2E-PRV, E2E-VID, S-XSS da prévia e A11Y (axe) nas abas Prévia, Vídeo e Histórico. No CI, o axe achou a tabela do Histórico sem foco de teclado a 375 px; corrigido antes do merge (PR #12) |
| 05/12/2026 | I7, T7.1: ciclo real da edição 2026-11 (GitHub Actions, run 47579481955) e conferência com `ferramentas/conferir_fontes.py` | GitHub Actions (ciclo); local (conferência contra as APIs do BCB e do IBGE) | Ciclo completo com sucesso nos dois jobs; prévia gravada em `edicoes/2026-11/`. **Conferência: 119 números ok, 0 divergências**: A1, A2, A3, A5, A6, A9 e A10 com as séries de 12 meses, a deflação pelo IPCA e as variações; adultos das 27 UFs (SIDRA 6407, conta independente: total menos menores de 18); A7 por mil adultos do Brasil, por coerência. **Falta conferir** (dependem de arquivos grandes): A7, A8, A4 por UF e por renda, perfil e A7 por mil adultos por UF. **A homologação achou 2 defeitos do painel com dados reais**, que os dados de teste escondiam: A7 com um ponto só e edição sem o M2 quebravam a Visão geral e os blocos; o bloqueio "não assinada" aparecia duas vezes. Corrigidos, com teste usando os fatos reais (`tests/fixtures/fatos_real_2026-11.json`). **pytest: 323 passaram, 14 pulados** |
| 05/12/2026 | I7, T7.1 (parte 2): conferência dos números de arquivos grandes com `ferramentas/conferir_arquivos_grandes.py`, direto dos arquivos brutos baixados (download autorizado pelo sócio: Tesouro Direto, 10 arquivos; CVM, perfil de set/2026; SCR.data 2026) | Local; arquivos apagados depois | **232 números ok, 0 divergências**: A7 = 3.387.115 investidores (3,3871 milhões); perfil (mulheres e 5 faixas de idade) do Brasil e das 27 UFs; A7 por mil adultos das 27 UFs; A8 = 14,9273 milhões; A4 do Brasil (6,36) e das 27 UFs (out/2026); A4 das 6 faixas de renda. **Observação:** 5.905 investidores (0,17%) têm linhas ativas com UF, gênero ou idade diferentes entre arquivos; o ciclo fica com a primeira linha lida (2026, até 2017, 2018…2025). Lendo em outra ordem, 9 valores do perfil de UFs pequenas diferem em 0,0002 (2 décimos de ponto percentual por mil). Com a ordem do ciclo, nenhuma diferença. Os arquivos do Tesouro têm data de 05/12/2026 10:03, antes do ciclo (23:23): a base é a mesma |
| 06/12/2026 | I7, T7.2: revisões independentes de QA e de UX (dois subagentes em contexto próprio, só leitura, com os artefatos originais) e correções | Local (QA: leitura de código, pytest e simulação numa cópia; UX: navegador embutido, desktop e 375 px, painel contra o protótipo v0.9) | **QA: pronto com ressalvas** (2 altos, 6 médios, 7 baixos). **UX: pronto com ressalvas** (2 altos, 8 médios, 4 baixos). **Corrigidos agora:** (QA 1) o ciclo real não sobrescreve mais uma edição de teste que ocupa a mesma pasta (o cron do dia 10 podia apagar a de 2026-12); (QA 2) o ciclo diário não regrava `fatos.json` quando só o horário muda, então a assinatura não é invalidada; (UX 1) a Visão geral lista "Não coletado nesta edição: …"; (UX 2) variação zero aparece como "▬ estável no mês", sem seta, e o rótulo do Investimentos diz "variação só na próxima edição"; (UX 4) a prévia não oferece atalhos para abas de teste; (UX 5) o rodapé de teste some na prévia. Testes novos: 3. **pytest: 326 passaram, 14 pulados**. **Pendentes (viram tarefas, ver DEC-049):** QA 3, 5, 6, 8, 9, 10 e UX 3, 6, 7, 8, 9, 10 |
| 06/12/2026 | I7: edições de teste (2026-12, 2027-01, 2027-02) saem de `edicoes/` (DEC-050) | Local | As três foram para `tests/fixtures/edicoes_teste/` (com uma cópia da 2026-11 para a prévia); os testes que as usavam leem de lá, e o E2E serve o painel numa pasta temporária com esses dados. Teste novo: painel sem nenhuma edição publicada (avisa e deixa a Prévia). `site/dados/edicoes.js` agora só tem a prévia da 2026-11. **pytest: 327 passaram, 14 pulados** |
| 29/12/2026 | I7: 1º dado manual da edição 2026-11 (M2, Serasa, 51,32% dos adultos em out/2026) digitado pelo AF3-DEV a pedido do sócio, na fase de testes | Local (`manual` do CLI, mesmo código do workflow) | Gravado em `manual/2026-11.json` com o apelido `socio1`; fonte original lida. Os testes do ciclo deixam de ler `manual/` do repositório (`tests/conftest.py`). **pytest: 327 passaram, 14 pulados** |
| 29/12/2026 | I7: M1 (81,8%) e M1_ATRASO (29,2%) da PEIC de nov/2026 gravados na edição 2026-11 | Local (CLI `manual`); valores conferidos no PDF original da CNC anexado pelo sócio | Ficha técnica do PDF: coleta mensal em todas as capitais, "aproximadamente 18 mil consumidores", sem datas de campo; gravado amostra 18000 e período "novembro de 2026 (a CNC não informa as datas)". `validar` ok |
