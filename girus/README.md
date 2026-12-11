# Laboratórios Girus do Módulo 11 (ITEAM)

Onze manifests `ConfigMap` (`app: girus-lab-template`, namespace `girus`), seguindo a estratégia `PATCH → EXTEND → CREATE` sobre o catálogo oficial do Girus (`badtuxx/girus-cli v0.6.1`). São laboratórios de treino e extensão, não gabaritos da entrega.

| Lab (`girus/labs/<nome>`) | Aula | Estratégia | Imagem | Privilegiado | Requisito específico |
|---|---|---|---|---|---|
| `iteam-git` | 01 | `CREATE` | `linuxtips/girus-devops:0.1` | `false` | `git` na imagem |
| `linux-comandos-basicos` | 02 | `PATCH` | `linuxtips/girus-devops:0.1` | `false` | Patch mínimo (`"dorme"` → `'dorme'`) + correções pedagógicas sob GPL-3.0 ([LICENSE](labs/linux-comandos-basicos/LICENSE)) |
| `docker-fundamentos` | 02 | `PATCH` | `linuxtips/girus-devops:0.1` | `true` | Validadores estritos, fallback `sudo dockerd` (em vez de `inicia-docker`), GPL-3.0 ([LICENSE](labs/docker-fundamentos/LICENSE)) |
| `docker-fundamentos-redes` | 03 | `PATCH` | `linuxtips/girus-devops:0.1` | `true` | Validadores estritos, fallback `sudo dockerd`, limpeza pós-validação, GPL-3.0 ([LICENSE](labs/docker-fundamentos-redes/LICENSE)) |
| `docker-volumes` | 03 | `PATCH` | `linuxtips/girus-devops:0.1` | `true` | Validadores estritos, fallback `sudo dockerd`, limpeza pós-validação, GPL-3.0 ([LICENSE](labs/docker-volumes/LICENSE)) |
| `docker-compose` | 03 | `PATCH` | `linuxtips/girus-devops:0.1` | `true` | Validadores estritos, fallback `sudo dockerd`, limpeza pós-validação, GPL-3.0 ([LICENSE](labs/docker-compose/LICENSE)) |
| `iteam-ci-local` | 04/05 | `CREATE` | `node:22.14.0-bookworm` | `false` | Runtime nativo Node.js + npm; starter em `/tmp/iteam-ci` |
| `iteam-terraform-local` | 06 | `CREATE` | `linuxtips/girus-devops:0.1` | `false` | Terraform >= 1.4 (`terraform_data`, sem cloud nem privilégio) |
| `kubernetes-fundamentos` | 07 | `PATCH` | `linuxtips/girus-kind-single-node:0.1` | `false` | Executa no cluster isolado `kind-iteam-k8s-lab` via Secret `iteam-k8s-lab-kubeconfig`, GPL-3.0 ([LICENSE](labs/kubernetes-fundamentos/LICENSE)) |
| `iteam-kubernetes` | 07 | `EXTEND` | `linuxtips/girus-kind-single-node:0.1` | `false` | Extensão no cluster isolado `kind-iteam-k8s-lab`: Nginx 2→4, Service, HTTP 200, self-healing e limpeza |
| `iteam-observabilidade` | 08 | `CREATE` | `nginx:1.27.4` | `false` | Runtime nativo Nginx + `curl` sem privilégio |

Laboratórios opcionais complementares do catálogo embutido (`terraform-fundamentos`, `linux-monitoramento-sistema`) podem ser usados diretamente (`REUSE`) quando desejado.

## Instalar no cluster local do Girus (professor ou aluno via `setup.sh`)
Para alunos e preparação rápida, o script unificado [setup.sh](../setup.sh) (referência de compatibilidade: **Girus CLI `v0.6.1`**, sem atualização automática de instalações existentes) automatiza de forma idempotente:
- a criação (`--skip-port-forward`) ou reutilização do cluster `kind-girus`, incluindo recuperação automática dos deployments oficiais (`girus-backend` e `girus-frontend`) após `girus stop`;
- o provisionamento do cluster Kubernetes isolado `kind-iteam-k8s-lab`, revogando o `ClusterRoleBinding` `lab-test-user-admin-access` do cluster host e criando o Secret `iteam-k8s-lab-kubeconfig` + `Role`/`RoleBinding` `iteam-k8s-lab-kubeconfig-reader` (menor privilégio em `lab-test-user`);
- a preservação do contexto original do `kubectl`;
- o diagnóstico opcional de CoreDNS em WSL2 (suporte a `GIRUS_COREDNS_UPSTREAM="1.1.1.1 8.8.8.8" ./setup.sh`; Windows/WSL2 permanece **não certificado** até homologação em runtime);
- a importação dos 11 `ConfigMap`s no contexto dedicado, a inicialização persistente (desacoplada do shell) do encaminhamento local em `127.0.0.1` (`8000` e `8080`) e a verificação real da API, da interface web e dos 11 laboratórios.

No fluxo manual pelo host, após `girus create cluster`, confirme o contexto Kubernetes **do Girus** (`kind-girus`); nunca aplique em cluster de produção ou compartilhado.

> **Importante:** o `girus-backend` carrega os `ConfigMap`s de laboratório **somente na inicialização**. Aplicar manifestos via `kubectl apply` sem reiniciar o deployment do backend não exibe os templates na interface web nem em `girus list labs`.

### Método recomendado (CLI oficial — aplica, reinicia backend e restaura port-forward)

```bash
kubectl config current-context
kubectl get namespace girus
# Só após confirmar o contexto do Girus:
for f in girus/labs/*/lab.yaml; do
  girus create lab -f "$f"
done
girus list labs
```

### Alternativa manual via `kubectl` (com reinício obrigatório do rollout)

```bash
kubectl config current-context
kubectl get namespace girus
kubectl apply -f girus/labs/ -R
kubectl rollout restart deployment/girus-backend -n girus
kubectl rollout status deployment/girus-backend -n girus --timeout=60s
kubectl get configmaps -n girus -l app=girus-lab-template
```

Se utilizar a alternativa manual e a interface em `http://localhost:8000` desconectar após o reinício do backend, reative o port-forward (`kubectl port-forward -n girus svc/girus-backend 8080:8080` e `svc/girus-frontend 8000:80`). Não modifique a imagem nem os manifests base do backend.

Para remover **apenas os laboratórios próprios ITEAM**, preservando os seis laboratórios oficiais modificados (`linux-comandos-basicos`, `docker-fundamentos`, `docker-fundamentos-redes`, `docker-volumes`, `docker-compose` e `kubernetes-fundamentos`), após encerrar as sessões:

```bash
kubectl config current-context
for f in girus/labs/iteam-*/lab.yaml; do
  kubectl delete -f "$f"
done
kubectl rollout restart deployment/girus-backend -n girus
kubectl rollout status deployment/girus-backend -n girus --timeout=60s
```

> **Não execute `kubectl delete -f girus/labs/ -R`:** isso removeria os `ConfigMap`s dos seis laboratórios oficiais corrigidos do cluster. Caso deseje restaurar a versão upstream de um desses laboratórios, execute explicitamente `girus create lab <nome-do-lab>`.

## Licenciamento dos laboratórios oficiais redistribuídos (GPL-3.0)
Os seis templates oficiais modificados (`girus/labs/linux-comandos-basicos/lab.yaml`, `girus/labs/docker-fundamentos/lab.yaml`, `girus/labs/docker-fundamentos-redes/lab.yaml`, `girus/labs/docker-volumes/lab.yaml`, `girus/labs/docker-compose/lab.yaml` e `girus/labs/kubernetes-fundamentos/lab.yaml`) redistribuem versões corrigidas dos templates de `badtuxx/girus-cli` sob a **GNU GPL-3.0**. Cada diretório inclui aviso destacado de modificação com data (`2026-12-08`) no cabeçalho do YAML e a cópia integral da licença (`LICENSE`), em conformidade com as seções 4 e 5 da GPL-3.0, mantendo-se como obra agregada independente dos demais materiais do curso.

## Preparar CI local (`iteam-ci-local`) e Docker nos labs DinD
- Em `iteam-ci-local`, o pod usa a imagem `node:22.14.0-bookworm` (`privileged: false`), com Node.js e npm nativos. Clone o repositório publicado do curso, copie `starter/.` para `/tmp/iteam-ci/` e entre nesse diretório. O lab verifica build e falha controlada localmente; não substitui runs reais do GitHub Actions.
- Nos quatro laboratórios Docker (`docker-fundamentos`, `docker-fundamentos-redes`, `docker-volumes`, `docker-compose`), caso o daemon não responda, use o fallback `docker info >/dev/null 2>&1 || (sudo dockerd >/tmp/dockerd.log 2>&1 & sleep 3 && docker info)` em vez de `inicia-docker` (pois `/sys` é somente leitura).

## Segurança, privilégios e cluster Kubernetes isolado
- Sete laboratórios (`iteam-git`, `linux-comandos-basicos`, `iteam-ci-local`, `iteam-terraform-local`, `kubernetes-fundamentos`, `iteam-kubernetes` e `iteam-observabilidade`) executam **sem modo privilegiado** (`privileged: false`).
- Nos laboratórios de Kubernetes (`kubernetes-fundamentos` e `iteam-kubernetes`), os alunos não recebem `cluster-admin` no cluster host `kind-girus` (o `setup.sh` revoga `lab-test-user-admin-access` e concede apenas leitura do Secret `iteam-k8s-lab-kubeconfig` via `iteam-k8s-lab-kubeconfig-reader`), operando sobre o cluster isolado `kind-iteam-k8s-lab`.
- Os quatro laboratórios Docker (`docker-fundamentos`, `docker-fundamentos-redes`, `docker-volumes` e `docker-compose`) utilizam `privileged: true` conforme o padrão upstream para Docker-in-Docker; execute exclusivamente no Girus pessoal/dedicado.

## Homologação e preparação da turma
A validação estática (`python3 scripts/validate_course.py`) e os testes de regressão dos validadores (`python3 scripts/test_validators.py`) **não substituem a homologação funcional em runtime**. A v1.2.2 registrou 11/11 labs e 34/34 tarefas aprovados em Linux x86_64 ([relatório](../FINAL_VALIDATION_v1.2.2.md)); WSL2 integral ainda não certificado. Para cada ambiente representativo da turma, siga [PROFESSOR.md](../PROFESSOR.md) e preencha [SMOKE-TEST.md](../modelos/SMOKE-TEST.md) em uma máquina com Girus instalado.
