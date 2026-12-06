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
python scripts/chat_memory.py find --project "/caminho/do/projeto" --limit 5
python scripts/chat_memory.py read --id ID --limit 8
python scripts/chat_memory.py continue-in --id ID --to "Codex"
```

Leia o checkpoint antes de abrir mais mensagens. Preserve a primeira linha do prompt ao colar
no chat de destino. Com captura ativa e dentro do mesmo projeto, o marcador vincula o novo
chat ao anterior. Quando o destino estiver sem hooks, a passagem pode ser usada como texto.
Confira o código, os testes e o estado do projeto antes de retomar.

Antes de encerrar uma tarefa que precisa ser retomada, use `checkpoint --id ID` com
`--text` ou `--file` e, quando pertinente, `--objective`, `--checks` e `--next`.
Se o hook devolver o ID do pedido, use esse ID. Sem hook, use
`request --agent codex --session ID-NATIVO --project "/caminho/do/projeto" --file pedido.txt`
quando a captura manual estiver autorizada.

Use `import` para um arquivo exportado em formato `claude`, `chatgpt` ou `generic`.
