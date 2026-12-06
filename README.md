# Memory Opus

Skill independente para usar um vault Obsidian como Second Brain, registrar checkpoints e
retomar conversas entre agentes. O [MCPVault](https://github.com/bitbonsai/mcpvault) fornece
acesso às notas. O histórico de conversas é armazenado localmente em `<vault>/memory`.

## Primeiros passos

1. Adicione a pasta [skills/memory-opus](skills/memory-opus) à pasta de skills do cliente.
2. Para um vault novo, use o [prompt de criação](skills/memory-opus/prompts/criar-vault.md).
   Se já usa Coding Opus, selecione a mesma pasta Second Brain.
3. Use o [guia do MCPVault](skills/memory-opus/references/mcpvault.md) para conectar o
   servidor. Ative [a memória de chats](skills/memory-opus/references/conversas.md) quando
   quiser capturar conversas.

## Continuar em outra IA

A skill encontra o chat pelo projeto e gera um prompt revisável com o checkpoint e um marcador
de vínculo. Você pode gerar esse texto também com `chat_memory.py continue-in`.

Os scripts Python foram adaptados do Coding Opus e preservam o formato da memória local.
Créditos e avisos MIT estão em [LICENSE](LICENSE) e [licenses/obsidian-LICENSE](licenses/obsidian-LICENSE).
