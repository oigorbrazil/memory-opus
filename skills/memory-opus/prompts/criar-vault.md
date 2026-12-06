# Prompt de criação do vault

Copie o texto abaixo para o agente aberto na pasta onde quer criar o Second Brain.

> Use a Memory Opus para preparar esta pasta como um vault Obsidian local. Confirme o caminho
> absoluto da pasta escolhida, verifique se ela está vazia ou contém apenas a pasta de configuração
> do Obsidian e preserve arquivos já existentes. Se houver conteúdo, mostre o que encontrou e
> proponha reaproveitar a estrutura atual. Em uma pasta nova, pergunte quais são as três áreas
> principais das minhas notas. Se eu preferir os nomes padrão, use Trabalho, Estudos e Projetos.
>
> Crie `00-Inbox`, `10-Trabalho`, `20-Estudos`, `30-Projetos`, `50-Pessoal`, `70-Daily` e
> `99-Templates`. Se eu escolher áreas diferentes, troque os nomes das pastas 10, 20 e 30
> e mantenha os prefixos. Para inicializar, use o script `brain.py install --brain <pasta>
> --initialize-empty` da skill. Passe os três nomes em `--areas <área-10> <área-20> <área-30>`
> quando eu escolher nomes personalizados.
>
> Gere `HOME.md` com links para as pastas, `AGENTS.md` e `CLAUDE.md` com as rotas do vault
> e os modelos `_nota.md`, `_daily.md` e `_decisao.md` em `99-Templates`.
> As notas têm `id`, `title`, `area`, `type`, `tags`, `status`, `created` e `updated`.
> Use uma nota por conceito, nomes em kebab-case, links no formato `[[nome-da-nota]]` e preserve
> o identificador e a data de criação nas edições. Uma nova nota sem destino explícito fica na
> Inbox.
>
> Mostre os arquivos que foram preparados e o caminho do vault. Para conectar o MCPVault,
> mostre a configuração da skill para os clientes que eu escolher. Capture conversas apenas
> quando eu pedir para ativar a função.

Baseado na estrutura do [Obsidian Second Brain](https://github.com/n1systempc/obsidian-second-brain)
adaptada pelo Coding Opus.
