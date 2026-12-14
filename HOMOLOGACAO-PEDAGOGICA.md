# Homologação da revisão pedagógica — Issue #13

A revisão dos passos dos 11 laboratórios preserva os validadores e altera a forma de execução pelo aluno. A homologação Linux da v1.2.2 continua sendo evidência histórica, não comprovação desta revisão.

## Gate obrigatório antes do merge

- [ ] python3 scripts/validate_course.py
- [ ] python3 scripts/test_validators.py
- [ ] python3 scripts/test_setup.py
- [ ] Execução real das 34 tarefas dos 11 labs em Girus v0.6.1, observando o mesmo terminal durante cada tarefa, inclusive a retomada entre tarefas.
- [ ] Confirmar conteúdo dos arquivos de configuração no frontend, botões copiáveis, falhas intencionais, isolamento do cluster Kubernetes e a limpeza.
- [ ] Registrar resultado dos testes, ambiente, SHA e evidências reais.
- [ ] Revisão pedagógica por professor: aluno iniciante consegue dizer o que cada ação faz e observar a saída.

Não usar o status da v1.2.2 para declarar estes itens PASS. A revisão exige nova homologação em runtime. Status inicial: BLOCKED (Girus/Docker ausentes no ambiente desta sessão).
