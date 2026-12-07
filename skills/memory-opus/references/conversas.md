# Memória de chats e Continuar em

A Memory Opus usa o formato de dados do Coding Opus e a mesma pasta `memory` dentro do vault.
Use sempre a mesma pasta para encontrar os históricos e checkpoints já salvos. Os exemplos
abaixo são executados a partir da pasta da skill.

## Ativação

```sh
python scripts/chat_memory.py status
python scripts/chat_memory.py enable --install-hooks --install-rules
```

Habilite a captura quando a pessoa pedir. O instalador reaproveita hooks compatíveis que já
apontam para o mesmo vault. No Codex, revise e confie nos hooks pelo fluxo `/hooks` e abra uma
nova sessão para confirmar o carregamento. `disable` pausa a captura e preserva os registros.

## Busca e retomada

```sh
python scripts/chat_memory.py find "termos da busca" --project "/caminho/do/projeto" --limit 5
python scripts/chat_memory.py timeline --id ID
python scripts/chat_memory.py read --id ID --limit 8
python scripts/chat_memory.py continue-in --id ID --to "Codex"
```

A busca tem três camadas. `find` devolve um índice curto: ID, título, estado, resumo e próximo
passo cortados, e o trecho que casou com a busca. Todas as palavras precisam aparecer, como
prefixo e sem diferenciar acentos, ordenadas por relevância (SQLite FTS5; sem FTS5, busca por
substring). Use `--full` para resumos longos. `timeline` mostra os checkpoints de uma conversa
em ordem. `read` traz as mensagens. Abra a camada seguinte só para os IDs relevantes.

Com o hook `SessionStart` ativo, cada sessão nova recebe, nesta ordem e só quando houver: o
perfil de trabalho, as decisões do projeto que precisam de revisão (`brain.py audit --project`) e
um índice das conversas recentes do mesmo projeto (mesma pasta ou mesmo repositório Git). Use esse
índice para escolher o que abrir.

Leia o checkpoint antes de abrir mais mensagens. Preserve a primeira linha do prompt ao colar
no chat de destino. Com captura ativa e dentro do mesmo projeto, o marcador vincula o novo
chat ao anterior. Quando o destino estiver sem hooks, a passagem pode ser usada como texto.
Confira o código, os testes e o estado do projeto antes de retomar.

Antes de encerrar uma tarefa que precisa ser retomada, use `checkpoint --id ID` com
`--text` ou `--file` e, quando pertinente, `--objective`, `--checks` e `--next`.
Se o hook devolver o ID do pedido, use esse ID. Sem hook, use
`request --agent codex --session ID-NATIVO --project "/caminho/do/projeto" --file pedido.txt`
quando a captura manual estiver autorizada.

## Privacidade

Trechos entre `<private>` e `</private>` viram `[privado]`; uma tag sem fechamento oculta o
resto do texto. Chaves e tokens reconhecidos (`sk-…`, `ghp_…`, `github_pat_…`, `AKIA…`, `xox…`,
`AIza…`, JWT, `Bearer …`, chaves privadas PEM e atribuições como `senha=` ou `api_key:`) viram
`[segredo removido]` em pedidos, respostas, títulos e checkpoints antes da gravação. Registros
antigos não são reescritos. Um pedido como "não registre" continua sem gravar nada do turno.

Use `import` para um arquivo exportado em formato `claude`, `chatgpt` ou `generic`.
