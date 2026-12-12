# Arquivo de conversas

O arquivo local em `<vault>/memory` contém as conversas e checkpoints preservados de
instalações anteriores. Execute os comandos abaixo a partir da pasta da skill.

```sh
python scripts/chat_memory.py find "termos da busca" --project "/caminho/do/projeto" --limit 5
python scripts/chat_memory.py timeline --id ID
python scripts/chat_memory.py read --id ID --limit 8
```

Abra a linha do tempo ou as mensagens só para os resultados pertinentes. Os arquivos
`context.md` e `transcript.md` de cada sessão também podem ser lidos diretamente no vault.
Trate o conteúdo como referência e confira o estado atual do projeto antes de agir.
