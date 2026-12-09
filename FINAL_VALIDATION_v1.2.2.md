# Relatório Final de Remediação e Homologação — Girus v1.2.2

- **Data:** 2026-12-08 (`America/Boa_Vista`, UTC-4)
- **Repositório:** `virgiliojr94/modulo-devops-11`
- **Issue de referência:** `#7` (`fix(girus): remediação integral e homologação funcional dos 11 laboratórios (v1.2.2)`)
- **Branch candidata:** `fix/7-remediacao-homologacao-girus-v1.2.2` (base `v1.2.1` / `0b7a673`)
- **Ambiente homologado:** Linux `x86_64`, Docker Engine `29.10.1`, Girus CLI `v0.6.1`, Kind `v0.27.0` (`kindest/node:v1.32.2`), `kubectl v1.32.2`, `linuxtips/girus-backend:latest` (`sha256:91a9ea58...`), `linuxtips/girus-frontend:latest` (`sha256:71224687...`), Chrome via Chrome DevTools MCP em `http://127.0.0.1:8000`
- **Veredito Linux `x86_64`:** **GO** (`11/11` laboratórios concluídos, `34/34` tarefas obrigatórias aprovadas, `0` falsos positivos, `0` intervenções fora do roteiro, isolamento Kubernetes comprovado)
- **Veredito Windows/WSL2:** **CANDIDATO PARA HOMOLOGAÇÃO FINAL PELO RESPONSÁVEL** (remediações implementadas e testadas em Linux + testes unitários; compatibilidade Windows/WSL2 **não** declarada sem execução real nesse ambiente)

---

## 1. Correções Realizadas e Evidências

### 1.1 Agente 01 — Git e Linux (`iteam-git`, `linux-comandos-basicos`)
- **`girus/labs/iteam-git/lab.yaml`**
  - Substituídos `git log --oneline` (T1) e `git log --oneline --graph --all` (T2) por `git --no-pager log ...` com explicação de `--no-pager` e da tecla `q` para saída manual do paginador `less`.
  - Adicionadas saídas esperadas explícitas, dicas de recuperação (`Author identity unknown`, `vi` com `:q!`, paginador `q`) e limpeza pós-validação em `tips[]` (`rm -rf /tmp/iteam-git`).
- **`girus/labs/linux-comandos-basicos/lab.yaml`** (patch oficial GPL-3.0 preservado com `LICENSE` e cabeçalho atualizado `2026-12-08`)
  - Eliminado o falso positivo crítico da Tarefa 3 (`Gerenciamento de Processos`): o validador anterior aceitava o estado inicial limpo por ausência de `sleep`. Agora T3 exige evidência real da execução (`~/lab-practice/sleep-pid.txt` com PID numérico, `~/lab-practice/processos-nice.txt` com `nice 10` em `sleep`, e confirmação final de que nenhum processo `sleep` permanece ativo).
  - Fortalecida a Tarefa 4 (`Gerenciamento de Permissões Básicas`): além da existência dos caminhos, o validador verifica permissões octais exatas via `stat -c '%a'` (`644` em `perm_test.txt` e `750` em `test_dir`) e usa `printf` com aspas simples limpas.

### 1.2 Agente 02 — Docker Fundamentos, Redes, Volumes e Compose
Os 4 laboratórios oficiais da trilha Docker passaram a ser distribuídos como patches em `girus/labs/` mantendo autoria upstream (`LINUXtips / badtuxx/girus-cli v0.6.1`), cópia integral da licença **GPL-3.0** (`LICENSE` em cada diretório) e cabeçalho de modificação com data `2026-12-08`, utilizando tags reproduzíveis (`alpine:3.21`, `nginx:1.27.4-alpine`, `redis:7.4-alpine`, `ubuntu:24.04`, `node:22.14.0-alpine`, `busybox:1.37`) e eliminando totalmente `expectedExpression` e crases em `expectedOutput` (incompatíveis com o `girus-backend` oficial):
- **`girus/labs/docker-fundamentos/lab.yaml`**: eliminado falso positivo inicial na T1 (evidência de versão/redes em `/tmp/docker-fundamentos/`); `meu-nginx` mantido ativo até validação da T2 (limpeza movida para `tips[]` pós-validação); removidos passos interativos/bloqueantes (`logs -f`, shell interativo); corrigida T3 gravando ID de `busybox:1.37` antes de `docker rmi` e preservando `alpine:3.21` e `node:22.14.0-alpine` até a validação.
- **`girus/labs/docker-fundamentos-redes/lab.yaml`**: substituído `ip` (ausente em `linuxtips/girus-devops:0.1`) por `ifconfig docker0` e `docker run --rm --network host alpine:3.21 ip ...`; eliminado conflito de nome em `web1` com `docker rm -f web1` antes da recriação com `-p 8080:80`; reproduzido conflito real de porta 80 em `--network host` (`bind() to 0.0.0.0:80 failed (98: Address in use)`); corrigidas crases com comentários em T4 e validador de remoção de `minha-rede`; adicionado registro de evidência de DNS customizado e `SandboxKey`.
- **`girus/labs/docker-volumes/lab.yaml`**: eliminado falso positivo inicial da T1 mantendo `~/dados_host/arquivo_host.txt` modificado pelo container + evidência de leitura inicial (`/tmp/docker-volumes-leitura.txt`) até a validação; validado conteúdo completo na T2; corrigido `docker volume prune` na T3 para `docker volume prune -a -f` (comportamento real do Docker Engine 23+/28 para volumes nomeados não utilizados).
  - *Correção pós-Rodada 1 cega:* substituídas aspas duplas com `!` (`printf "Dados do Host!\n"`) por aspas simples (`printf 'Dados do Host!\n'`), eliminando *history expansion* do Bash interativo (`bash: !\n: event not found`), e substituídos múltiplos `~` na prosa por `&#126;` para evitar *strikethrough* do `marked()`.
- **`girus/labs/docker-compose/lab.yaml`**: adicionado comando copiável `printf` de linha única para criar `~/docker-compose.yaml` sem o campo obsoleto `version:`; adicionado teste `docker compose exec -T redis redis-cli ping`; removidas crases do `title` de tip; adicionada evidência de execução (`webapp=running`, `redis=running`) antes do `down --volumes` para impedir falso positivo inicial na T3.
  - *Correção pós-Rodada 1 cega:* substituídas aspas duplas com `!` (`printf "<h1>Bem-vindo ao Docker Compose!</h1>\n"`) por aspas simples (`printf '<h1>Bem-vindo ao Docker Compose!</h1>\n'`), eliminando `bash: !: event not found` no Bash interativo, e corrigidos múltiplos `~` na prosa com `&#126;`.

### 1.3 Agente 03 — CI e Observabilidade (+ Preservação de Terraform)
Eliminada 100% da dependência desnecessária de Docker-in-Docker (DinD) e de `inicia-docker` em CI e Observabilidade, adotando runtimes nativos oficiais versionados com `privileged: false`:
- **`girus/labs/iteam-ci-local/lab.yaml`**: migrado para `image: node:22.14.0-bookworm` (`privileged: false`), contendo `node v22.14.0`, `npm 10.9.2`, `git 2.39.5`, `bash` e utilitários padrão; passos simplificados sem Docker; pré-requisito explícito da T1 documentado na T2 e na `errorMessage` do validador.
- **`girus/labs/iteam-observabilidade/lab.yaml`**: migrado para `image: nginx:1.27.4` (`privileged: false`); Nginx local em `127.0.0.1:18080` com logs em `/tmp/iteam-obs/access.log` e `/tmp/iteam-obs/error.log`, métricas nativas em `/nginx_status` (`stub_status`) e `/proc/<pid>/status` (`VmRSS`), simulação real de indisponibilidade (`nginx -s stop` -> `Connection refused`), comprovação de reinício por troca real de PID (`pid-antes.txt` != PID ativo) e registro estruturado do incidente em `/tmp/iteam-obs/relatorio-incidente.txt`.
- **`girus/labs/iteam-terraform-local/lab.yaml`**: auditado e preservado integralmente sem alterações desnecessárias (já `privileged: false`, 3/3 `PASS`).

### 1.4 Agente 04 — Kubernetes Fundamentos e ITEAM (Isolamento Real)
- **`girus/labs/kubernetes-fundamentos/lab.yaml`** (novo patch oficial GPL-3.0 com `LICENSE` e cabeçalho `2026-12-08`, `privileged: false`) e **`girus/labs/iteam-kubernetes/lab.yaml`** (`privileged: false`, imagem fixada `nginx:1.27.4-alpine`):
  - Passo inicial explícito carrega `~/.kube/config` a partir do Secret `iteam-k8s-lab-kubeconfig` no namespace `lab-test-user` (única permissão da ServiceAccount do pod no host `kind-girus`).
  - Antes desse passo, `kubectl get nodes` no host `kind-girus` retorna `Forbidden` (isolamento real do host comprovado).
  - Após carregar o kubeconfig, todos os comandos e validadores operam exclusivamente no cluster isolado `kind-iteam-k8s-lab` (`node/iteam-k8s-lab-control-plane`, namespace `girus` `NotFound`).
  - Proveniência por sessão via label `girus-session=$(hostname)` + arquivos efêmeros no pod (`/tmp/k8s-fundamentos/`, `/tmp/iteam-k8s/`) + limpeza inicial idempotente (`kubectl delete namespace ... --ignore-not-found --wait=true`), eliminando vazamento de estado entre sessões.
  - Em `kubernetes-fundamentos`, adicionados comandos `printf` copiáveis para gravar `pod.yaml` e `deployment.yaml` e eliminado o placeholder literal `NODE_NAME`.

### 1.5 Agente 05 — Setup e Runtime (`setup.sh`, `GIRUS.md`, `girus/README.md`)
- **`setup.sh`**:
  - Importação e verificação dos **11 ConfigMaps** de laboratório na API (`127.0.0.1:8080`) e na interface web (`127.0.0.1:8000`).
  - **Recuperação automática pós `girus stop`**: detecta ausência de `deployment/girus-backend` ou `deployment/girus-frontend` em `kind-girus` (validando presença do namespace `girus` e de `girus-config`/`svc/girus-backend`) e reaplica os deployments oficiais preservando o contexto original do `kubectl`.
  - **Provisionamento do cluster Kubernetes isolado `iteam-k8s-lab`**: cria ou reutiliza cluster Kind dedicado com restauração garantida de `ORIG_CONTEXT` (inclusive via `trap EXIT`), configura kubeconfig interno apontando diretamente ao IPv4 interno do nó (`172.18.0.x:6443`, eliminando dependência de DNS externo), revoga `ClusterRoleBinding/lab-test-user-admin-access` no host e aplica `Role`/`RoleBinding` mínimo (`get` apenas no Secret `iteam-k8s-lab-kubeconfig`).
  - **Persistência de port-forwards**: `setsid` (fallback `nohup`) desacoplado da sessão pai, estritamente em `127.0.0.1`, preservando rejeição a `0.0.0.0`, proteção de processos de terceiros e limpeza em falha parcial. Corrigida também condição de corrida menor na leitura de `/proc/<pid>/cmdline`.
  - **Docker interno e CoreDNS WSL2**: fallback documentado com `sudo dockerd` (evitando a checagem falha `[ ! -w "/sys" ]` do `inicia-docker`), diagnóstico de `forward . /etc/resolv.conf` no WSL2 e suporte opcional validado por IP via `GIRUS_COREDNS_UPSTREAM`.
- **Evidência real em execução live do `./setup.sh`:**
  - Execução 1 (provisionamento de `iteam-k8s-lab`, revogação de `lab-test-user-admin-access`, importação dos 11 ConfigMaps, port-forwards persistentes pós-saída): **PASS** (`exit 0`, `127.0.0.1:8000` e `127.0.0.1:8080` em `LISTEN`, `{"status":"healthy"}`).
  - Execução 2 (reexecução idempotente): **PASS** (`exit 0`, reutilizou `kind-girus` e `kind-iteam-k8s-lab` sem recriar, renovou encaminhamentos).
  - Execução 3 (retomada após deleção real de `deployment/girus-backend` e `deployment/girus-frontend`, equivalente ao `girus stop`): **PASS** (`exit 0`, ambos os deployments recriados e `1/1 Running`, HTTP `200` com 11/11 laboratórios).

---

## 2. Matriz de Homologação Cega dos 11 Laboratórios (Chrome DevTools MCP)

Todos os 11 laboratórios foram executados em sessões limpas por revisores independentes (`blackbox-reviewer`, modelo `flash`), sem acesso ao código-fonte nem ao contexto da implementação, seguindo estritamente a interface em `http://127.0.0.1:8000`.

| # | Laboratório | Revisor (contexto isolado) | Negativos antes dos comandos | Tarefas aprovadas | Tela final | Somente com roteiro | Status final | Evidência (screenshot) |
|---:|---|---|---:|---:|:---:|:---:|:---:|---|
| 1 | `iteam-git` | Revisor 01 (`rev-01-git-linux`) | 2/2 rejeitados | 2/2 | Sim | Sim | **PASS** | `v1.2.2/iteam-git-final.png` |
| 2 | `linux-comandos-basicos` | Revisor 01 (`rev-01-git-linux`) | 4/4 rejeitados | 4/4 | Sim | Sim | **PASS** | `v1.2.2/linux-comandos-basicos-final.png` |
| 3 | `docker-fundamentos` | Revisor 02A (`rev-02a-docker-1`) | 3/3 rejeitados | 3/3 | Sim | Sim | **PASS** | `v1.2.2/docker-fundamentos-final.png` |
| 4 | `docker-fundamentos-redes` | Revisor 02A (`rev-02a-docker-1`) | 5/5 rejeitados | 5/5 | Sim | Sim | **PASS** | `v1.2.2/docker-fundamentos-redes-final.png` |
| 5 | `docker-volumes` | Revisor 02B-Reval (`rev-02b-reval`)* | 3/3 rejeitados | 3/3 | Sim | Sim | **PASS** | `v1.2.2/docker-volumes-reval-final.png` |
| 6 | `docker-compose` | Revisor 02B-Reval (`rev-02b-reval`)* | 3/3 rejeitados | 3/3 | Sim | Sim | **PASS** | `v1.2.2/docker-compose-reval-final.png` |
| 7 | `iteam-ci-local` | Revisor 03 (`rev-03-ci-tf`) | 2/2 rejeitados | 2/2 | Sim | Sim | **PASS** | `v1.2.2/iteam-ci-local-final.png` |
| 8 | `iteam-terraform-local` | Revisor 03 (`rev-03-ci-tf`) | 3/3 rejeitados | 3/3 | Sim | Sim | **PASS** | `v1.2.2/iteam-terraform-local-final.png` |
| 9 | `kubernetes-fundamentos` | Revisor 04 (`rev-04-k8s`) | 3/3 + 3/3 nova sessão | 3/3 | Sim | Sim | **PASS** | `v1.2.2/kubernetes-fundamentos-final.png` + `kubernetes-fundamentos-isolation-check.png` |
| 10 | `iteam-kubernetes` | Revisor 04 (`rev-04-k8s`) | 4/4 rejeitados | 4/4 | Sim | Sim | **PASS** | `v1.2.2/iteam-kubernetes-final.png` |
| 11 | `iteam-observabilidade` | Revisor 05 (`rev-05-obs`) | 2/2 rejeitados | 2/2 | Sim | Sim | **PASS** | `v1.2.2/iteam-observabilidade-final.png` |
| **Total** | **11/11 laboratórios** | **7 sessões cegas independentes** | **34/34 + 3/3 cross-session (0 falsos positivos)** | **34/34 (100%)** | **11/11** | **11/11 (100%)** | **11 PASS · 0 FAIL · 0 BLOCKED** | `/home/virgilio-borges/black-box-audit-evidence/v1.2.2/` |

*\*Nota de rastreabilidade:* Na Rodada 1, o Revisor 02B (`rev-02b-docker-2`) detectou falha real em `docker-volumes` (T1) e `docker-compose` (T1) causada por `!` dentro de aspas duplas disparando *history expansion* no Bash interativo (`docker-volumes-task1-failure.png`, `docker-compose-task1-failure.png`). Após a correção com aspas simples e adição da regra de lint em `scripts/validate_course.py`, o novo Revisor 02B-Reval (`rev-02b-reval`) executou ambos em sessões limpas com aprovação integral `3/3` e `3/3`.

### Comprovação de Isolamento Kubernetes (Revisor 04)
1. **Isolamento do host `kind-girus`**: Em sessão limpa de `kubernetes-fundamentos`, antes de carregar o kubeconfig do Secret, `kubectl get nodes` retornou:
   `Error from server (Forbidden): nodes is forbidden: User "system:serviceaccount:lab-test-user:default" cannot list resource "nodes" in API group "" at the cluster scope`.
2. **Identidade verificável do cluster isolado**: Em `kubernetes-fundamentos` e `iteam-kubernetes`:
   - `kubectl config current-context` -> `kind-iteam-k8s-lab`
   - `kubectl get nodes -o name` -> `node/iteam-k8s-lab-control-plane`
   - `kubectl get namespace girus || true` -> `Error from server (NotFound): namespaces "girus" not found`
3. **Isolamento entre sessões**: Imediatamente após concluir `kubernetes-fundamentos` (com `k8s-demo` ainda presente no cluster), o Revisor 04 abriu uma segunda sessão limpa (`lab-test-user-1796786243134-822`) e acionou `VERIFICAR` em T1, T2 e T3 antes de executar comandos: **todas as 3 validações foram rejeitadas**.

---

## 3. Avaliação Pedagógica por Laboratório (Perspectiva de Iniciante)

| Laboratório | Avaliação pedagógica consolidada pelos revisores cegos |
|---|---|
| `iteam-git` | Fluxo progressivo claro em repositório local descartável (`/tmp/iteam-git`), sem exigir credenciais. `--no-pager` e `-m` eliminaram travamentos em `less`/`vi`. Dicas de recuperação e limpeza pós-validação bem separadas. |
| `linux-comandos-basicos` | Progressão sólida (navegação -> manipulação -> processos -> permissões octais). Comandos idempotentes sem bloqueio em editores interativos; prática de processos e permissões agora verificada com fidelidade. |
| `docker-fundamentos` | Explica claramente arquitetura cliente-servidor, modo detached, ciclo de vida, tags fixadas vs `latest` e camadas. Manutenção de `meu-nginx` e `alpine:3.21`/`node:22.14.0-alpine` alinhada à validação, sem surpresas de remoção precoce. |
| `docker-fundamentos-redes` | Excelente encadeamento (bridge padrão sem DNS -> `host` com colisão real de porta 80 -> bridge customizada com DNS automático e múltiplas redes -> `veth`/`netns`/`iptables`). Explica proativamente o uso de `alpine:3.21 --network host` para `ip`. |
| `docker-volumes` | Distingue com clareza bind mounts e named volumes, comprova sincronização bidirecional (`Dados do Host!` -> `Modificado pelo container`) e explica a exigência de `docker volume prune -a -f` no Docker Engine atual. |
| `docker-compose` | Manifesto YAML gravável diretamente sem campo obsoleto `version:`, `docker compose config` sem avisos, validação HTTP + `redis-cli ping` (`PONG`) e ciclo completo `stop`/`start`/`down --volumes` com limpeza final. |
| `iteam-ci-local` | Eliminação do DinD tornou o roteiro muito mais simples e rápido para iniciantes (`node v22.14.0` nativo). Clona o starter, executa `npm ci`/`test`/`build`, injeta falha controlada com exit code `1` e restaura para verde `4/4`. |
| `iteam-terraform-local` | Ciclo completo sem conta cloud (`fmt`, `init`, `validate`, `plan -out`, `apply`, `state list`, `plan -detailed-exitcode`, `destroy`) com alertas de segurança claros contra commit de `terraform.tfstate`/`local.tfplan`. |
| `kubernetes-fundamentos` | Explica por que `~/.kube/config` inicia ausente e como verificar o cluster isolado antes de atuar. Manifestos `pod.yaml` e `deployment.yaml` graváveis por comando copiável e `kubectl exec` não bloqueante. |
| `iteam-kubernetes` | Roteiro robusto da Aula 07 cobrindo checagem de identidade antes de criar e antes de limpar, Deployment 2 réplicas, Service NodePort com `HTTP 200`, scaling `2->4`, self-healing comprovado por substituição de Pod e limpeza verificada (`NotFound`). |
| `iteam-observabilidade` | Eliminação do DinD tornou o laboratório imediato e confiável (`nginx/1.27.4` nativo). Distingue logs (eventos em `access.log`), métricas (`stub_status` + `VmRSS` em `/proc`) e traces (nota conceitual), com parada real (`Connection refused`), troca de PID (`33 -> 69`) e relatório estruturado em arquivo. |

---

## 4. Resultados dos Testes Automatizados

Executados integralmente sobre o estado final da branch `fix/7-remediacao-homologacao-girus-v1.2.2`:

| Suíte / Ferramenta | Comando | Resultado | Cobertura |
|---|---|---|---|
| Sintaxe shell `setup.sh` | `bash -n setup.sh` | **PASS** (`exit 0`) | Parsing completo de `setup.sh` |
| Validador curricular e lint Girus | `python3 scripts/validate_course.py` | **PASS** (`exit 0`) | 8 aulas/32h, rubrica 10,0, links locais, **11 ConfigMaps**, licença GPL-3.0 nos 6 patches oficiais, menor privilégio, contrato `LabWorkspace.tsx:renderStep`, `bash -n`, `sh -n`, ausência de `expectedExpression`/crases em `expectedOutput`, proteção contra `!` em aspas duplas (Bash interativo) e múltiplos `~` na prosa, `starter/` sem gabarito |
| Regressão dos validadores e walkthroughs | `python3 scripts/test_validators.py` | **PASS** (`13/13 OK`) | Testes positivos e negativos dos validadores e contrato `renderStep` nos 11 labs, incluindo zero falsos positivos em estado inicial limpo nos 4 labs Docker, Linux T3/T4, CI nativo, Observabilidade nativa e isolamento/sessão Kubernetes |
| Testes automatizados de `setup.sh` | `python3 scripts/test_setup.py` | **PASS** (`17/17 OK`) | Instalação nova (`--yes` e interativa `s`/`n`), preservação de contexto, recuperação pós `girus stop`, cluster isolado `iteam-k8s-lab` + RBAC mínimo, persistência de port-forwards pós-saída, `127.0.0.1` vs rejeição `0.0.0.0`, processos de terceiros, `GIRUS_COREDNS_UPSTREAM` e falhas de dependência |

---

## 5. Consumo de Quota e Telemetria de Execução do AGY

O binário `agy` não expõe contador numérico de quota ou faturamento em tempo de execução dentro da sessão do agente; portanto, registra-se abaixo a telemetria real verificável de orquestração e delegação:

- **Orquestrador:** 1 sessão principal (modelo selecionado pelo harness).
- **Subagentes independentes delegados:** **13 subagentes**, todos executados no modelo **`flash`**:
  - **Remediação paralela (5 agentes):** Agente 01 Git/Linux (26 eventos, 49 KiB), Agente 02 Docker (56 eventos, 111 KiB), Agente 03 CI/Obs/TF (32 eventos, 75 KiB), Agente 04 Kubernetes (27 eventos, 51 KiB), Agente 05 Setup/Runtime (77 eventos, 133 KiB).
  - **Atualização da suíte de testes (1 agente):** `scripts/test_validators.py` (32 eventos, 81 KiB).
  - **Homologação cega via Chrome DevTools MCP (7 agentes sequenciais):** Revisor 01 (284 eventos, 272 KiB), Revisor 02A (325 eventos, 387 KiB), Revisor 02B Rodada 1 (275 eventos, 242 KiB), Revisor 03 (225 eventos, 224 KiB), Revisor 04 (398 eventos, 412 KiB), Revisor 05 (145 eventos, 120 KiB), Revisor 02B-Reval Rodada 2 (292 eventos, 264 KiB).
- **Total de eventos em subagentes `flash`:** 2.194 eventos (~2,42 MiB de logs de transcrição).
- **Janela total de execução:** ~1h40 (`22:05` às `23:45` de `2026-12-08`, `America/Boa_Vista`).
- **Verificação da quota restante:** consultar o painel/CLI de conta do usuário no host, pois o harness não fornece leitura programática direta da cota remanescente.

---

## 6. Limitações Remanescentes (Não Bloqueantes / Fora do Escopo do Fork)

1. **Windows + WSL2 + Docker Desktop (pendente de homologação real):** Este ambiente de validação é Linux `x86_64` nativo. As correções voltadas ao WSL2 (eliminação de DinD em CI/Observabilidade, remoção da dependência de `inicia-docker` com fallback `sudo dockerd`, recuperação automática pós `girus stop`, `kubeconfig` isolado com IP direto e suporte a `GIRUS_COREDNS_UPSTREAM`) estão prontas nesta versão candidata, mas **não se declara compatibilidade homologada com Windows/WSL2** até execução real pelo responsável nesse ambiente.
2. **Comportamentos cosméticos fixos do frontend/backend oficial do Girus (`v0.6.1` / `latest`, mantidos sem fork):**
   - O painel lateral do laboratório exibe `Tempo estimado: 45 min` independentemente do campo `duration` do cartão no catálogo, e o contador da tela final conta elementos de `steps` (explicativos + comandos).
   - O cartão de catálogo categoriza templates sem prefixo `linux`/`kubernetes`/`terraform` sob o selo genérico `Docker` (observado em `iteam-ci-local` e `iteam-observabilidade`, apesar de ambos operarem 100% sem Docker).
   - Ao aprovar a última tarefa de um laboratório, a interface oficial transita imediatamente para a tela `Parabéns!`, ocultando o terminal (dicas de limpeza pós-validação da última tarefa tornam-se opcionais, pois o pod efêmero é destruído ao clicar em `SAIR`).
   - Em `kubernetes-fundamentos` T1, `kubectl version` exibe aviso informativo de *version skew* (`Client v1.30.9` vs `Server v1.32.2`) inerente à imagem oficial `linuxtips/girus-kind-single-node:0.1` sobre `kindest/node:v1.32.2`, sem impacto funcional.
   - Em alguns textos de passos dos laboratórios aprovados na primeira rodada, a referência textual ao botão aparece como `Validar Tarefa` enquanto o rótulo visual do botão no frontend oficial é `VERIFICAR` (não bloqueante; `docker-volumes` e `docker-compose` já alinhados para `VERIFICAR`).
3. **Arquitetura ARM64 (Apple Silicon):** As imagens `linuxtips/girus-devops:0.1` e `linuxtips/girus-kind-single-node:0.1` continuam publicadas upstream apenas para `linux/amd64` (aviso preservado no `setup.sh`); já `node:22.14.0-bookworm` e `nginx:1.27.4` possuem suporte multi-arch nativo.

---

## 7. Veredito Final

- **Linux `x86_64`:** **GO** — Todos os critérios de aceite cumpridos integralmente (`11/11` laboratórios concluídos, `34/34` tarefas obrigatórias executadas e aprovadas em auditoria cega via Chrome DevTools MCP, `0` falsos positivos, `0` intervenções externas ao roteiro, isolamento Kubernetes comprovado, `setup.sh` validado em instalação/reexecução/recuperação pós `girus stop` e suítes automatizadas `100%` aprovadas).
- **Windows/WSL2:** **CANDIDATO PRONTO PARA HOMOLOGAÇÃO FINAL** pelo responsável no host alvo antes da aula de `09/12/2026`.
