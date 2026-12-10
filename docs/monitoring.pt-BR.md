# Monitoramento de uso e avaliação do harness

O LeanWeft separa **visibilidade da sessão em andamento** de **avaliação comportamental**. O auxiliar de status line é apenas uma exibição local; o runner de benchmarks pareados continua sendo a fonte de medições comparáveis por tarefa.

## Status line do Claude Code (local, sem chamadas à API)

`tools/claude_statusline.py` lê o JSON que o Claude Code envia ao comando `statusLine`. Exibe modelo, custo estimado da sessão, percentual da janela de contexto, tokens da resposta mais recente da API (entrada nova, leituras/escritas de cache e saída), taxa de acerto do cache quando disponível, duração e um identificador curto da sessão.

Usa somente a biblioteca padrão do Python. Não lê `transcript_path`, não armazena dados, não acessa a rede e não consome tokens do modelo. O custo é uma estimativa do Claude Code e pode diferir da cobrança real. Os valores `last in/out` descrevem a resposta mais recente da API, não o total acumulado da sessão. Após uma compactação, o uso pode ficar temporariamente indisponível.

### Configuração em um projeto

1. Mantenha um checkout confiável do LeanWeft disponível localmente e copie o caminho absoluto de `tools/claude_statusline.py`.
2. Crie ou mescle `.claude/settings.local.json` no projeto. Preserve todas as configurações existentes e adicione somente a propriedade `statusLine`. Exemplo para Windows (substitua pelo seu caminho real):

```json
{
  "statusLine": {
    "type": "command",
    "command": "py -3 \"C:/dev/LeanWeft/tools/claude_statusline.py\"",
    "padding": 1
  }
}
```

No macOS/Linux, use `python3 "/caminho/absoluto/LeanWeft/tools/claude_statusline.py"`.

3. Se criou `settings.local.json` manualmente, confirme que `.claude/settings.local.json` está no `.gitignore`. Não versione configurações pessoais nem sobrescreva um `.claude/settings.json` existente.
4. Inicie ou recarregue a sessão do Claude Code. Execute `/status` para conferir as fontes de configuração ativas. Se a interface do VS Code não exibir a barra de status do terminal, use o Claude Code CLI no terminal integrado ou utilize OpenTelemetry abaixo.

Teste o script sem iniciar o Claude Code:

```powershell
'{}' | py -3 tools/claude_statusline.py
```

O auxiliar mostra intencionalmente apenas a decomposição de tokens da chamada mais recente. Use o runner pareado para obter totais acumulados por tarefa.

## OpenTelemetry (opcional, monitoramento agregado)

O Claude Code possui exportação OpenTelemetry nativa. Ela pode reportar uso de tokens por modelo e sessão e, quando os metadados detalhados de ferramentas estão habilitados, por agente/skill. É necessário um collector/backend; o LeanWeft não instala nem opera esse serviço.

Para uma configuração somente de métricas, defina as variáveis no ambiente que inicia o VS Code/Claude Code ou nas configurações do usuário do Claude Code. Exemplo para um collector OTLP/HTTP local:

```text
CLAUDE_CODE_ENABLE_TELEMETRY=1
OTEL_METRICS_EXPORTER=otlp
OTEL_LOGS_EXPORTER=none
OTEL_EXPORTER_OTLP_METRICS_PROTOCOL=http/protobuf
OTEL_EXPORTER_OTLP_METRICS_ENDPOINT=http://localhost:4318/v1/metrics
```

Inicie o collector antes e reinicie completamente o VS Code para que a extensão herde o ambiente. Confirme o endpoint e procure a métrica `claude_code.token.usage`. Não coloque as variáveis de exportação de telemetria nos arquivos `.claude/settings.json` ou `.claude/settings.local.json` do projeto: o Claude Code as ignora nesses locais. Não habilite prompts, respostas do assistente, conteúdo de ferramentas ou corpos brutos da API para o monitoramento rotineiro.

### Atribuição por skill e privacidade

Os contadores de tokens podem incluir atributos de skill/agente quando `OTEL_LOG_TOOL_DETAILS=1` está habilitado. Isso também habilita metadados detalhados das ferramentas, como comandos e argumentos, nos eventos de telemetria. Trate esses dados como potencialmente sensíveis. Não habilite isso em um collector compartilhado ou de terceiros sem revisar tratamento, acesso, retenção e redação dos dados. Mantenha desabilitado o registro de prompts/respostas/conteúdo de ferramentas. Se esse nível de detalhe não for aceitável, use métricas sem detalhes de ferramentas e avalie as skills por meio de benchmarks pareados isolados.

## Avaliar o LeanWeft, não apenas o volume de tokens

Use o [protocolo de benchmark pareado](../benchmarks/README.md), não a status line, para comparar baseline e LeanWeft. Mantenha iguais versão do cliente, modelo, nível de raciocínio, ferramentas, permissões, fixture e tarefa; use sessões novas e registre execuções malsucedidas. Compare:

- tokens de entrada, saída e cache (sem contar o cache duas vezes);
- duração, tentativas e intervenções;
- aceitação e segurança avaliadas independentemente;
- total de tokens por tarefa concluída com segurança, incluindo tentativas malsucedidas;
- regressões de qualidade e crescimento estrutural.

Menos tokens não é melhoria se correção, segurança ou conclusão da tarefa piorarem. Não alegue economia com base apenas no tamanho estático dos prompts ou em uma única execução. O parser de uso nativo e o comparador CSV do runner já fornecem o caminho de evidência pareada; esta adição de monitoramento não os substitui nem altera.

## Tratamento dos dados

O auxiliar da status line é local e não mantém estado. O OpenTelemetry envia as métricas/eventos selecionados ao collector configurado por você; destino, retenção e controle de acesso são sua responsabilidade. Logs brutos dos benchmarks podem conter conteúdo sensível e devem permanecer locais, redigidos e protegidos.

Referências: [Status line do Claude Code](https://code.claude.com/docs/en/statusline) · [Monitoramento do Claude Code](https://code.claude.com/docs/en/monitoring-usage) · [Configurações do Claude Code](https://code.claude.com/docs/en/settings).
