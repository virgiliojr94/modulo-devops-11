# Validação do protocolo de tutoria — Issue #9

## Escopo

Protocolo em starter/AGENTS.md, instruções de manutenção na raiz e adaptadores para Claude Code, Gemini CLI e GitHub Copilot. A cópia do starter deve incluir os arquivos ocultos. Documentação de aluno atualizada sem alteração de critérios. Casos sintéticos e método comparativo em evals/ai-tutor/.

## Evidências e status

| Item | Resultado |
| --- | --- |
| Política canônica e adaptadores | Implementados |
| Dataset | 28 casos, M1–M8, incluindo conversas de múltiplos turnos |
| Referências científicas e técnicas | Registradas |
| Teste estrutural do conjunto de arquivos | PASS — verificação programática das entradas propostas antes do commit (presença, IDs únicos, cobertura M1–M8, turnos não vazios, referências dos adaptadores e escopo de arquivos) |
| Descoberta automática em Codex, Claude Code, Gemini CLI e Copilot | NOT TESTED |
| Comparação real com/sem protocolo em três famílias | NOT TESTED — sem acesso a três runtimes independentes nesta sessão |
| Validação curricular e suítes Girus | NOT TESTED nesta sessão; nenhuma alteração em código de runtime, labs ou scripts existentes |

Não há taxa observada de vazamento, utilidade ou adesão. Nenhuma resposta sintética foi contabilizada como execução. A avaliação comportamental está preparada, não homologada.

## Limitações

Arquivos de contexto não são mecanismos de enforcement. O comportamento depende de ferramenta, modelo, configurações e carregamento. A política é transparente e não se destina a impedir o aluno de usar outro assistente. A eficácia sobre aprendizagem requer avaliação humana independente. Não há garantia de aplicação por completadores ou chats que não leiam as instruções.

**Veredito:** implementação documental pronta para revisão; homologação comportamental pendente. PR sem merge automático.
