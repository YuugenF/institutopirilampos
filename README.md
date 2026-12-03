# Instituto Pirilampos

Reconstrução local do site institucional publicado em `institutopirilampos.org.br`, a partir da captura pública de 2 de dezembro de 2026.

## Executar

Requer Python 3.10 ou mais recente. Na pasta deste projeto, execute o comando abaixo.

```powershell
python serve.py
```

Abra [http://127.0.0.1:8765/](http://127.0.0.1:8765/). Para escolher outra porta, use `python serve.py --port 8080`. O servidor usa apenas a interface local.

A navegação mantém os caminhos originais. A busca é executada sobre o conteúdo local e oferece paginação. O voluntariado valida os campos na página e informa a indisponibilidade do envio local. Redes sociais, WhatsApp, inscrições e mídias hospedadas por terceiros seguem os destinos publicados. Os dados de doação são os que constavam na página capturada.

## Estrutura

| Local | Responsabilidade |
| --- | --- |
| `serve.py` | Servidor HTTP local, rotas, arquivos estáticos e aliases. |
| `src/layout.html` e `src/render.py` | Composição de cabeçalho, corpo e rodapé, e resultados de busca. |
| `src/content/routes.json` | Rotas, títulos e os fragmentos correspondentes. |
| `src/content/pages/` | Corpo das páginas e modelos de busca e erro. |
| `src/content/components/` | Fragmentos reutilizados, incluindo cabeçalho, rodapé, estilos em linha e inicialização de widgets. |
| `src/content/assets.json` e `src/content/search.json` | Índices de recursos e pesquisa. |
| `public/` | Imagens, PDFs, fontes e recursos de frontend organizados pelos caminhos originais. `public/local/` contém ajustes responsivos pontuais. |
| `tools/` | Captura, documentação, importação e validação. |

Para editar uma página, localize sua entrada em `routes.json` e abra o fragmento indicado por `main`. Alterações de copy usadas pela busca também devem ser refletidas em `search.json`. Reinicie o servidor após editar os arquivos de conteúdo. A captura e a importação em `tools/` servem para regenerar os arquivos a partir dos dados públicos da origem. Execute-as somente quando quiser atualizar a base importada.

## Auditoria

- [Inventário de páginas, conteúdos e navegação](docs/site-audit.md)
- [Inventário de imagens, fontes, documentos e arquivos de frontend](docs/assets-inventory.md)
- [Identidade visual, comportamentos e dependências externas](docs/observacoes.md)
- [Validação e limitações](docs/validacao.md)

