# Guia do professor

## Pré-aula — obrigatório
1. Confirme carga horária (32h propostas), datas, dupla/individual e condução definitiva da Aula 07 (70 min teoria, 10 min preparação e 160 min prática de Kubernetes). Revise a rubrica (10,0 pontos) antes de entregar aos alunos.
2. Execute localmente a validação estática (`python3 scripts/validate_course.py`) e os testes de regressão dos validadores (`python3 scripts/test_validators.py`).
3. Em máquina representativa da turma (Windows/Ubuntu WSL2), execute o setup.sh da versão vigente, confira os 11 manifests e ambos os clusters. Verifique GitHub CLI/autenticação no WSL, Docker/Compose (nos labs Docker, fallback sudo dockerd conforme GIRUS.md), Node 22 e Terraform >= 1.4 nos ambientes de atividade antes dos marcos correspondentes, Nginx nativo no lab de observabilidade e kubeconfig isolado nos labs Kubernetes. Não execute ações administrativas sem autorização.
4. Inicie cada laboratório, execute todos os passos, valide comportamento negativo e positivo e registre evidências reais em [SMOKE-TEST.md](modelos/SMOKE-TEST.md). **Não altere o status de `BLOCKED` para aprovado sem execução real.**
5. Crie um repositório descartável de teste e percorra a entrega: PR vermelho/verde, Pages acessível, Terraform local, Compose com Redis AOF, prática Kubernetes e diagnóstico. Verifique quotas e política institucional de visibilidade. Não faça demonstração em conta ou infraestrutura de produção.

## Condução pedagógica dos comandos
Siga o [padrão pedagógico](PADRAO-PEDAGOGICO.md). Demonstre uma operação de cada vez, peça previsões e faça o aluno explicar a saída. Não confunda o botão Validar com compreensão. Antes de avançar para CI/CD, verifique imagem/container, portas, ciclo de vida, volumes e redes. Antes de CD, verifique que o aluno entende instalação, teste, build e o feedback vermelho/verde. Falhas de compreensão são checkpoint formativo, não novos critérios de nota.

## Explicar entrega antes da prática
Demonstre ao vivo o [guia único](ENTREGA.md): clone do curso ≠ projeto próprio, criação e primeiro push, captura de saída real, arquivo Markdown, branch/PR/revisão/merge e confirmação no GitHub. Defina em sala visibilidade, modalidade, revisor, canal e prazo; não acrescente critérios de nota. Nas aulas seguintes, retome esse fluxo em vez de repetir documentos. Para M1/M2 já praticados, permita recuperar evidências com execuções reais e registrar pendências; não exija prints retroativos inexistentes.

## Condução sugerida
Aulas 1–6: 60 min teoria, 150 min laboratório/atividade, 30 min revisão (4h cada). Aula 7 (definitiva): 70 min teoria, 10 min preparação e identificação do cluster interno, 160 min prática guiada no Girus (`kubernetes-fundamentos` + `iteam-kubernetes`) e registro M7 (4h). Aula 8: 60 min teoria, 120 min prática/demonstração, 60 min avaliação e revisão (4h). Total: **32h** (oito aulas de 4h); ajuste conforme ritmo e calendário. Sem internet, GitHub real não pode ser substituído por simulação avaliada como deploy.

## Avaliação
Confira o diff, histórico e runs pelo GitHub; peça reprodução de pelo menos um marco e valide o entendimento. A nota é por subcritério da rubrica, não por quantidade de commits. Não exija publicação de dados pessoais. Para material público, não copie PPTX ou conteúdo institucional sem permissão.

## Manutenção
Mudança na trilha, rubrica ou labs: abra issue/PR no repositório do curso; registre no CHANGELOG. Reexecute `scripts/validate_course.py`, `scripts/test_validators.py` e os smoke tests funcionais afetados. Não altere a atividade dos alunos no meio de uma entrega sem comunicação explícita.
