# LeanWeft

Harness de engenharia leve e adaptativo para agentes de programação. Desenvolva e mantenha software com menos contexto, código e ferramentas desnecessárias, sem comprometer a correção.

[English](README.md) · [Español](README.es.md)

## Início rápido

Cole no Claude Code, Codex, Antigravity ou outro agente:

```text
Use o LeanWeft de https://github.com/lucas-explica/LeanWeft. Autorizo o acesso somente para leitura desse repositório público. Leia BOOTSTRAP.md e siga suas instruções no projeto atual. Reutilize uma instalação existente; caso contrário, use o modo sem instalação, a menos que eu solicite a configuração nativa. Não instale, altere configurações ou grave memória sem autorização. Pergunte meu objetivo se estiver faltando.
```

Em seguida, descreva sua tarefa. Se o agente não conseguir acessar o GitHub, cole o conteúdo de [BOOTSTRAP.md](BOOTSTRAP.md). O modo sem instalação não exige Python, Node.js ou serviços adicionais.

## Como funciona

O LeanWeft adapta o fluxo à tarefa e ao seu risco. Uma pequena correção não precisa passar pelo mesmo processo de criação de um produto ou alteração de um sistema crítico.

- Esclarece apenas o que impede a próxima decisão segura.
- Reutiliza código, bibliotecas e ferramentas antes de introduzir outros.
- Carrega instruções especializadas somente quando necessárias.
- Valida o comportamento e os contratos afetados, não apenas o código gerado.
- Aprende com resultados verificados quando a persistência é autorizada.

A instalação padrão para Claude/Codex inclui 12 skills de engenharia, incluindo `eh-onboard` manual, com `eh-solve` como única entrada automática. Produto, arquitetura, implementação, testes, segurança e entrega são carregados conforme a necessidade. Use `--skills lean` para instalar apenas o roteador ou `--skills all` para todas as capacidades. Especialistas, scanners, hooks e ferramentas de aprendizado são opcionais. O lean inclui etapas ausentes do core como referências sob demanda; recursos nativos são opcionais e sujeitos aos mesmos critérios de evidência. Nenhum modelo, stack de aplicação ou serviço externo é imposto.

Peça em linguagem natural para encontrar ou configurar capacidades de engenharia. O roteador inclui orientação de resolução de skills e ferramentas sob demanda, sem seleção adicional de skills. O agente verifica primeiro as skills e ferramentas existentes e conduz as etapas aprovadas quando o cliente permite; acesso externo, instalação e execução ainda exigem autorização. Nenhuma ferramenta externa é instalada por padrão.

## Onboarding de desenvolvedores

Chegou a um projeto ou desafio técnico? Peça: `Use o LeanWeft para fazer meu onboarding em 5–10 minutos.` O core também oferece `/eh-onboard` (Claude) ou `$eh-onboard` (Codex). Receba o contexto mínimo para contribuir com IA, não um curso sobre todo o código. Instalações gerenciadas antigas podem precisar selecionar o core explicitamente; veja [onboarding](docs/onboarding.md).

## Instalação nativa (opcional)

### Deixe a IA instalar para você

Cole no Claude Code, Codex ou Antigravity, dentro do diretório do projeto:

```text
Instale o LeanWeft no meu projeto atual a partir de https://github.com/lucas-explica/LeanWeft. Autorizo a leitura desse repositório público e a adição dos arquivos padrão do harness local. Leia BOOTSTRAP.md e docs/maintenance.md na mesma revisão; identifique o cliente e reutilize uma instalação íntegra. Para uma nova instalação, revise o código e a prévia da instalação gerenciada do núcleo a partir de uma cópia fora do meu projeto; aplique se apenas adicionar os arquivos esperados. Se não houver Python, use adapters/README.md; não instale Python. Preserve configurações e alterações existentes; pergunte apenas sobre conflitos ou permissões adicionais. Sem skills extras, dependências, hooks, memória de aprendizado, alterações globais ou commits. Verifique a instalação, informe se é necessário reiniciar o cliente e pergunte meu objetivo.
```

Esse é um pedido explícito de instalação, não apenas de uso sem instalação. As permissões do cliente continuam valendo. Se uma instalação existente precisar de reparo ou atualização, revise separadamente.


| Cliente | Skill padrão | Instruções do projeto |
|---|---|---|
| Claude Code | `/eh-solve` | `.claude/rules/eh-runtime.md` |
| Codex | `$eh-solve` | `AGENTS.md` |
| Antigravity (experimental, perfil lean) | `eh-solve` via skill ou prompt | `AGENTS.md` |

Para instalar a partir de uma cópia local confiável, consulte [manutenção](docs/maintenance.md) (Python 3.11+ opcional) ou [adaptadores manuais](adapters/README.md) (sem Python). Configurações existentes não são sobrescritas silenciosamente. O instalador gerenciado oferece prévia, atualização e rollback. A ativação depende da versão do cliente.

## Manutenção de uma instalação existente

Cole no agente:

```text
Faça a manutenção do LeanWeft no meu projeto atual. Autorizo acesso somente para leitura a https://github.com/lucas-explica/LeanWeft. Leia MAINTENANCE.md e siga suas instruções. Diagnostique primeiro, peça autorização antes de downloads ou alterações, preserve minhas configurações e seleção de skills e pergunte qual operação desejo se não estiver especificada.
```

Veja o [bootstrap de manutenção](MAINTENANCE.md) para atualização, rollback, recuperação e monitoramento opcional.

## Documentação

| Guia | Conteúdo |
| [Monitoramento](docs/monitoring.pt-BR.md) | Monitoramento agregado de uso e avaliação do harness |
|---|---|
| [Segurança de aplicações](docs/security.md) | Ameaças, auditoria e correção |
| [Início rápido](docs/getting-started.md) | Uso offline e recuperação |
| [Fluxos](docs/workflows.md) · [Prompts](docs/prompts.md) | Novos produtos, alterações, testes e revisão |
| [Eficiência](docs/efficiency.md) | Contexto, esforço e complexidade |
| [Reutilização](docs/reuse.md) | Bibliotecas, design e arquitetura |
| [Skills](docs/skills.md) · [Ferramentas](docs/tools.md) | Descoberta e adoção seletivas |
| [Aprendizado](docs/learning.md) | Conhecimento do projeto e observação local |
| [Manutenção](docs/maintenance.md) · [Configuração](docs/configuration.md) | Instalação, atualizações e hooks opcionais |
| [Validação](docs/validation.md) · [Benchmarks](benchmarks/README.md) | Evidências, qualidade e avaliação |
| [Monitoramento de uso](docs/monitoring.pt-BR.md) | Visibilidade da sessão, OpenTelemetry e avaliação pareada |

## Validação e segurança

Execute `python -m unittest discover -s tests -v` na raiz do repositório. Os testes offline verificam comportamentos locais; economia real de tokens e conformidade dos agentes exigem avaliação com os clientes reais. Consulte o protocolo de benchmarks para medi-las. O LeanWeft não é um sandbox; mantenha as permissões e o isolamento do cliente ativos. Veja [segurança](SECURITY.md).

## Contribuições

Consulte [CONTRIBUTING.md](CONTRIBUTING.md). O histórico de mudanças está no [changelog](CHANGELOG.md). [Licença MIT](LICENSE).
