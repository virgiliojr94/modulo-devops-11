# Rubrica — 10,0 pontos

Proposta a ser ratificada pelo professor. Cada subcritério vale integralmente quando demonstrado; metade se parcialmente demonstrado; zero se ausente ou não verificável. Não pontue screenshots isolados como execução comprovada. Entrega parcial é aceita.

| Marco | Competência | Pontos | Critérios |
|---|---|---:|---|
| M1 | Git | 1,0 | Repositório e commits (0,4); branch e PR com revisão (0,6). |
| M2 | Linux e Docker | 1,0 | Script e comandos explicados (0,5); container, HTTP e limpeza (0,5). |
| M3 | Compose | 1,0 | Stack válida e rede comprovada (0,5); volume e persistência após recriação (0,5). |
| M4 | Docker e CI | 1,5 | Dockerfile multi-stage e HTTP (0,6); workflow PR com npm ci/test/build (0,5); falha e recuperação demonstradas (0,4). |
| M5 | CD e cloud | 1,5 | Workflow após merge com permissões adequadas (0,7); Pages acessível e conteúdo correto (0,5); distinção CI/CD e Pages versus imagem (0,3). |
| M6 | Terraform | 1,5 | HCL e validação (0,5); plan/apply e no-op (0,6); destroy e higiene de state (0,4). |
| M7 | Kubernetes (teoria e prática) | 1,0 | Prática no Girus: Deployment, Service, HTTP 200, scaling 2→4, self-healing e limpeza (0,6); conceitos e justificativa de adoção ou não adoção (0,4). |
| M8 | Observabilidade | 1,0 | Logs e métricas com evidência (0,4); incidente, recuperação e reteste (0,4); limites e traces (0,2). |
| DOC | Reprodutibilidade | 0,5 | README e evidências rastreáveis/sanitizadas (0,5). |
| **Total** | | **10,0** | |

A demonstração final confirma autoria e entendimento; não é nota adicional. Em dupla, cada participante explica pelo menos um marco. A prática de Kubernetes é realizada no laboratório Girus (`iteam-kubernetes`); não é exigido deploy do Painel de Status em cluster nem uso de recursos cloud pagos.
