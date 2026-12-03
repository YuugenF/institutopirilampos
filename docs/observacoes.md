# Identidade visual, interações e integrações

## Layout e identidade

- O WordPress usa o tema Hello Elementor. O Elementor fornece o cabeçalho, o rodapé e os modelos de páginas. Elementskit, Themesflat, JetEngine, JetBlog e MetForm fornecem widgets específicos.
- O cabeçalho tem uma faixa de contato em cinza-escuro (aproximadamente #303030) com ícones amarelo-alaranjados e uma segunda faixa branca com logotipo, menu azul e chamada de doação. O botão de doação medido a 1440 px usa #4892DA, texto branco em DM Sans a 14 px e raio de 10 px.
- O corpo geral usa DM Sans de 16 px em #6F6F6 sobre branco. A página inicial usa um título de carrossel de até 100 px em desktop. O título interno de Quem Somos mede 50 px e usa Merriweather. As faixas internas usam títulos brancos sobre fundos fotográficos e navegação de retorno. As áreas centrais medidas a 1440 px têm 1140–1170 px.
- A área inicial de história combina fotografia recortada em círculo, botão vermelho com ícone de reprodução, títulos e texto. A página alterna fundos claros, fotografia em largura total, cards de projetos e notícias, contadores com ícones e ondas decorativas. Os cartões, o logotipo e as fotografias de campanha variam conforme a página.
- A grade usa os espaçamentos, bordas, sombras e breakpoints declarados nos CSS por página e por widget. Galerias usam imagens em diferentes tamanhos e os posts combinam a imagem publicada com metadados, título e conteúdo editorial.
- Em 390 px, o topo exibe logotipo e botão do menu recolhido. A faixa de contato do desktop fica oculta. O carrossel mantém as mesmas fotografias em enquadramento mais estreito e a história empilha fotografia e copy. A aparência de tablet e notebook segue os respectivos breakpoints do Elementor e dos widgets.

## Comportamentos observados

| Área | Interação na origem |
| --- | --- |
| Cabeçalho | Submenus por foco, ponteiro e toque. Menu recolhido em telas menores. Lupa ElementsKit abre pesquisa por parâmetro `s`; o resultado tem página WordPress própria. |
| Início | JetEngine/Slick inicializa carrosséis. O primeiro tem cinco itens e troca automática a cada 5 segundos, com pausa no hover. A página inclui vídeo, contadores animados e cards de projetos, eixos e notícias. |
| Institucional | Trilhas de navegação nas páginas internas; links para estatuto, eixos, diretoria, projetos e outros conteúdos. Quem Somos tem vídeo incorporado do YouTube. |
| Galerias | Listagem e páginas individuais, com fotos navegáveis e visualização ampliada onde configurada pelo Elementor. |
| Notícias e editais | Listagens Elementor/JetEngine, arquivos WordPress, categorias, tags, autores e paginação quando publicada. Os detalhes dos editais apontam para documentos e, quando fornecidas, inscrições externas. |
| Doação e contato | Informações bancárias, Pix, pontos de arrecadação e contatos na origem. Há uma divergência de telefone entre o cabeçalho e o rodapé, preservada no conteúdo local. A auditoria não executou transações. |
| Voluntariado | Formulário MetForm na página Seja Voluntário e na sua rota autônoma. Campos de nome, e-mail, telefone, profissão e quatro opções de disponibilidade. Nome obrigatório; e-mail opcional com validação de formato. |
| Rodapé | Atalhos repetidos, redes sociais, contato e botão para retornar ao topo. |

## Dependências e limites

- Foram consultados endereços públicos via GET. O servidor original trata a publicação, a busca, o CMS e o processamento de formulários. Banco de dados, configurações administrativas, entregas de e-mail e credenciais não fazem parte do material público.
- A origem referencia YouTube, rádio, redes sociais, WhatsApp, formulários e destinos de terceiros. A disponibilidade dessas integrações depende dos serviços correspondentes.
- O índice de sitemaps utilizado é `/wp-sitemap.xml`. A consulta a `/sitemap_index.xml` retornou HTTP 404. Feeds, endpoints de administração e endpoints de edição foram excluídos do mapa de páginas humanas.
- Imagens e documentos usam o tamanho fornecido pela origem. Arquivos nem presentes na página, nem referenciados pelos seus estilos, não são inferidos por nome. O inventário lista o HTTP recebido para cada recurso.
- Capturas e arquivos de trabalho dos testes ficam nas pastas locais `audit/` e `.qa/`.

