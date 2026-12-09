#!/usr/bin/env bash
set -euo pipefail

# Instalador unificado, idempotente e não destrutivo do ambiente Girus
# Módulo 11 — DevOps e Cloud Computing (ITEAM)
# Referência de compatibilidade: Girus CLI v0.6.1 (sem atualização automática)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GIRUS_REF_VERSION="v0.6.1"
GIRUS_INSTALL_URL="${GIRUS_INSTALL_URL:-https://girus.linuxtips.io}"
GIRUS_CLUSTER_NAME="${GIRUS_CLUSTER_NAME:-girus}"
GIRUS_CONTEXT="kind-${GIRUS_CLUSTER_NAME}"
GIRUS_K8S_LAB_CLUSTER_NAME="${GIRUS_K8S_LAB_CLUSTER_NAME:-iteam-k8s-lab}"
GIRUS_K8S_LAB_CONTEXT="kind-${GIRUS_K8S_LAB_CLUSTER_NAME}"
GIRUS_NAMESPACE="girus"
GIRUS_BIND_ADDR="127.0.0.1"
GIRUS_API_URL="${GIRUS_API_URL:-http://${GIRUS_BIND_ADDR}:8080}"
GIRUS_UI_URL="${GIRUS_UI_URL:-http://${GIRUS_BIND_ADDR}:8000}"
GIRUS_HEALTH_RETRIES="${GIRUS_HEALTH_RETRIES:-15}"
GIRUS_HEALTH_INTERVAL="${GIRUS_HEALTH_INTERVAL:-1}"
GIRUS_COREDNS_UPSTREAM="${GIRUS_COREDNS_UPSTREAM:-}"
PROC_VERSION_FILE="${PROC_VERSION_FILE:-/proc/version}"

STATE_DIR="${HOME}/.girus"
BACKEND_PID_FILE="${STATE_DIR}/setup-pf-backend.pid"
FRONTEND_PID_FILE="${STATE_DIR}/setup-pf-frontend.pid"
BACKEND_LOG_FILE="${STATE_DIR}/setup-pf-backend.log"
FRONTEND_LOG_FILE="${STATE_DIR}/setup-pf-frontend.log"

AUTO_APPROVE=false
TMP_INSTALLER=""
TMP_LAB_KUBECONFIG=""
ORIG_CONTEXT=""
CLUSTER_CREATED=false
SETUP_SUCCEEDED=false
STARTED_PF_PIDS=()

LAB_FILES=(
  "girus/labs/iteam-git/lab.yaml"
  "girus/labs/linux-comandos-basicos/lab.yaml"
  "girus/labs/docker-fundamentos/lab.yaml"
  "girus/labs/docker-fundamentos-redes/lab.yaml"
  "girus/labs/docker-volumes/lab.yaml"
  "girus/labs/docker-compose/lab.yaml"
  "girus/labs/iteam-ci-local/lab.yaml"
  "girus/labs/iteam-terraform-local/lab.yaml"
  "girus/labs/kubernetes-fundamentos/lab.yaml"
  "girus/labs/iteam-kubernetes/lab.yaml"
  "girus/labs/iteam-observabilidade/lab.yaml"
)

LAB_CONFIGMAPS=(
  "iteam-git-lab"
  "linux-comandos-basicos-lab"
  "docker-fundamentos-lab"
  "docker-fundamentos-redes-lab"
  "docker-volumes-lab"
  "docker-compose-lab"
  "iteam-ci-local-lab"
  "iteam-terraform-local-lab"
  "kubernetes-fundamentos-lab"
  "iteam-kubernetes-lab"
  "iteam-observabilidade-lab"
)

LAB_IDS=(
  "iteam-git"
  "linux-comandos-basicos"
  "docker-fundamentos"
  "docker-fundamentos-redes"
  "docker-volumes"
  "docker-compose"
  "iteam-ci-local"
  "iteam-terraform-local"
  "kubernetes-fundamentos"
  "iteam-kubernetes"
  "iteam-observabilidade"
)

info() { printf '[INFO] %s\n' "$*"; }
ok()   { printf '[OK]   %s\n' "$*"; }
warn() { printf '[WARN] %s\n' "$*" >&2; }
err()  { printf '[ERRO] %s\n' "$*" >&2; }

restore_original_context() {
  if [ -n "$ORIG_CONTEXT" ] && command -v kubectl >/dev/null 2>&1; then
    local now_ctx=""
    now_ctx="$(kubectl config current-context 2>/dev/null || true)"
    if [ "$now_ctx" != "$ORIG_CONTEXT" ]; then
      if kubectl config use-context "$ORIG_CONTEXT" >/dev/null 2>&1; then
        ok "Contexto original do kubectl restaurado: '${ORIG_CONTEXT}'."
      else
        warn "Não foi possível restaurar automaticamente o contexto '${ORIG_CONTEXT}'. Execute: kubectl config use-context ${ORIG_CONTEXT}"
      fi
    fi
  fi
}

cleanup() {
  if [ -n "$TMP_INSTALLER" ] && [ -f "$TMP_INSTALLER" ]; then
    rm -f "$TMP_INSTALLER"
  fi
  if [ -n "$TMP_LAB_KUBECONFIG" ] && [ -f "$TMP_LAB_KUBECONFIG" ]; then
    rm -f "$TMP_LAB_KUBECONFIG"
  fi
  if [ "$CLUSTER_CREATED" = true ]; then
    restore_original_context
  fi
  if [ "$SETUP_SUCCEEDED" != true ] && [ "${#STARTED_PF_PIDS[@]}" -gt 0 ]; then
    local entry pf_pid pf_file
    for entry in "${STARTED_PF_PIDS[@]}"; do
      pf_pid="${entry%%:*}"
      pf_file="${entry#*:}"
      if [ -n "$pf_pid" ] && kill -0 "$pf_pid" 2>/dev/null; then
        kill "$pf_pid" 2>/dev/null || true
      fi
      if [ -n "$pf_file" ]; then
        rm -f "$pf_file"
      fi
    done
  fi
}
trap cleanup EXIT

usage() {
  cat <<EOF
Uso: ./setup.sh [opções]

Prepara o ambiente local do Girus para o Módulo 11 (DevOps e Cloud Computing)
de forma idempotente e não destrutiva, sem alterar clusters externos.
Referência de compatibilidade: Girus CLI ${GIRUS_REF_VERSION}.

Opções:
  -y, --yes    Autoriza baixar e executar o instalador oficial do Girus sem prompt do setup.sh
               (apenas quando o Girus ainda não estiver instalado; o instalador oficial upstream
               requer terminal interativo e sudo na primeira instalação).
  -h, --help   Exibe esta ajuda e encerra.
EOF
}

parse_args() {
  while [ "$#" -gt 0 ]; do
    case "$1" in
      -y|--yes)
        AUTO_APPROVE=true
        ;;
      -h|--help)
        usage
        exit 0
        ;;
      *)
        err "Opção desconhecida: $1"
        usage >&2
        exit 2
        ;;
    esac
    shift
  done
}

is_wsl2() {
  [ -r "$PROC_VERSION_FILE" ] && grep -qi microsoft "$PROC_VERSION_FILE" 2>/dev/null
}

validate_coredns_upstream() {
  local raw="$1"
  local normalized=""
  local token
  local count=0
  for token in $raw; do
    if printf '%s' "$token" | grep -Eq '^([0-9]{1,3}\.){3}[0-9]{1,3}$'; then
      local o1 o2 o3 o4
      IFS='.' read -r o1 o2 o3 o4 <<EOF
$token
EOF
      if [ "$o1" -gt 255 ] || [ "$o2" -gt 255 ] || [ "$o3" -gt 255 ] || [ "$o4" -gt 255 ]; then
        err "Endereço IPv4 inválido em GIRUS_COREDNS_UPSTREAM: '${token}'."
        exit 1
      fi
    elif printf '%s' "$token" | grep -Eq '^[0-9A-Fa-f]{0,4}(:[0-9A-Fa-f]{0,4}){2,7}$'; then
      :
    else
      err "Valor inválido em GIRUS_COREDNS_UPSTREAM ('${token}'). Informe apenas IPs IPv4/IPv6 separados por espaço (ex.: '1.1.1.1 8.8.8.8')."
      exit 1
    fi
    normalized="${normalized:+${normalized} }${token}"
    count=$((count + 1))
  done
  if [ "$count" -eq 0 ]; then
    err "GIRUS_COREDNS_UPSTREAM não pode estar vazio ou conter apenas espaços."
    exit 1
  fi
  GIRUS_COREDNS_UPSTREAM="$normalized"
}

check_os_and_arch() {
  local os arch is_wsl=false
  os="$(uname -s)"
  arch="$(uname -m)"

  case "$os" in
    Linux)
      if is_wsl2; then
        is_wsl=true
        info "Sistema detectado: Linux (WSL2) / Arquitetura: ${arch}"
      else
        info "Sistema detectado: Linux / Arquitetura: ${arch}"
      fi
      ;;
    Darwin)
      info "Sistema detectado: macOS / Arquitetura: ${arch}"
      ;;
    *)
      err "Sistema operacional não suportado diretamente (${os})."
      err "No Windows, execute este script dentro do WSL2 com integração do Docker habilitada."
      exit 1
      ;;
  esac

  case "$arch" in
    x86_64|amd64)
      ok "Arquitetura ${arch} compatível nativamente com as imagens do Girus."
      ;;
    arm64|aarch64)
      warn "Arquitetura ${arch} detectada: as imagens linuxtips/girus-devops:0.1 e linuxtips/girus-kind-single-node:0.1"
      warn "estão publicadas apenas para linux/amd64. Garanta emulação Rosetta/QEMU ativa ou use uma máquina x86_64."
      ;;
    *)
      warn "Arquitetura incomum detectada (${arch}); compatibilidade com imagens linux/amd64 não garantida."
      ;;
  esac

  if command -v df >/dev/null 2>&1; then
    local avail_kb avail_gb
    avail_kb="$(df -Pk "$SCRIPT_DIR" 2>/dev/null | awk 'NR==2 {print $4}' || true)"
    if [ -n "${avail_kb:-}" ] && [ "$avail_kb" -gt 0 ] 2>/dev/null; then
      avail_gb=$((avail_kb / 1024 / 1024))
      if [ "$avail_gb" -lt 15 ]; then
        warn "Espaço livre em disco baixo (${avail_gb} GiB). Recomendado >= 15 GiB para imagens Docker/Kind."
      else
        info "Espaço livre em disco verificado: ~${avail_gb} GiB."
      fi
    fi
  fi

  if [ "$is_wsl" = true ]; then
    info "Certifique-se de que a integração do Docker Desktop com esta distro WSL2 está ativa."
  fi
}

require_cmd() {
  local cmd="$1"
  local hint="$2"
  if ! command -v "$cmd" >/dev/null 2>&1; then
    err "Dependência obrigatória ausente: '${cmd}'."
    err "${hint}"
    exit 1
  fi
}

check_base_prerequisites() {
  info "Verificando pré-requisitos básicos..."
  require_cmd git "Instale o Git antes de continuar (https://git-scm.com/downloads)."
  require_cmd curl "Instale o curl antes de continuar."
  require_cmd docker "Instale o Docker Engine ou Docker Desktop antes de continuar (https://docs.docker.com/get-docker/)."

  if ! docker info >/dev/null 2>&1; then
    err "O Docker está instalado, mas o daemon não está acessível."
    err "Inicie o serviço Docker (Linux: 'sudo systemctl start docker' e 'sudo usermod -aG docker \$USER'; macOS/WSL2: inicie o Docker Desktop)."
    exit 1
  fi
  ok "Pré-requisitos básicos validados (git, curl e Docker em execução)."
}

ensure_girus_installed() {
  if command -v girus >/dev/null 2>&1; then
    local ver
    ver="$(girus version 2>/dev/null | head -n 1 || echo 'versão detectada')"
    ok "Instalação existente do Girus encontrada (${ver})."
    info "Referência de compatibilidade do módulo: Girus CLI ${GIRUS_REF_VERSION} (instalações existentes não são atualizadas automaticamente)."
  else
    info "Girus CLI não encontrado neste ambiente (referência de compatibilidade: ${GIRUS_REF_VERSION})."
    info "Instalador oficial: ${GIRUS_INSTALL_URL}"

    if [ "$AUTO_APPROVE" = true ]; then
      info "Instalação do Girus CLI autorizada via flag --yes."
      if [ ! -t 0 ]; then
        warn "Terminal não interativo detectado: o instalador oficial upstream (${GIRUS_INSTALL_URL}) requer terminal interativo (seleção de idioma) e sudo na primeira instalação."
      fi
    else
      if [ ! -t 0 ]; then
        err "Autorização necessária para baixar e executar ${GIRUS_INSTALL_URL}."
        err "Execute em terminal interativo (ou informe '--yes' se estiver usando um instalador não interativo)."
        exit 1
      fi
      printf 'Deseja baixar e executar o instalador oficial do Girus (%s)? [s/N]: ' "$GIRUS_INSTALL_URL"
      local answer=""
      read -r answer || answer=""
      case "$answer" in
        s|S|sim|SIM|y|Y|yes|YES)
          ;;
        *)
          err "Instalação do Girus não autorizada pelo usuário. Nenhuma alteração foi feita."
          exit 1
          ;;
      esac
    fi

    TMP_INSTALLER="$(mktemp "${TMPDIR:-/tmp}/girus-install.XXXXXX.sh")"
    info "Baixando instalador oficial para arquivo temporário..."
    if ! curl -fsSL "$GIRUS_INSTALL_URL" -o "$TMP_INSTALLER" || [ ! -s "$TMP_INSTALLER" ]; then
      err "Falha ao baixar o instalador oficial de ${GIRUS_INSTALL_URL}."
      exit 1
    fi

    info "Executando instalador oficial do Girus..."
    if ! bash "$TMP_INSTALLER"; then
      err "Falha ao executar o instalador oficial do Girus (${GIRUS_INSTALL_URL})."
      err "Na primeira instalação, execute './setup.sh' em um terminal interativo com permissão para sudo."
      exit 1
    fi

    if ! command -v girus >/dev/null 2>&1; then
      err "O instalador foi concluído, mas o comando 'girus' não está disponível no PATH."
      err "Verifique seu PATH (ex.: /usr/local/bin) e execute './setup.sh' novamente."
      exit 1
    fi
    ok "Girus CLI instalado com sucesso (referência de compatibilidade: ${GIRUS_REF_VERSION})."
  fi

  require_cmd kind "O comando 'kind' não foi encontrado no PATH. Instale o Kind ou conclua a instalação oficial do Girus."
  require_cmd kubectl "O comando 'kubectl' não foi encontrado no PATH. Instale o kubectl ou conclua a instalação oficial do Girus."
  ok "Ferramentas de cluster disponíveis (girus, kind, kubectl)."
}

ensure_girus_cluster() {
  local clusters=""
  if ! clusters="$(kind get clusters 2>&1)"; then
    err "Falha ao consultar clusters Kind existentes: ${clusters}"
    exit 1
  fi

  ORIG_CONTEXT="$(kubectl config current-context 2>/dev/null || true)"
  if [ -n "$ORIG_CONTEXT" ] && [ "$ORIG_CONTEXT" != "$GIRUS_CONTEXT" ]; then
    info "Contexto atual do kubectl ('${ORIG_CONTEXT}') será preservado."
  fi

  if printf '%s\n' "$clusters" | grep -qx "$GIRUS_CLUSTER_NAME"; then
    ok "Cluster Kind local '${GIRUS_CLUSTER_NAME}' já existe. Reutilizando sem recriar ou apagar dados."
  else
    info "Cluster local '${GIRUS_CLUSTER_NAME}' não encontrado. Criando cluster dedicado do Girus (--skip-port-forward)..."
    CLUSTER_CREATED=true
    if ! girus create cluster --skip-browser --skip-port-forward; then
      err "Falha ao criar o cluster Girus com 'girus create cluster --skip-browser --skip-port-forward'."
      exit 1
    fi
    restore_original_context
    ok "Cluster Girus '${GIRUS_CLUSTER_NAME}' criado (port-forward será configurado em ${GIRUS_BIND_ADDR})."
  fi

  # Validação estrita de isolamento: todas as operações usam exclusivamente --context kind-girus
  local contexts=""
  if ! contexts="$(kubectl config get-contexts -o name 2>&1)"; then
    err "Falha ao listar contextos do kubectl: ${contexts}"
    exit 1
  fi

  if ! printf '%s\n' "$contexts" | grep -qx "$GIRUS_CONTEXT"; then
    err "Contexto esperado '${GIRUS_CONTEXT}' não encontrado no kubeconfig."
    err "Abortando para evitar atuação acidental em clusters externos."
    exit 1
  fi

  if ! kubectl --context "$GIRUS_CONTEXT" get namespace "$GIRUS_NAMESPACE" >/dev/null 2>&1; then
    err "O cluster '${GIRUS_CONTEXT}' não possui o namespace '${GIRUS_NAMESPACE}'."
    err "Abortando para não modificar um cluster Kind que não pertence ao Girus."
    exit 1
  fi

  local has_backend=true
  local has_frontend=true
  if ! kubectl --context "$GIRUS_CONTEXT" get deployment girus-backend -n "$GIRUS_NAMESPACE" >/dev/null 2>&1; then
    has_backend=false
  fi
  if ! kubectl --context "$GIRUS_CONTEXT" get deployment girus-frontend -n "$GIRUS_NAMESPACE" >/dev/null 2>&1; then
    has_frontend=false
  fi

  if [ "$has_backend" = false ] || [ "$has_frontend" = false ]; then
    if ! kubectl --context "$GIRUS_CONTEXT" get service girus-backend -n "$GIRUS_NAMESPACE" >/dev/null 2>&1 \
      && ! kubectl --context "$GIRUS_CONTEXT" get configmap girus-config -n "$GIRUS_NAMESPACE" >/dev/null 2>&1; then
      err "Deployments do Girus ausentes e recursos base (service/girus-backend ou configmap/girus-config) não encontrados em '${GIRUS_CONTEXT}' (namespace '${GIRUS_NAMESPACE}')."
      err "Verifique o estado do cluster com 'girus status' antes de tentar novamente."
      exit 1
    fi

    info "Deployments do Girus ausentes (cenário pós 'girus stop'). Recuperando deployments oficiais no contexto '${GIRUS_CONTEXT}'..."
    if ! kubectl --context "$GIRUS_CONTEXT" apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: girus-backend
  namespace: girus
spec:
  replicas: 1
  selector:
    matchLabels:
      app: girus-backend
  template:
    metadata:
      labels:
        app: girus-backend
    spec:
      serviceAccountName: girus-sa
      containers:
        - name: backend
          image: linuxtips/girus-backend:latest
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 8080
          env:
            - name: PORT
              value: "8080"
            - name: GIN_MODE
              value: "release"
            - name: LAB_DEFAULT_IMAGE
              valueFrom:
                configMapKeyRef:
                  name: girus-config
                  key: lab.defaultImage
                  optional: true
          volumeMounts:
            - name: config-volume
              mountPath: /app/config
      volumes:
        - name: config-volume
          configMap:
            name: girus-config
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: girus-frontend
  namespace: girus
spec:
  replicas: 1
  selector:
    matchLabels:
      app: girus-frontend
  template:
    metadata:
      labels:
        app: girus-frontend
    spec:
      containers:
        - name: frontend
          image: linuxtips/girus-frontend:latest
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 80
          volumeMounts:
            - name: nginx-config
              mountPath: /etc/nginx/conf.d
      volumes:
        - name: nginx-config
          configMap:
            name: nginx-config
EOF
    then
      err "Falha ao recuperar os deployments oficiais do Girus no contexto '${GIRUS_CONTEXT}'."
      exit 1
    fi
  fi

  if ! kubectl --context "$GIRUS_CONTEXT" rollout status deployment/girus-frontend -n "$GIRUS_NAMESPACE" --timeout=90s; then
    err "Timeout ou falha aguardando rollout de deployment/girus-frontend."
    err "Inspecione com: kubectl --context ${GIRUS_CONTEXT} get pods -n ${GIRUS_NAMESPACE}"
    exit 1
  fi

  ok "Cluster dedicado do Girus verificado com segurança (contexto '${GIRUS_CONTEXT}')."
}

ensure_isolated_k8s_lab_cluster() {
  local clusters=""
  if ! clusters="$(kind get clusters 2>&1)"; then
    err "Falha ao consultar clusters Kind existentes: ${clusters}"
    exit 1
  fi

  if [ -z "$ORIG_CONTEXT" ]; then
    ORIG_CONTEXT="$(kubectl config current-context 2>/dev/null || true)"
  fi

  if printf '%s\n' "$clusters" | grep -qx "$GIRUS_K8S_LAB_CLUSTER_NAME"; then
    ok "Cluster Kind isolado '${GIRUS_K8S_LAB_CLUSTER_NAME}' já existe. Reutilizando sem recriar ou apagar dados."
  else
    info "Criando cluster Kind isolado para laboratórios Kubernetes ('${GIRUS_K8S_LAB_CLUSTER_NAME}')..."
    CLUSTER_CREATED=true
    if ! kind create cluster --name "$GIRUS_K8S_LAB_CLUSTER_NAME"; then
      err "Falha ao criar o cluster isolado '${GIRUS_K8S_LAB_CLUSTER_NAME}'."
      exit 1
    fi
    restore_original_context
    ok "Cluster isolado '${GIRUS_K8S_LAB_CLUSTER_NAME}' criado."
  fi

  local contexts=""
  if ! contexts="$(kubectl config get-contexts -o name 2>&1)"; then
    err "Falha ao listar contextos do kubectl: ${contexts}"
    exit 1
  fi

  if ! printf '%s\n' "$contexts" | grep -qx "$GIRUS_K8S_LAB_CONTEXT"; then
    err "Contexto esperado '${GIRUS_K8S_LAB_CONTEXT}' não encontrado no kubeconfig."
    exit 1
  fi

  if kubectl --context "$GIRUS_K8S_LAB_CONTEXT" get namespace "$GIRUS_NAMESPACE" >/dev/null 2>&1; then
    err "O cluster '${GIRUS_K8S_LAB_CONTEXT}' possui o namespace '${GIRUS_NAMESPACE}' e não pode ser usado como cluster isolado de exercícios."
    exit 1
  fi

  info "Aguardando nó de '${GIRUS_K8S_LAB_CONTEXT}' ficar Ready..."
  if ! kubectl --context "$GIRUS_K8S_LAB_CONTEXT" wait --for=condition=Ready node --all --timeout=120s; then
    err "Nó do cluster isolado '${GIRUS_K8S_LAB_CONTEXT}' não ficou Ready no tempo limite."
    exit 1
  fi

  TMP_LAB_KUBECONFIG="$(mktemp "${TMPDIR:-/tmp}/iteam-k8s-lab-kubeconfig.XXXXXX")"
  if ! kind get kubeconfig --name "$GIRUS_K8S_LAB_CLUSTER_NAME" --internal > "$TMP_LAB_KUBECONFIG" || [ ! -s "$TMP_LAB_KUBECONFIG" ]; then
    err "Falha ao exportar kubeconfig interno de '${GIRUS_K8S_LAB_CLUSTER_NAME}'."
    exit 1
  fi

  local lab_node_ip=""
  lab_node_ip="$(kubectl --context "$GIRUS_K8S_LAB_CONTEXT" get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}' 2>/dev/null || true)"
  if printf '%s' "$lab_node_ip" | grep -Eq '^([0-9]{1,3}\.){3}[0-9]{1,3}$'; then
    if grep -Eq 'server:[[:space:]]*https://[^:]+:6443' "$TMP_LAB_KUBECONFIG"; then
      local tmp_rewritten=""
      tmp_rewritten="$(mktemp "${TMPDIR:-/tmp}/iteam-k8s-lab-kubeconfig-ip.XXXXXX")"
      sed -E "s|(server:[[:space:]]*)https://[^:]+:6443|\1https://${lab_node_ip}:6443|" "$TMP_LAB_KUBECONFIG" > "$tmp_rewritten"
      cp "$tmp_rewritten" "$TMP_LAB_KUBECONFIG"
      rm -f "$tmp_rewritten"
      info "Kubeconfig interno de '${GIRUS_K8S_LAB_CLUSTER_NAME}' configurado com IP direto (${lab_node_ip}:6443)."
    fi
  fi

  if ! kubectl --context "$GIRUS_CONTEXT" create namespace lab-test-user --dry-run=client -o yaml \
    | kubectl --context "$GIRUS_CONTEXT" apply -f -; then
    err "Falha ao garantir o namespace 'lab-test-user' em '${GIRUS_CONTEXT}'."
    exit 1
  fi

  if kubectl --context "$GIRUS_CONTEXT" get clusterrolebinding lab-test-user-admin-access >/dev/null 2>&1; then
    if ! kubectl --context "$GIRUS_CONTEXT" delete clusterrolebinding lab-test-user-admin-access --ignore-not-found; then
      err "Falha ao revogar ClusterRoleBinding 'lab-test-user-admin-access' em '${GIRUS_CONTEXT}'."
      exit 1
    fi
    ok "Privilégio host 'cluster-admin' (lab-test-user-admin-access) revogado de 'lab-test-user'."
  fi

  if ! kubectl --context "$GIRUS_CONTEXT" create secret generic iteam-k8s-lab-kubeconfig \
    -n lab-test-user --from-file=config="$TMP_LAB_KUBECONFIG" --dry-run=client -o yaml \
    | kubectl --context "$GIRUS_CONTEXT" apply -f -; then
    err "Falha ao gravar Secret 'iteam-k8s-lab-kubeconfig' no namespace 'lab-test-user'."
    exit 1
  fi
  rm -f "$TMP_LAB_KUBECONFIG"
  TMP_LAB_KUBECONFIG=""

  if ! kubectl --context "$GIRUS_CONTEXT" apply -f - <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: iteam-k8s-lab-kubeconfig-reader
  namespace: lab-test-user
rules:
  - apiGroups: [""]
    resources: ["secrets"]
    resourceNames: ["iteam-k8s-lab-kubeconfig"]
    verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: iteam-k8s-lab-kubeconfig-reader
  namespace: lab-test-user
subjects:
  - kind: ServiceAccount
    name: default
    namespace: lab-test-user
roleRef:
  kind: Role
  name: iteam-k8s-lab-kubeconfig-reader
  apiGroup: rbac.authorization.k8s.io
EOF
  then
    err "Falha ao aplicar Role/RoleBinding de menor privilégio em 'lab-test-user'."
    exit 1
  fi

  ok "Cluster Kubernetes isolado '${GIRUS_K8S_LAB_CLUSTER_NAME}' e RBAC de menor privilégio configurados."
}

check_coredns_wsl2() {
  if ! is_wsl2 && [ -z "$GIRUS_COREDNS_UPSTREAM" ]; then
    return 0
  fi

  if [ -n "$GIRUS_COREDNS_UPSTREAM" ]; then
    validate_coredns_upstream "$GIRUS_COREDNS_UPSTREAM"
  fi

  local ctx
  for ctx in "$GIRUS_CONTEXT" "$GIRUS_K8S_LAB_CONTEXT"; do
    local corefile=""
    corefile="$(kubectl --context "$ctx" get configmap coredns -n kube-system -o jsonpath='{.data.Corefile}' 2>/dev/null || true)"
    if [ -z "$corefile" ]; then
      continue
    fi

    if printf '%s\n' "$corefile" | grep -Eq 'forward[[:space:]]+\.[[:space:]]+/etc/resolv\.conf'; then
      if [ -n "$GIRUS_COREDNS_UPSTREAM" ]; then
        info "Atualizando CoreDNS em '${ctx}' para usar upstream '${GIRUS_COREDNS_UPSTREAM}'..."
        local patched_cm=""
        patched_cm="$(kubectl --context "$ctx" get configmap coredns -n kube-system -o yaml | sed -E "s|(forward[[:space:]]+\.[[:space:]]+)/etc/resolv\.conf|\1${GIRUS_COREDNS_UPSTREAM}|g")"
        if ! printf '%s\n' "$patched_cm" | kubectl --context "$ctx" apply -f -; then
          err "Falha ao aplicar ConfigMap coredns atualizado em '${ctx}'."
          exit 1
        fi
        if ! kubectl --context "$ctx" rollout restart deployment/coredns -n kube-system \
          || ! kubectl --context "$ctx" rollout status deployment/coredns -n kube-system --timeout=90s; then
          err "Falha ao reiniciar CoreDNS em '${ctx}'."
          exit 1
        fi
        ok "CoreDNS em '${ctx}' atualizado para upstream '${GIRUS_COREDNS_UPSTREAM}'."
      else
        warn "WSL2 detectado: CoreDNS em '${ctx}' utiliza 'forward . /etc/resolv.conf', sujeito a timeouts de DNS no Docker Desktop."
        info "Se ocorrerem falhas/timeouts de DNS dentro dos pods, execute: GIRUS_COREDNS_UPSTREAM=\"1.1.1.1 8.8.8.8\" ./setup.sh"
      fi
    elif [ -n "$GIRUS_COREDNS_UPSTREAM" ]; then
      info "CoreDNS em '${ctx}' já não aponta para '/etc/resolv.conf'; mantendo configuração existente."
    fi
  done
}

import_module_labs() {
  info "Validando presença dos ${#LAB_FILES[@]} manifests de laboratório do módulo..."
  local rel full
  for rel in "${LAB_FILES[@]}"; do
    full="${SCRIPT_DIR}/${rel}"
    if [ ! -f "$full" ]; then
      err "Manifesto obrigatório ausente: ${rel}"
      exit 1
    fi
  done

  info "Importando os ${#LAB_FILES[@]} ConfigMaps no contexto '${GIRUS_CONTEXT}' (idempotente)..."
  for rel in "${LAB_FILES[@]}"; do
    full="${SCRIPT_DIR}/${rel}"
    if ! kubectl --context "$GIRUS_CONTEXT" apply -f "$full"; then
      err "Falha ao aplicar o manifesto ${rel} em '${GIRUS_CONTEXT}'."
      exit 1
    fi
  done

  info "Reiniciando deployment/girus-backend para carregar os templates atualizados..."
  if ! kubectl --context "$GIRUS_CONTEXT" rollout restart deployment/girus-backend -n "$GIRUS_NAMESPACE"; then
    err "Falha ao reiniciar deployment/girus-backend no contexto '${GIRUS_CONTEXT}'."
    exit 1
  fi

  if ! kubectl --context "$GIRUS_CONTEXT" rollout status deployment/girus-backend -n "$GIRUS_NAMESPACE" --timeout=90s; then
    err "Timeout ou falha aguardando rollout de deployment/girus-backend."
    err "Inspecione com: kubectl --context ${GIRUS_CONTEXT} get pods -n ${GIRUS_NAMESPACE}"
    exit 1
  fi

  ok "ConfigMaps aplicados e backend reiniciado com sucesso."
}

is_managed_port_forward_pid() {
  local pid="$1"
  local expected_svc="$2"
  case "$pid" in
    ''|*[!0-9]*) return 1 ;;
  esac
  if ! kill -0 "$pid" 2>/dev/null; then
    return 1
  fi
  local cmdline=""
  if [ -r "/proc/${pid}/cmdline" ]; then
    cmdline="$({ tr '\0' ' ' < "/proc/${pid}/cmdline"; } 2>/dev/null || true)"
  elif command -v ps >/dev/null 2>&1; then
    cmdline="$(ps -ww -p "$pid" -o args= 2>/dev/null || ps -p "$pid" -o args= 2>/dev/null || true)"
  fi
  printf '%s\n' "$cmdline" | grep -Eq '(^|[ /])kubectl([[:space:]]|$)' \
    && printf '%s\n' "$cmdline" | grep -Fq -- "--context ${GIRUS_CONTEXT}" \
    && printf '%s\n' "$cmdline" | grep -Fq "port-forward" \
    && printf '%s\n' "$cmdline" | grep -Fq -- "-n ${GIRUS_NAMESPACE}" \
    && printf '%s\n' "$cmdline" | grep -Fq -- "--address ${GIRUS_BIND_ADDR}" \
    && printf '%s\n' "$cmdline" | grep -Fq "svc/${expected_svc}"
}

stop_managed_port_forward() {
  local pid_file="$1"
  local expected_svc="$2"
  if [ ! -f "$pid_file" ]; then
    return 0
  fi
  local pid=""
  pid="$(tr -d ' \r\n' < "$pid_file" 2>/dev/null || true)"
  if is_managed_port_forward_pid "$pid" "$expected_svc"; then
    kill "$pid" 2>/dev/null || true
    local waited=0
    while kill -0 "$pid" 2>/dev/null && [ "$waited" -lt 30 ]; do
      sleep 0.1
      waited=$((waited + 1))
    done
    info "Encaminhamento gerenciado anterior de ${expected_svc} (PID ${pid}) encerrado para renovação."
  fi
  rm -f "$pid_file"
}

check_wildcard_exposure() {
  local port="$1"
  local exposed=false

  if command -v ss >/dev/null 2>&1; then
    if ss -tln 2>/dev/null | awk '$1 == "LISTEN" {print $4}' | grep -Eq "^(0\.0\.0\.0|\*|\[::\]|::):${port}$"; then
      exposed=true
    fi
  elif command -v lsof >/dev/null 2>&1; then
    if lsof -nP -iTCP:"${port}" -sTCP:LISTEN 2>/dev/null | grep -Eq "(\*|0\.0\.0\.0|\[::\]):${port}"; then
      exposed=true
    fi
  elif [ -r /proc/net/tcp ]; then
    local hex_port=""
    hex_port="$(printf '%04X' "$port")"
    if awk -v p="$hex_port" 'NR>1 && $4 == "0A" && $2 == ("00000000:" p) { found=1 } END { exit !found }' /proc/net/tcp 2>/dev/null; then
      exposed=true
    fi
  fi

  if [ "$exposed" = true ]; then
    err "Detectado processo escutando em 0.0.0.0:${port} (ou [::]:${port}), expondo a porta além de ${GIRUS_BIND_ADDR}."
    err "O setup.sh não encerra processos de terceiros nem aceita exposição em 0.0.0.0."
    err "Encerre o encaminhamento/processo externo na porta ${port} e execute './setup.sh' novamente."
    exit 1
  fi
}

json_has_lab_id() {
  local payload="$1"
  local lab_id="$2"
  if command -v python3 >/dev/null 2>&1; then
    printf '%s' "$payload" | python3 -c '
import json, sys
target = sys.argv[1]
try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(1)
templates = data.get("templates") if isinstance(data, dict) else None
if not isinstance(templates, list):
    sys.exit(1)
sys.exit(0 if any(isinstance(t, dict) and t.get("name") == target for t in templates) else 1)
' "$lab_id"
  else
    printf '%s\n' "$payload" | grep -Eq "\"name\"[[:space:]]*:[[:space:]]*\"${lab_id}\""
  fi
}

is_girus_api_ready() {
  local body=""
  curl -fsS --max-time 2 "${GIRUS_API_URL}/api/v1/health" >/dev/null 2>&1 || return 1
  body="$(curl -fsS --max-time 2 "${GIRUS_API_URL}/api/v1/templates" 2>/dev/null)" || return 1
  printf '%s' "$body" | grep -Fq '"templates"'
}

is_girus_frontend_ready() {
  local body=""
  curl -fsS --max-time 2 "${GIRUS_UI_URL}/" >/dev/null 2>&1 || return 1
  curl -fsS --max-time 2 "${GIRUS_UI_URL}/api/v1/health" >/dev/null 2>&1 || return 1
  body="$(curl -fsS --max-time 2 "${GIRUS_UI_URL}/api/v1/templates" 2>/dev/null)" || return 1
  printf '%s' "$body" | grep -Fq '"templates"'
}

start_local_port_forward() {
  local svc="$1"
  local port_map="$2"
  local pid_file="$3"
  local log_file="$4"
  mkdir -p "$STATE_DIR"
  if command -v setsid >/dev/null 2>&1; then
    setsid kubectl --context "$GIRUS_CONTEXT" port-forward -n "$GIRUS_NAMESPACE" \
      --address "$GIRUS_BIND_ADDR" "svc/${svc}" "$port_map" \
      >"$log_file" 2>&1 </dev/null &
  else
    nohup kubectl --context "$GIRUS_CONTEXT" port-forward -n "$GIRUS_NAMESPACE" \
      --address "$GIRUS_BIND_ADDR" "svc/${svc}" "$port_map" \
      >"$log_file" 2>&1 </dev/null &
  fi
  local pf_pid=$!
  printf '%s\n' "$pf_pid" > "$pid_file"
  STARTED_PF_PIDS+=("${pf_pid}:${pid_file}")
  sleep 0.1
  if ! kill -0 "$pf_pid" 2>/dev/null; then
    local pf_rc=0
    wait "$pf_pid" || pf_rc=$?
    if [ "$pf_rc" -ne 0 ]; then
      rm -f "$pid_file"
      err "Falha ao iniciar encaminhamento local para svc/${svc} (${port_map}) em ${GIRUS_BIND_ADDR} (código ${pf_rc})."
      err "Verifique se a porta está ocupada e consulte o log em: ${log_file}"
      return 1
    fi
  fi
  info "Encaminhamento local iniciado em ${GIRUS_BIND_ADDR} para svc/${svc} (${port_map}, PID ${pf_pid})."
}

ensure_local_access() {
  info "Configurando/restaurando acesso local restrito a ${GIRUS_BIND_ADDR} (sem encerrar processos de terceiros)..."

  # Após o restart do backend, renova apenas o port-forward gerenciado pelo próprio setup.sh
  stop_managed_port_forward "$BACKEND_PID_FILE" "girus-backend"
  check_wildcard_exposure 8080
  if is_girus_api_ready; then
    ok "API local do Girus já acessível em ${GIRUS_API_URL}."
  else
    start_local_port_forward "girus-backend" "8080:8080" "$BACKEND_PID_FILE" "$BACKEND_LOG_FILE" || exit 1
  fi

  check_wildcard_exposure 8000
  if is_girus_frontend_ready; then
    ok "Interface web local do Girus já acessível em ${GIRUS_UI_URL}."
  else
    stop_managed_port_forward "$FRONTEND_PID_FILE" "girus-frontend"
    start_local_port_forward "girus-frontend" "8000:80" "$FRONTEND_PID_FILE" "$FRONTEND_LOG_FILE" || exit 1
  fi
}

wait_for_check() {
  local check_fn="$1"
  local url="$2"
  local label="$3"
  local attempt=1
  while [ "$attempt" -le "$GIRUS_HEALTH_RETRIES" ]; do
    if "$check_fn"; then
      ok "${label} acessível e validada em ${url}."
      return 0
    fi
    if [ "$attempt" -lt "$GIRUS_HEALTH_RETRIES" ] && [ "$GIRUS_HEALTH_INTERVAL" != "0" ]; then
      sleep "$GIRUS_HEALTH_INTERVAL"
    fi
    attempt=$((attempt + 1))
  done
  err "${label} não respondeu como instância válida do Girus em ${url} após ${GIRUS_HEALTH_RETRIES} tentativa(s)."
  return 1
}

verify_labs_and_endpoints() {
  info "Verificando disponibilidade dos laboratórios, API e interface web..."

  local cm_list=""
  if ! cm_list="$(kubectl --context "$GIRUS_CONTEXT" get configmap -n "$GIRUS_NAMESPACE" -l app=girus-lab-template -o jsonpath='{.items[*].metadata.name}')"; then
    err "Falha ao listar ConfigMaps de templates no namespace '${GIRUS_NAMESPACE}'."
    exit 1
  fi

  local missing_cm=()
  local cm
  for cm in "${LAB_CONFIGMAPS[@]}"; do
    if ! printf ' %s \n' "$cm_list" | grep -q " ${cm} "; then
      missing_cm+=("$cm")
    fi
  done

  if [ "${#missing_cm[@]}" -gt 0 ]; then
    err "ConfigMaps esperados não encontrados em '${GIRUS_NAMESPACE}': ${missing_cm[*]}"
    exit 1
  fi
  ok "Todos os ${#LAB_CONFIGMAPS[@]} ConfigMaps do módulo estão presentes no namespace '${GIRUS_NAMESPACE}'."

  if ! wait_for_check is_girus_api_ready "${GIRUS_API_URL}/api/v1/health" "API do Girus"; then
    err "Consulte o log do encaminhamento do backend em: ${BACKEND_LOG_FILE}"
    exit 1
  fi

  local templates_json=""
  if ! templates_json="$(curl -fsS --max-time 5 "${GIRUS_API_URL}/api/v1/templates")"; then
    err "Falha ao consultar os laboratórios carregados em ${GIRUS_API_URL}/api/v1/templates."
    exit 1
  fi

  local missing_ids=()
  local lab_id
  for lab_id in "${LAB_IDS[@]}"; do
    if ! json_has_lab_id "$templates_json" "$lab_id"; then
      missing_ids+=("$lab_id")
    fi
  done

  if [ "${#missing_ids[@]}" -gt 0 ]; then
    err "Os seguintes laboratórios não foram carregados pela API do Girus: ${missing_ids[*]}"
    err "Verifique os logs com: kubectl --context ${GIRUS_CONTEXT} logs -n ${GIRUS_NAMESPACE} deploy/girus-backend"
    exit 1
  fi
  ok "Todos os ${#LAB_IDS[@]} laboratórios confirmados na API (${GIRUS_API_URL}/api/v1/templates): ${LAB_IDS[*]}."

  if ! wait_for_check is_girus_frontend_ready "$GIRUS_UI_URL" "Interface web do Girus"; then
    err "Consulte o log do encaminhamento do frontend em: ${FRONTEND_LOG_FILE}"
    exit 1
  fi

  local ui_templates_json=""
  if ! ui_templates_json="$(curl -fsS --max-time 5 "${GIRUS_UI_URL}/api/v1/templates")"; then
    err "Interface web em ${GIRUS_UI_URL} não encaminhou /api/v1/templates ao backend do Girus."
    exit 1
  fi

  local missing_ui_ids=()
  for lab_id in "${LAB_IDS[@]}"; do
    if ! json_has_lab_id "$ui_templates_json" "$lab_id"; then
      missing_ui_ids+=("$lab_id")
    fi
  done

  if [ "${#missing_ui_ids[@]}" -gt 0 ]; then
    err "Os seguintes laboratórios não foram expostos pela interface web (${GIRUS_UI_URL}/api/v1/templates): ${missing_ui_ids[*]}"
    exit 1
  fi
  ok "Interface web (${GIRUS_UI_URL}) confirmada encaminhando /api/v1/templates com os ${#LAB_IDS[@]} laboratórios."
  SETUP_SUCCEEDED=true
}

print_final_summary() {
  printf '\n============================================================\n'
  ok "Ambiente Girus do Módulo 11 preparado e verificado com sucesso!"
  printf '============================================================\n'
  ok "Interface web (local): ${GIRUS_UI_URL}"
  ok "API backend (local):   ${GIRUS_API_URL}/api/v1/health"

  cat <<EOF

Referência de compatibilidade: Girus CLI ${GIRUS_REF_VERSION}

Laboratórios do módulo prontos no catálogo (${#LAB_IDS[@]}):
  - Aula 01: iteam-git
  - Aula 02: linux-comandos-basicos (patch) + docker-fundamentos (patch)
  - Aula 03: docker-fundamentos-redes (patch) + docker-volumes (patch) + docker-compose (patch)
  - Aula 04/05: iteam-ci-local
  - Aula 06: iteam-terraform-local
  - Aula 07: kubernetes-fundamentos (patch) + iteam-kubernetes
  - Aula 08: iteam-observabilidade

Cluster Kubernetes isolado para exercícios (Aula 07):
  - Cluster/contexto: ${GIRUS_K8S_LAB_CLUSTER_NAME} (${GIRUS_K8S_LAB_CONTEXT})
  - Kubeconfig injetado via Secret 'iteam-k8s-lab-kubeconfig' (menor privilégio em 'lab-test-user')

Lembrete importante:
  - Os pods do Girus são efêmeros: faça git push do seu progresso antes de encerrar cada sessão.
  - Caso reinicie a máquina ou os encaminhamentos locais caiam, reexecute ./setup.sh para restaurar tudo.
  - Para conferir o estado do ambiente: girus status
EOF
}

main() {
  parse_args "$@"
  if [ -n "$GIRUS_COREDNS_UPSTREAM" ]; then
    validate_coredns_upstream "$GIRUS_COREDNS_UPSTREAM"
  fi
  check_os_and_arch
  check_base_prerequisites
  ensure_girus_installed
  ensure_girus_cluster
  ensure_isolated_k8s_lab_cluster
  check_coredns_wsl2
  import_module_labs
  ensure_local_access
  verify_labs_and_endpoints
  print_final_summary
}

main "$@"
