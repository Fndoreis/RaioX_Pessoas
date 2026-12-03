# UX_PARECER — Protótipo Raio-X PF (Etapa 5)

| Campo | Valor |
|---|---|
| Especialista | UX, convocado pelo AF3-Planejador em contexto separado (subagente com contexto próprio) |
| Artefatos entregues | SPEC.md v0.1, DECISOES.md, BENCHMARK.md e `prototipo/index.html` v0.1 (originais, não resumos) |
| Data | 29/11/2026 |
| Parecer sobre a v0.1 | **Aprovável com ajustes**: 4 achados altos, 13 médios, 5 baixos e 4 excessos |
| O que o especialista não pôde verificar | Leitor de tela real; contraste medido por ferramenta (calculou pelos valores hex); fidelidade ao RaioX_PF além da paleta; download do CSV; iOS e Android reais |

## Tratamento dos achados no protótipo v0.2

| # | Gravidade | Achado (resumo) | Tratamento na v0.2 |
|---|---|---|---|
| 1 | Alta | Eixo e tabela dos gráficos com meses genéricos, contradizendo a referência | Corrigido: o eixo e a tabela terminam no mês de referência de cada indicador |
| 2 | Alta | "Veredito de fevereiro" sugeria dados de fevereiro | Corrigido: passou a "Edição de fevereiro de 2027", com a linha "Dados de nov/2026 a jan/2027", e cada número-símbolo mostra a referência. A validação do rascunho confere também os meses citados |
| 3 | Alta | Cores de "bom" e "ruim" editoriais e só por cor; barras por UF em vermelho | Corrigido: variação em cor neutra, com seta e texto; barras por UF numa cor só. Virou a RN17 no SPEC |
| 4 | Alta | Número sem correspondência tratado ora como alerta, ora como bloqueio | Corrigido: passou a **bloqueio** da assinatura e da publicação (RN08 atualizada) |
| 5 | Média | A prévia não mostrava a edição nova | Corrigido: a prévia mostra a edição de março, com a faixa "PRÉVIA" |
| 6 | Média | O bloqueio não podia ser resolvido na tela; faltava o estado "indisponível" | Corrigido: botões "Rodar a coleta de novo" e "Registrar justificativa"; o cartão "Indisponível nesta edição" foi desenhado |
| 7 | Média | Assinatura sem autor; texto editável depois de assinado | Corrigido: "Assinar como" mostra o autor e a data; se o texto mudar, a assinatura cai; a validação acompanha a edição |
| 8 | Média | Dado antigo sem destaque | Corrigido: selo "DADO DE X MESES ATRÁS" com limite por frequência (RN18) |
| 9 | Média | Gráficos sem escala | Corrigido: mínimo e máximo no eixo Y, último valor rotulado e zero marcado nas barras |
| 10 | Média | Formulário manual incompleto e erro pouco acessível | Corrigido: seletor de indicador, nome da fonte, campos de pesquisa que aparecem conforme a natureza, `aria-invalid`, foco no erro, `inputmode` decimal |
| 11 | Média | Fluxo da conferência ambíguo | Corrigido: "Conferir", depois "Salvar", "Corrigir" ou "Salvar e pedir checagem" (com registro); o pedido aparece como alerta na prévia; dados de exemplo acertados |
| 12 | Média | CSV sem unidade nem link; valor em texto | Corrigido: valor numérico, unidade, link, datas e licença em colunas |
| 13 | Média | Faltava o Tesouro Direto por idade e gênero, o "< 20" e o A4 por renda | Corrigido: tabela por idade e gênero com seletor de UF (RR mostra "< 20") e gráfico por faixa de renda |
| 14 | Média | Sem desenho de errata nem do estado 3 de 3; registro de erro sem confirmação | Corrigido: faixa de errata na edição de dez/2026, estado "critério atingido", campos de data e descrição, e confirmação antes de registrar |
| 15 | Média | Abas cortadas no celular; veredito ocupando a primeira tela; listas de UF longas | Corrigido: as abas quebram linha; o contador saiu da edição; as UFs mostram as 10 maiores, com opção "ver as 27" |
| 16 | Média | 48 alvos de toque abaixo de 44 px | Corrigido: medido em 375 px depois do ajuste, nenhum alvo visível ficou abaixo de 44 px |
| 17 | Média | Fonte só no rodapé; motivo do número marcado apenas no `title` | **Parcial**: motivo agora em texto visível; cartões por UF com bloco de fonte completo. "Tocar no número abre a fonte" ficou como critério de aceitação do H13 para a implementação |
| 18 | Baixa | Contador, `aria-describedby`, `aria-live`, contraste do botão desativado | Corrigido |
| 19 | Baixa | Campo e amostra escondidos | Corrigido: aparecem ao lado do selo; M1 mostra endividadas e em atraso |
| 20 | Baixa | Jargão ("mi", "tri", "p.p.") | Corrigido: por extenso |
| 21 | Baixa | Faltava o estado "teto de IA atingido" | Corrigido: demonstração com o botão desativado e o motivo |
| 22 | Baixa | Dados fictícios incoerentes | Corrigido |
| Excessos | — | Contador na edição, botão "Simular", itens "ok" de rotina, navegação grande | Removidos ou recolhidos |

## Verificação feita pelo Planejador (não independente)

Testes no navegador do app em 29/11/2026, com a v0.2:
- **Console:** nenhum erro.
- **Leitura com número e mês inválidos:** bloqueia a assinatura e a publicação.
- **Corrigido o texto, assinado e coletado o A5:** a publicação fica liberada.
- **Texto editado depois de assinar:** a assinatura cai e a publicação volta a ficar bloqueada.
- **Seletor RR:** mostra "< 20".
- **Largura de 375 px:** sem rolagem horizontal nas 4 abas.

Não houve nova revisão independente de UX sobre a v0.2.

---

## 2. Segunda rodada: protótipo v0.3 (redesenho interativo)

| Campo | Valor |
|---|---|
| Especialista | UX, convocado de novo em contexto separado (subagente com contexto próprio) |
| Artefatos entregues | `prototipo/index.html` v0.3, `prototipo/mapa_br.js`, SPEC.md v0.2, DECISOES.md, UX_PARECER.md 1.0, BENCHMARK.md (originais) |
| Data | 29/11/2026 |
| Parecer sobre a v0.3 | **Aprovável com ajustes**: 3 altos, 9 médios, 4 baixos e 3 excessos. Atende ao pedido do sócio (mapa, infográfico, vídeo) e mantém RN17–RN20, mas teve regressões e problemas de toque no mapa |
| O que o especialista não pôde verificar | Leitor de tela real; contraste por ferramenta; toque em iOS/Android reais; vídeo tocando; download do CSV; fidelidade ao Raio-X Fundos PF; fidelidade da malha do IBGE |

### Tratamento dos achados no protótipo v0.4

| # | Gravidade | Achado (resumo) | Tratamento na v0.4 |
|---|---|---|---|
| 1 | Alta | Estados pequenos inalcançáveis pelo toque (DF 8×5 px) | Lista "Escolha seu estado" acima do mapa; no celular, botões de 44 px para DF, SE, AL, RN, PB, PE, ES e RJ; siglas nos estados grandes; RN22 |
| 2 | Alta | Sumiram o A4 por renda e a tabela idade × gênero com "< 20" | A4 por faixa de renda voltou como bloco próprio; tabela idade × gênero com números absolutos e "< 20" no perfil do estado |
| 3 | Alta | Um ⓘ só para BCB, Tesouro e Serasa; número sem abrir a fonte | Um ⓘ por indicador no painel do estado; Serasa como "registro privado, digitado à mão"; o número-símbolo virou botão que abre a fonte |
| 4 | Média | CSV com valor em texto, sem unidade e sem UF | Valor numérico e unidade em todas as linhas; coluna "recorte"; linhas por UF e por faixa de renda |
| 5 | Média | Escolher um estado mudava a ordem de Tab | O estado não se move mais (contorno sobreposto); mapa com uma parada de Tab e setas entre estados; botão "pular o mapa" |
| 6 | Média | Leitor de tela relia o painel inteiro | Região viva curta: só estado, valor e posição |
| 7 | Média | Opacidade nos outros estados distorcia os quintis | Opacidade removida; realce só pelo contorno escuro |
| 8 | Média | Tons claros sumiam no branco | Contorno cinza-médio entre estados e na legenda |
| 9 | Média | Legenda ambígua | Intervalos por cor, contagem de estados e "quintis: cada cor reúne 5 ou 6 estados" |
| 10 | Média | Mapa a ~1.750 px de rolagem no celular | Atalho "Ver meu estado ↓" no topo; números-símbolo mais compactos no celular (mapa a ~1.470 px); texto "toque ou passe o mouse" |
| 11 | Média | Gráficos só com mouse | Toque (pointer) e setas do teclado com foco no gráfico; tabela equivalente mantida |
| 12 | Média | Vídeo e mapa fora do SPEC; vídeo sem conferência | DEC-024/025; H14 revista; H18; RN21 (vídeo não listado, confirmação dos números na prévia, bloqueio sem ela) e RN22; a prévia mostra o vídeo |
| 13 | Baixa | Edições antigas com datas incoerentes; idades sem bater com o total | Séries e datas deslocadas por edição (dez/2026 mostra A2 = 27,5%, igual à errata); faixas somam o total |
| 14 | Baixa | Vídeo tocava sozinho; título genérico | Sem autoplay; título com a edição; legendas pelo CC |
| 15 | Baixa | Dupla negativa no A6 | "R$ 6,2 bi saíram da poupança" |
| 16 | Baixa | Rótulos pequenos e emojis | Legenda em 12 px; emojis retirados dos selos do topo |
| Excessos | — | Campo de teste do vídeo; animações repetidas; KPIs grandes | Campo de teste recolhido em "só no protótipo; sai na implementação"; animação só na primeira carga; KPIs menores no celular |

### Verificação feita pelo Planejador (não independente)

Testes no navegador do app em 29/11/2026, com a v0.4 servida em localhost:
- **Console:** nenhum erro.
- **Mapa:** clique, lista, setas + Enter e botões de estados pequenos escolhem o estado; a ordem dos estados não muda; a região viva anuncia uma frase curta.
- **Edição de dez/2026:** A2 = 27,5% e janela "set/2026 a nov/2026", coerentes com a errata.
- **Prévia:** com vídeo salvo, a publicação fica bloqueada até a confirmação dos números; confirmada, libera.
- **Vídeo real:** um link público do YouTube carregou e tocou no embed (teste da v0.3).
- **375 px:** sem rolagem horizontal nas 5 abas; nenhum alvo visível abaixo de 44 px.

Não houve terceira revisão independente de UX sobre a v0.4.

## 3. Ajuste pedido pelo sócio sobre a v0.4 (protótipo v0.5)

Pedido: painel longo demais; separar em visão geral e abas por bloco; seletor de ano e mês como o do Raio-X Fundos PF (DEC-027). Mudança de estrutura, sem nova revisão independente de UX. Verificação do Planejador em 29/11/2026:
- **Altura de cada aba no computador:** de ~1.000 a ~1.500 px (antes, um painel único bem mais longo). No celular, de ~2.000 a ~2.400 px nas abas de leitura.
- **Seletor ‹ ano mês ›:** setas desativadas nas pontas; meses sem edição desativados; troca de ano vai para a última edição daquele ano; a edição de dez/2026 mostra a errata e A2 = 27,5% em todas as abas.
- **Mini mapa da visão geral:** clicar num estado abre a aba Por estado já com ele escolhido.
- **375 px:** sem rolagem horizontal da página (a barra de abas rola sozinha); nenhum alvo abaixo de 44 px; console sem erros.

## 4. Comparação de até 3 UFs (protótipo v0.6, 30/11/2026)

Pedido do sócio (DEC-028), sem nova revisão independente de UX. Verificação do Planejador:
- SP → "Comparar SP com outros" leva o estado para a comparação; RJ e MG entram; um 4º estado (BA) é recusado com aviso anunciado; a lista "Adicionar estado" fica desativada no limite.
- Tirando RJ, a BA entra na vaga 2 e MG continua com a cor 3 (a cor segue o estado).
- Tabela "tudo em tabela" com valores, posição e Brasil; voltar ao modo "Um estado" mostra o primeiro da comparação.
- 375 px: sem rolagem horizontal, nenhum alvo abaixo de 44 px; console sem erros.
- Verde-água: contraste baixo como cor de texto (aviso já registrado do validador); por isso todo valor tem rótulo em texto escuro e o número 3 no mapa tem texto escuro.

## 5. Investindo com dados da ANBIMA (protótipo v0.7, 30/11/2026)

Pedido do sócio (DEC-029), sem nova revisão independente de UX. Verificação do Planejador:
- Três cartões antes do Tesouro Direto: "Onde está o dinheiro" (total, botões de segmento, barras por produto, tabela por segmento), "Quem tem o dinheiro" (barra empilhada e cartões com contas e média por conta) e "Onde moram os investimentos" (produto à escolha, barras por região).
- Números conferidos com as planilhas: total R$ 9,47 tri; fundos R$ 2,03 tri; private R$ 2,90 tri; poupança em SP R$ 285 bi (30%).
- Texto diz "contas", nunca pessoas; nota explica por que a ANBIMA não entra no mapa por UF.
- Segmentos usam as cores categóricas na ordem fixa; a barra empilhada tem rótulo acessível com as fatias e os cartões repetem os valores em texto.
- 375 px: sem rolagem horizontal, nenhum alvo abaixo de 44 px, nenhuma linha de produto transbordando; console sem erros.
