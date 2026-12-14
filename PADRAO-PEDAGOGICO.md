# Padrão pedagógico dos comandos — Módulo 11

Público: iniciantes, inclusive alunos sem experiência técnica. O objetivo é compreender antes de automatizar. Este padrão vale para labs, exemplos, guias e roteiros do professor; não para validadores e scripts internos de manutenção.

## Regra de elaboração

1. Diga o objetivo em linguagem simples e peça uma previsão antes da execução.
2. Apresente uma operação por comando copiável, usando o mesmo terminal ao longo da tarefa. Não cole todos os passos como um script.
3. Mostre como verificar a mudança e qual resultado observar, inclusive falhas intencionais.
4. Peça que o aluno explique o resultado e altere uma condição, quando isso fizer sentido. Validar a tarefa não demonstra por si só domínio conceitual.

Exemplo de ciclo de vida:

```bash
docker stop meu-nginx
```

Observe o container parado:

```bash
docker ps -a
```

Inicie e observe novamente:

```bash
docker start meu-nginx
```

```bash
docker ps
```

Não substitua essas operações por uma cadeia de comandos. Um argumento, uma flag ou um redirecionamento necessário não constituem por si só complexidade indevida. Ensine operadores de shell explicitamente quando forem o assunto da aula de Linux.

## Exceções técnicas, sempre identificadas

- Kubeconfig, RBAC, identificação de sessão e condições de segurança: não remover nem desmembrar proteções críticas para reduzir caracteres.
- Captura de PID/código de saída: a execução e a captura correspondente podem precisar permanecer na mesma linha. Explique a finalidade, sem exigir memorização.
- IP, NodePort e nome de Pod mudam em runtime: primeiro mostre a listagem legível; preserve captura dinâmica quando indispensável ao Girus. Não use endereços fixos fictícios.
- Configurações YAML/HCL/Nginx: apresente o conteúdo para leitura. Prefira edição manual quando o editor existir; o comando de escrita não interativa permanece como alternativa de compatibilidade com o terminal do lab. Não apresente um gerador printf como se fosse a linguagem de configuração.
- Limpeza e falha controlada: use escopo e nomes do laboratório. Não ensine limpeza indiscriminada no computador do aluno. Explique quando um erro é esperado; não esconda erros de aprendizagem.
- Automação, CI/CD, IaC e scripting: apresente encadeamentos depois de mostrar e entender cada operação, quando forem efetivamente o conteúdo.

## Contrato da plataforma

O Girus v0.6.1 interpreta apenas o primeiro trecho delimitado por crases em cada step. Cada comando copiável continua sendo um step independente de uma linha. Texto explicativo usa HTML code ou Markdown sem crases; não apresente heredoc ou bloco multilinha como um comando copiável no Girus. O terminal da prática mantém seu diretório e estado; se desconectar, confira pwd e retome no diretório da tarefa.

Os validadores continuam verificando estados reais. Não remova verificações para simplificar a interface. Para homologação, execute os comandos na ordem apresentada, em um terminal persistente, e confira resultados esperados e as 34 tarefas; uma falha intencional não é uma autorização para ignorar outras falhas.

A homologação da v1.2.2 é histórica. Alterações nos steps exigem nova execução dos labs antes de distribuição. Veja [modelos/SMOKE-TEST.md](modelos/SMOKE-TEST.md).
