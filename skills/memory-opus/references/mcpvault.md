# MCPVault

Use [MCPVault](https://github.com/bitbonsai/mcpvault) no escopo do usuário, com o nome
`second-brain` e o caminho absoluto do vault. A versão inicial documentada é
`@bitbonsai/mcpvault@0.18.9`, que requer Node.js 22.12 ou superior.

1. Resolva o vault com `python scripts/brain.py where` ou use a pasta escolhida pela pessoa.
2. Confira `claude mcp get second-brain` e `codex mcp get second-brain`. Reutilize a entrada
   equivalente. Se o nome aponta para outro vault, confirme com a pessoa qual usar.
3. Configure apenas o cliente solicitado e confirme que as operações aparecem na sessão seguinte.

## Claude Code e Codex

No shell:

```sh
claude mcp add --scope user second-brain -- npx -y @bitbonsai/mcpvault@0.18.9 "/caminho/do/vault"
codex mcp add second-brain -- npx -y @bitbonsai/mcpvault@0.18.9 "/caminho/do/vault"
```

No PowerShell, passe o separador como `'--'`. Se o cliente não inicia o shim do `npx`, use o
executável `node.exe` seguido pelo caminho verificado de `npx-cli.js` como comando do servidor.
O caminho do vault é um único argumento, inclusive se contiver espaços.

Confirme a conexão com `tools/list` e leia uma nota escolhida, como `HOME.md` num vault recém-criado.
Para consultas comuns, filtre os candidatos antes da leitura. MCPVault atende notas Markdown.
A captura, os vínculos e os checkpoints em SQLite pertencem aos scripts de [conversas](conversas.md).
