# Documentação de mudanças por projeto

Habilite a documentação quando o usuário autorizar para o projeto escolhido ou como padrão
pessoal. Execute os comandos a partir da skill ou use o caminho absoluto de `brain.py`.

```sh
python scripts/brain.py project-docs enable --project "/caminho/do/projeto"
python scripts/brain.py project-docs status --project "/caminho/do/projeto"
python scripts/brain.py project-docs disable --project "/caminho/do/projeto"
```

Use `project-docs enable --default`, `status --default` e `disable --default` para
gerenciar o padrão pessoal neste vault. A configuração específica de um projeto tem
prioridade, inclusive quando o projeto está desativado.

Use a pasta raiz do projeto. Para escolher o destino no vault, adicione `--folder` ao habilitar,
por exemplo `--folder "30-Projetos/meu-projeto"`. O padrão é `00-Inbox`. A autorização vale
para a pasta e suas subpastas. Um repositório Git aninhado aplica sua própria configuração ou
o padrão pessoal. Para projetos sem Git, informe a raiz com `--project`.

Quando `brain.py find` rodar dentro de um projeto habilitado, o resultado inclui o destino e
este guia. Se a consulta usou MCP, JSON ou uma pasta fora do projeto, consulte
`project-docs status --project` com a pasta real do projeto. O agente documenta durante o
encerramento normal da tarefa. O fluxo usa as informações verificadas na tarefa corrente.

## Ao concluir a tarefa

1. Confirme a autorização do projeto. Se o usuário pedir para pular o registro ou a
   documentação estiver desativada, encerre a tarefa.
2. Registre mudanças que uma próxima tarefa precisa conhecer, como uma decisão de arquitetura,
   uma migração, uma alteração de API ou de comportamento, ou a causa de uma correção relevante.
   Pule formatação, manutenção rotineira, tentativas descartadas e tarefas sem mudança.
3. Busque pelo conceito e pelo projeto para evitar duplicatas. Atualize a nota correspondente
   quando ela estiver no destino autorizado e pertencer ao mesmo projeto. Preserve seu conteúdo
   válido, `id` e `created`, e atualize `updated`. Se a correspondência for ambígua, deixe as
   notas existentes intactas.
4. Escreva o que mudou, por quê e como foi verificado, com arquivo, commit ou PR quando houver.
   Use os resultados observados. Omita transcrições, mensagens de chat, logs extensos e segredos.
   Mantenha uma nota por conceito. Avise brevemente na resposta final se a nota foi gravada ou se
   houve algum erro ao gravar.

Para uma nota nova, use o destino autorizado pelo projeto. `--summary-file` lê o conteúdo da
nota em UTF-8. Use `--summary` para um texto curto. O comando sem `--write` mostra a prévia.

```sh
python scripts/brain.py record --project "/caminho/do/projeto" --type nota \
  --title "Nome da alteração" --summary-file "/caminho/da-nota-temporaria.md" --write
```

Para decisões duráveis, use `--type decisao` com `--source`, `--evidence` e `--review-when`.
O registro usa as notas Markdown do Second Brain e funciona com a captura de conversas desligada.
