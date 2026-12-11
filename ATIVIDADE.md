# Atividade integradora — Painel de Status

Você recebeu uma aplicação estática simples que apresenta a disponibilidade de serviços fictícios. Ela funciona, possui testes e build, mas ainda não foi preparada para entrega automatizada. A missão é torná-la reproduzível, versionada e operável. Não é necessário criar funcionalidades de React: My Daily Habits é a demonstração em React/Vite, e esta aplicação independente usa JavaScript e Node nativo para reduzir dependências. Os comandos npm são equivalentes.

## Começar
Siga [ENTREGA.md — passo a passo](ENTREGA.md). Crie um repositório vazio na sua própria conta GitHub e copie somente o conteúdo de starter/ para uma pasta independente no Ubuntu/WSL (por exemplo, ~/devops-status). O clone do curso é apenas material de consulta. Não faça fork nem envie suas atividades ao repositório do professor. Os labs Girus são efêmeros; registre seus resultados no projeto próprio antes de sair. Visibilidade conforme o professor; Pages gratuito normalmente exige repositório público. Não copie o .git do curso nem os workflows do exemplo My Daily Habits.

## Marcos obrigatórios
| Marco | Aula | Produto verificável |
|---|---|---|
| M1 | [01](aula-01/README.md) | GitHub, commit inicial, branch e PR revisado |
| M2 | [02](aula-02/README.md) | Evidência de Linux/Docker e script de verificação |
| M3 | [03](aula-03/README.md) | `compose.yaml`, rede, volume, teste de persistência |
| M4 | [04](aula-04/README.md) | `Dockerfile`, `.dockerignore`, CI com falha e recuperação |
| M5 | [05](aula-05/README.md) | Workflow de deploy, URL Pages e verificação HTTP |
| M6 | [06](aula-06/README.md) | `infra/` com HCL, ciclo local e limpeza |
| M7 | [07](aula-07/README.md) | Prática guiada de Kubernetes no Girus (`iteam-kubernetes`) e análise de adoção |
| M8 | [08](aula-08/README.md) | Evidências de diagnóstico, runbook e apresentação |

## Contrato do desafio
- Não altere os testes para esconder defeitos. A falha intencional da Aula 4 deve acontecer somente em branch, ser observada e depois revertida antes do merge.
- Docker, Compose, workflows, HCL e documentação de operação devem ser criados pelo aluno. Os arquivos não vêm resolvidos.
- O Pages publica a pasta `dist/`, não a imagem Docker; documente os dois caminhos. O Redis ou serviço auxiliar da Aula 3 não se torna dependência da aplicação estática; é um exercício isolado de rede/persistência.
- IaC é uma demonstração local: não declare que criou uma nuvem real. Não use credenciais AWS, nem aceite cobrança. `terraform_data` é um recurso local integrado ao Terraform, não uma VM.
- Kubernetes tem teoria e prática definitiva no Girus (`kubernetes-fundamentos` + `iteam-kubernetes`: Deployment Nginx, Service, HTTP 200, scaling 2→4, self-healing e limpeza). O projeto Painel de Status continua sem deploy obrigatório em Kubernetes, preservando o critério de não adotar orquestração onde não é necessária.
- Logs HTTP e estatísticas de containers serão suficientes para a prática introdutória de observabilidade; traces distribuídos serão discutidos conceitualmente, não simulados como se fossem reais.
- Evidências em `evidencias/` devem conter data, comando, saída relevante e explicação breve. Nunca inclua segredos, state, arquivos de plano ou dados pessoais.
- Cada marco deve ter commits compreensíveis, PR principal com descrição e link de evidência; resultados pós-merge podem exigir PR complementar de documentação. Ver [ENTREGA.md](ENTREGA.md).

## Critério de encerramento
Mostre seu site, seu PR vermelho e verde, a execução do container e a evidência de diagnóstico. Reproduza um comando escolhido pelo professor e explique o que mudou. A qualidade da aparência não é critério. Não envie um gabarito ou só prints: o código e a execução são essenciais.

## Assistência por inteligência artificial
É permitido pedir explicações, ajuda de diagnóstico, referências oficiais e revisão de uma tentativa própria. Preserve o [protocolo de tutoria](starter/AGENTS.md) ao copiar o starter; se o chat não o carregar, forneça o conteúdo do arquivo. Use as pistas para construir e testar sua solução, sem delegar a implementação dos marcos nem fabricar evidências. A prática guiada no Girus continua permitindo os comandos apresentados no roteiro. Esta orientação não altera a rubrica nem os requisitos de entrega.
