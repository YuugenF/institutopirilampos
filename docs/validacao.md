# Validação da reconstrução

Verificação executada em 2 de dezembro de 2026 sobre a instância local e a captura pública do Instituto.

## Páginas, texto e links

- As **222 páginas** responderam com HTTP 200. Títulos e texto principal conferem com o HTML de origem após normalizar espaços em branco.
- Os **128 redirecionamentos** apontaram para os destinos canônicos esperados.
- Foram conferidos **1.400 destinos internos**, incluindo **324 destinos citados em links** e **1.101 arquivos publicados**. Os arquivos recuperados do UNICEF também responderam localmente.
- As **845 imagens** locais foram comparadas byte a byte com os arquivos baixados, incluindo as duas fotografias recuperadas no UNICEF.
- A sequência de cliques no navegador complementou a validação por HTTP, inclusive para links de e-mail que são habilitados pelo script do site.

## Comparação visual

As **222 páginas** foram comparadas no Edge em 1280 × 800 px. O teste renderizou o HTML e os recursos arquivados da origem em um contexto isolado e comparou a tela inicial de cada rota com a reconstrução. Quadros externos foram ocultados nas duas versões durante a medição. Os resultados usam diferença de canal RGB superior a 14 em 255.

Na versão final, **221 das 222 páginas** tiveram até **2%** dos pixels acima do limiar, com mediana de **0,02%**. A maior diferença foi de **2,10%** em Projetos Sociais. O teste final inclui o ajuste que tornou clicável a lupa do cabeçalho. A amostra visual diretamente online incluiu página inicial, Quem Somos, notícias, galerias, editais, transparência, imprensa e voluntariado.

## Responsividade e interações

- Foram exercitadas 14 rotas representativas em 1440, 1280, 768 e 390 px, incluindo as listagens, a galeria individual, a rádio, a busca e os dois acessos ao formulário.
- Passaram os testes de submenu desktop, menu móvel, troca de slide, galeria com fechamento por Escape, vídeo incorporado, contadores, seleção de episódio, busca com paginação e abertura pela lupa, links de e-mail e retorno ao topo.
- O voluntariado mantém os quatro horários, valida nome e e-mail e exibe a resposta explícita de indisponibilidade após um preenchimento válido. O teste de interação terminou sem erro de JavaScript. O código HTTP 503 confirma a indisponibilidade planejada da solicitação.
- Foram aplicados ajustes locais na área clicável da lupa, na largura de um botão da página inicial no tablet e na rolagem horizontal da busca e do formulário autônomo no celular. O deslocamento automático do MetForm foi desabilitado pela configuração do próprio widget para evitar uma exceção de JavaScript durante a correção de campos. A versão autônoma mantém um excedente interno de 11 px no cálculo de largura a 390 px, contido pelo CSS sem rolagem horizontal.

## Limitações

- O voluntariado usa a validação original dos campos. O servidor local responde com indisponibilidade de envio e descarta o corpo da solicitação. O recebimento de candidaturas depende de um backend autorizado.
- A busca usa os textos locais, os resumos públicos do WordPress e uma ordenação local por relevância e data. Consultas específicas podem ter uma ordem diferente da busca em produção.
- Bancos de dados, edição do WordPress, e-mails automáticos e processamento de dados permanecem dependentes da infraestrutura do Instituto. Redes sociais, inscrições externas e reprodução de vídeo dependem de disponibilidade no serviço de destino.
- A origem usa telefones diferentes no cabeçalho e no rodapé. Os contatos foram preservados como publicados. Os dados de doação são os da página na data da captura.

## Recursos que retornaram 404 na origem

Os caminhos abaixo vieram das páginas ou dos estilos originais. A tentativa de recuperar os arquivos em outros tamanhos do mesmo material está registrada no [inventário de recursos](assets-inventory.md). O PDF de voluntariado de 2023 é o único destino clicável indisponível encontrado nessa verificação.

- [owl.video.play.png](https://institutopirilampos.org.br/wp-content/plugins/themesflat-addons-for-elementor/assets/css/owl.video.play.png)
- [WhatsApp-Image-2021-08-19-at-10.51.26-1-1024x1024.jpeg](https://institutopirilampos.org.br/wp-content/uploads/2021/08/WhatsApp-Image-2021-08-19-at-10.51.26-1-1024x1024.jpeg)
- [foto-1-1024x576.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/01/foto-1-1024x576.jpg)
- [foto-2-3-1024x703.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/01/foto-2-3-1024x703.jpg)
- [foto-3-1024x683.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/01/foto-3-1024x683.jpg)
- [foto-4-1024x683.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/01/foto-4-1024x683.jpg)
- [foto-5-1024x683.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/01/foto-5-1024x683.jpg)
- [foto-6.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/01/foto-6.jpg)
- [IMG_1594-1024x683.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/09/IMG_1594-1024x683.jpg)
- [IMG_1618-1024x1024.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/09/IMG_1618-1024x1024.jpg)
- [WhatsApp-Image-2022-09-26-at-13.28.51-2-1024x1024.jpeg](https://institutopirilampos.org.br/wp-content/uploads/2022/09/WhatsApp-Image-2022-09-26-at-13.28.51-2-1024x1024.jpeg)
- [IMG_3836-1024x683.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/12/IMG_3836-1024x683.jpg)
- [IMG_3985-1-1024x683.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/12/IMG_3985-1-1024x683.jpg)
- [IMG_6922-1-edited-scaled.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/12/IMG_6922-1-edited-scaled.jpg)
- [IMG_9310-edited-scaled.jpg](https://institutopirilampos.org.br/wp-content/uploads/2022/12/IMG_9310-edited-scaled.jpg)
- [EDITAL-DE-INSCRICAO-DE-VOLUNTARIOS-2023.pdf](https://institutopirilampos.org.br/wp-content/uploads/2023/03/EDITAL-DE-INSCRICAO-DE-VOLUNTARIOS-2023.pdf)
- [IMG_9277-300x200.jpg](https://institutopirilampos.org.br/wp-content/uploads/2023/03/IMG_9277-300x200.jpg)
- [bg-2-qqm9cwtuezokfw4sz6aqadlnqwxwzyfoyqnrutuj3g.png](https://institutopirilampos.org.br/wp-content/uploads/2024/07/elementor/thumbs/bg-2-qqm9cwtuezokfw4sz6aqadlnqwxwzyfoyqnrutuj3g.png)

## Execução dos testes

As capturas e os relatórios estão em `.qa/reference/` e `.qa/local/` nesta máquina. A análise HTTP requer as dependências de auditoria em `.audit-deps/`. Os testes de navegador usam Playwright Core com Edge. Defina `PIRILAMPOS_PLAYWRIGHT` com o caminho da instalação do pacote quando necessário.

```powershell
python tools/verify-http.py http://127.0.0.1:8765
node tools/verify-browser.mjs http://127.0.0.1:8765
node tools/verify-visual.mjs http://127.0.0.1:8765
```
