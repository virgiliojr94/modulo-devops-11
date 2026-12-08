# Laboratórios Girus do Módulo 11 (ITEAM)

Seis manifests `ConfigMap` (`app: girus-lab-template`, namespace `girus`), seguindo a estratégia `REUSE → PATCH → EXTEND → CREATE` sobre o catálogo oficial do Girus (`badtuxx/girus-cli v0.6.1`). São laboratórios de treino e extensão, não gabaritos da entrega.

| Lab (`girus/labs/<nome>`) | Aula | Estratégia | Imagem | Privilegiado | Requisito específico |
|---|---|---|---|---|---|
| `iteam-git` | 01 | `CREATE` | `linuxtips/girus-devops:0.1` | `false` | `git` na imagem |
| `linux-comandos-basicos` | 02 | `PATCH` | `linuxtips/girus-devops:0.1` | `false` (padrão) | Patch mínimo de 1 linha (`"dorme"` → `'dorme'`) sobre lab oficial redistribuído sob GPL-3.0 ([LICENSE](labs/linux-comandos-basicos/LICENSE)) |
| `iteam-ci-local` | 04/05 | `CREATE` | `linuxtips/girus-devops:0.1` | `true` | Node local ou Docker (`inicia-docker`) + `node:22-alpine`; starter em `/tmp/iteam-ci` |
| `iteam-terraform-local` | 06 | `CREATE` | `linuxtips/girus-devops:0.1` | `false` | Terraform >= 1.4 (`terraform_data`, sem cloud nem privilégio) |
| `iteam-kubernetes` | 07 | `EXTEND` | `linuxtips/girus-kind-single-node:0.1` | `true` | Extensão mínima de `kubernetes-deployment`: Nginx 2→4, Service, HTTP 200, self-healing e limpeza |
| `iteam-observabilidade` | 08 | `CREATE` | `linuxtips/girus-devops:0.1` | `true` | Docker (`inicia-docker`), `curl` e `nginx:alpine` |

Os demais laboratórios oficiais da trilha (`docker-fundamentos`, `docker-fundamentos-redes`, `docker-volumes`, `docker-compose`, `kubernetes-fundamentos` e, opcionalmente, `terraform-fundamentos`) são reutilizados integralmente (`REUSE`) diretamente do catálogo embutido no cluster.

## Instalar no cluster local do Girus (professor ou aluno via `setup.sh`)
Para alunos e preparação rápida, o script unificado [setup.sh](../setup.sh) (referência de compatibilidade: **Girus CLI `v0.6.1`**, sem atualização automática de instalações existentes) automatiza de forma idempotente a criação (`--skip-port-forward`) ou reutilização do cluster `kind-girus`, a preservação do contexto original do `kubectl`, a importação dos seis `ConfigMap`s no contexto dedicado, a restauração do encaminhamento local em `127.0.0.1` e a verificação real da API, da interface web e dos laboratórios.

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

Para remover **apenas os laboratórios próprios ITEAM**, preservando o laboratório oficial modificado `linux-comandos-basicos`, após encerrar as sessões:

```bash
kubectl config current-context
for f in girus/labs/iteam-*/lab.yaml; do
  kubectl delete -f "$f"
done
kubectl rollout restart deployment/girus-backend -n girus
kubectl rollout status deployment/girus-backend -n girus --timeout=60s
```

> **Não execute `kubectl delete -f girus/labs/ -R`:** isso removeria o `ConfigMap` oficial `linux-comandos-basicos-lab` do cluster. Caso deseje restaurar a versão upstream desse laboratório, execute explicitamente `girus create lab linux-comandos-basicos`.

## Licenciamento do laboratório Linux redistribuído
O arquivo `girus/labs/linux-comandos-basicos/lab.yaml` redistribui uma versão minimamente corrigida do template oficial de `badtuxx/girus-cli` sob a **GNU GPL-3.0**. O diretório inclui aviso destacado de modificação/data no cabeçalho do YAML e a cópia integral da licença em [labs/linux-comandos-basicos/LICENSE](labs/linux-comandos-basicos/LICENSE), em conformidade com as seções 4 e 5 da GPL-3.0, mantendo-se como obra agregada independente dos demais materiais do curso.

## Preparar CI local (`iteam-ci-local`)
Dentro do terminal do lab, clone o repositório publicado do curso, copie `starter/.` para `/tmp/iteam-ci/` e entre nesse diretório. Como `linuxtips/girus-devops:0.1` não possui Node.js pré-instalado, valide `docker info || inicia-docker` e utilize `node:22-alpine`. O lab verifica build e falha controlada localmente; não substitui runs reais do GitHub Actions.

## Segurança e privilégios
- `iteam-git`, `linux-comandos-basicos` e `iteam-terraform-local` executam **sem modo privilegiado** (`privileged: false` / padrão).
- `iteam-ci-local`, `iteam-kubernetes` e `iteam-observabilidade` utilizam `privileged: true` conforme o padrão upstream para Docker-in-Docker / Kind-in-Docker; execute exclusivamente no Girus pessoal/dedicado.

## Homologação obrigatória (status atual: `BLOCKED`)
A validação estática (`python3 scripts/validate_course.py`) e os testes de regressão dos validadores (`python3 scripts/test_validators.py`) **não substituem a homologação funcional em runtime**. Antes da turma, siga [PROFESSOR.md](../PROFESSOR.md) e preencha [SMOKE-TEST.md](../modelos/SMOKE-TEST.md) em uma máquina com Girus instalado.
