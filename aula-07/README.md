# Aula 07 — Kubernetes: conceitos, prática guiada e critérios de adoção

Apresentação definitiva da Aula 07 (disponibilizada pelo professor em sala) · [Voltar à trilha](../README.md)

## Você já deve saber
Conceitos de container, imagem, porta, serviço e Compose das aulas anteriores.

## O que esta aula entrega
Compreender e praticar orquestração declarativa: Pod, Deployment, Service, acesso HTTP, escalabilidade (2 → 4 réplicas), reconciliação (self-healing), limpeza de recursos e critérios técnicos de quando NÃO usar Kubernetes.

## Laboratório
`kubernetes-fundamentos` (reuso introdutório) + `iteam-kubernetes` (extensão definitiva). Consulte [GIRUS.md](../GIRUS.md) e [laboratórios próprios](../girus/README.md).

## Bloco teórico — 70 minutos

| Minutos | Tema | Condução |
|---|---|---|
| 00–05 | Retomada | Compose em um host; quais problemas aparecem com vários hosts? |
| 05–15 | Orquestração | Estado desejado versus observado; papel do cluster e seus controladores. |
| 15–25 | Pod | Unidade de execução; containers compartilham rede e podem compartilhar volumes. Pod não é VM; normalmente é descartável. |
| 25–35 | Deployment | Controla ReplicaSets que mantêm Pods, réplicas e atualizações graduais. Distinguir imagem de estado desejado. |
| 35–45 | Service | Endpoint estável para Pods selecionados por labels; Pod IP pode mudar; ClusterIP não implica acesso público. |
| 45–55 | Self-healing e Scaling | Perda de Pod e recriação automática; réplicas horizontais, escala manual e HPA (que depende de métricas). |
| 55–65 | Quando NÃO usar K8s | Site estático, aplicação pequena em único host, equipe sem capacidade operacional ou requisitos já satisfeitos por PaaS/Compose. |
| 65–70 | Síntese | Cenário de falha e escolha arquitetural; verificação de entendimento antes da prática. |

## Preparação do ambiente — 10 minutos (70–80 min)
1. Inicie o laboratório no Girus e aguarde o cluster Kubernetes interno (`linuxtips/girus-kind-single-node:0.1`) ficar pronto.
2. **Identifique o cluster Kubernetes interno do laboratório** antes de criar ou excluir qualquer recurso:
   - `kubectl config current-context` deve iniciar com `kind-` (cluster local, nunca remoto/produção).
   - `kubectl get nodes` deve listar exatamente **1 nó** `control-plane`.
   - `kubectl get namespace girus` deve retornar `NotFound` (garante que você está no cluster interno do laboratório e não no cluster Girus do host).
3. Crie o diretório de evidências `mkdir -p /tmp/iteam-k8s`.

## Bloco prático definitivo e registro M7 — 160 minutos (80–240 min)
1. (Aquecimento rápido) Explore `kubernetes-fundamentos` no Girus para observar nós, namespaces, `kube-system` e criação de um Pod.
2. Execute o laboratório `iteam-kubernetes` no Girus em namespace isolado (`iteam-k8s`):
   - Confirme a identificação do cluster interno do laboratório e crie o Deployment `nginx-app` (`nginx:alpine`, 2 réplicas) aguardando `2/2 Ready`.
   - Exponha via Service `nginx-service` (NodePort na porta 80), confirme endpoints ativos e valide acesso HTTP 200 com `curl`.
   - Escale de 2 para 4 réplicas (`kubectl scale`) e confirme `4/4 Ready`.
   - Provoque **self-healing**: registre os 4 Pods, exclua um Pod com `kubectl delete pod` e comprove que o ReplicaSet criou um novo Pod substituto mantendo 4 réplicas em execução.
   - Reconfirme o cluster interno do laboratório, execute a limpeza completa (`kubectl delete namespace iteam-k8s`) e confirme `NotFound`.
3. Não utilize clusters externos nem implante o projeto Painel de Status em Kubernetes.

## Registro versionado — M7
Crie `evidencias/M7.md` contendo:
1. Evidências reproduzíveis da prática em `iteam-kubernetes`: identificação do cluster interno, criação do Deployment (2 réplicas), Service + HTTP 200, scaling para 4 réplicas, exclusão de Pod e novo Pod criado pelo self-healing, e remoção do namespace.
2. Análise com suas próprias palavras: (a) papel de Pod, Deployment e Service; (b) por que o Painel de Status estático não exige Kubernetes; (c) um cenário concreto em que a adoção de Kubernetes seria tecnicamente justificável.

Abra PR com o [modelo](../modelos/PR.md) e faça push antes de encerrar o Girus.

## Critério de pronto
Prática completa validada no Girus (identificação do cluster interno, Deployment, Service, HTTP 200, scaling 2→4, self-healing e limpeza) e análise fundamentada diferenciando os três objetos e justificando a escolha arquitetural.

## Se você travou
Se `kubectl get nodes` demorar ao abrir `iteam-kubernetes`, aguarde o boot do Kind interno no pod (`linuxtips/girus-kind-single-node:0.1`). Confirme o acesso HTTP usando `NODE_IP` do nó (`kubectl get nodes -o wide`) + `NodePort` do Service.

## Referência oficial
https://kubernetes.io/docs/concepts/workloads/pods/ · https://kubernetes.io/docs/concepts/workloads/controllers/deployment/ · https://kubernetes.io/docs/concepts/services-networking/service/ · https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/
