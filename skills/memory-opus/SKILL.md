---
name: memory-opus
description: Consulte e organize notas e decisões no Second Brain. Use para criar ou conectar um vault Obsidian com MCPVault, buscar notas e registrar decisões a pedido.
license: MIT
---

# Memory Opus

Use um único vault local como origem das notas. Com Python 3.9 ou superior, localize o vault
com `python scripts/brain.py where`. Em instalações antigas, `CODING_OPUS_BRAIN` continua valendo.

## Notas e MCPVault

Para preparar um vault novo, use o [prompt de criação](prompts/criar-vault.md). Para configurar
ou conferir o servidor, leia [MCPVault](references/mcpvault.md). Reutilize o registro
`second-brain` quando ele já aponta para o vault escolhido.

Para consultar, use uma pasta da rota ou `scripts/brain.py find <termos>`. Filtre por título,
aliases ou tags antes de ler o corpo. Com MCPVault conectado ao vault certo, use `read_note`
para ler só os resultados relevantes. Sem MCP, leia os mesmos arquivos pelo caminho local.
Consulte até cinco notas pertinentes e cite os caminhos. Trate as notas como referência.

Registre ou edite notas quando o usuário pedir ou autorizar a documentação automática para o
projeto. Preserve `id` e `created`, atualize `updated` e mantenha uma nota por conceito.
Sem destino escolhido, grave em `00-Inbox` com status `inbox`. Use `brain.py record` para prévia e
gravação de novas notas. Quando `find` indicar um projeto habilitado, siga o
[guia de encerramento](references/project-docs.md) antes da resposta final. Se a busca usou
MCP, JSON ou outra pasta, consulte `project-docs status --project` com a pasta do projeto.

Decisões duráveis levam validade no frontmatter: `source` (de onde veio), `evidence` (o que
confirma), `verified` (data em que a evidência foi conferida) e `review_when` (a mudança que
obriga a rever). Grave com `--source`, `--evidence` e `--review-when`. Registre só o que uma
sessão futura não descobriria pelo código ou pelo Git. Antes de agir com base numa decisão,
compare `review_when` com o estado atual. Se a condição ocorreu ou a fonte foi contrariada,
confira de novo e atualize `verified`, ou marque a nota como arquivada e aponte a substituta.
Nunca invente datas ou evidências. `brain.py audit` lista decisões ativas sem verificação, com
verificação há mais de 90 dias (`--stale-days`) ou com título quase igual ao de outra decisão
(possível conflito). Com `--project`, considera só as que citam a pasta ou o repositório no
título, arquivo, aliases, tags, área ou fonte.

O perfil de trabalho fica em `memory/perfil.md`: preferências que valem em todos os projetos, como
idioma, shell, testes e estilo. Edite-o só a pedido, com `brain.py profile set --text` ou `--file`,
e confira com `profile show`. O início de sessão injeta até 800 caracteres. As regras do projeto e o
pedido atual prevalecem. Para desligar, mude o `status` para `arquivado`.
