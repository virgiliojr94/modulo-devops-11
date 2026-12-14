# Homologação da revisão pedagógica — Issue #13

A revisão dos passos dos 11 laboratórios preserva os validadores e altera a forma de execução pelo aluno. A homologação Linux da v1.2.2 continua sendo evidência histórica, não comprovação desta revisão.

## Validação parcial — 14/12/2026

- Comparação dos 11 manifests com a main original 0eea040d03feb0dc73a7d6cb86fd0b08e1484ca7: 34 tarefas, 42 comandos de validação e seus resultados esperados preservados; metadados de imagem, privilégios e duração preservados. Uma mensagem de erro de limpeza foi atualizada para remoção nominal.
- Instruções copiáveis: 162 → 346, com decomposição das operações e exceções justificadas.
- Execução local direcionada (Node v22.16.0, Git e Bash): 7 tarefas passaram — Git T1/T2, Linux T1/T2/T4, CI T1/T2. A falha real de CI foi rejeitada pelo validador antes da restauração; o verde posterior passou. Os comandos e validadores foram transcritos do readback dos manifests para um harness local, com caminhos temporários e clone redirecionado ao bundle disponível; os hashes dos arquivos executáveis relevantes do starter foram conferidos com a main. Não equivale à execução da suíte integral nem do Girus.
- Roteiros revisados do professor: 70 blocos Bash conferidos com bash -n (29 Docker, 41 CI/CD); execução Docker/Actions/Pages não realizada.
- Testes de percurso no repositório adaptados para um Bash persistente, preservando verificações e tratando somente falhas intencionais identificadas.
- Bloqueios: ambiente sem Docker/Girus e sem resolução DNS de github.com para clonar a branch; suíte integral e interface real não executadas. Não publicar nem mergear antes da homologação abaixo.

## Gate obrigatório antes do merge

- [ ] python3 scripts/validate_course.py
- [ ] python3 scripts/test_validators.py
- [ ] python3 scripts/test_setup.py
- [ ] Execução real das 34 tarefas dos 11 labs em Girus v0.6.1, observando o mesmo terminal durante cada tarefa, inclusive a retomada entre tarefas.
- [ ] Confirmar conteúdo dos arquivos de configuração no frontend, botões copiáveis, falhas intencionais, isolamento do cluster Kubernetes e a limpeza.
- [ ] Registrar resultado dos testes, ambiente, SHA e evidências reais.
- [ ] Revisão pedagógica por professor: aluno iniciante consegue dizer o que cada ação faz e observar a saída.

Não usar o status da v1.2.2 para declarar estes itens PASS. A revisão exige nova homologação em runtime. Status inicial: BLOCKED (Girus/Docker ausentes no ambiente desta sessão).
