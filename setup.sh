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
GIRUS_NAMESPACE="girus"
GIRUS_BIND_ADDR="127.0.0.1"
GIRUS_API_URL="${GIRUS_API_URL:-http://${GIRUS_BIND_ADDR}:8080}"
GIRUS_UI_URL="${GIRUS_UI_URL:-http://${GIRUS_BIND_ADDR}:8000}"
GIRUS_HEALTH_RETRIES="${GIRUS_HEALTH_RETRIES:-15}"
GIRUS_HEALTH_INTERVAL="${GIRUS_HEALTH_INTERVAL:-1}"

STATE_DIR="${HOME}/.girus"
BACKEND_PID_FILE="${STATE_DIR}/setup-pf-backend.pid"
FRONTEND_PID_FILE="${STATE_DIR}/setup-pf-frontend.pid"
BACKEND_LOG_FILE="${STATE_DIR}/setup-pf-backend.log"
FRONTEND_LOG_FILE="${STATE_DIR}/setup-pf-frontend.log"

AUTO_APPROVE=false
TMP_INSTALLER=""
ORIG_CONTEXT=""
CLUSTER_CREATED=false

LAB_FILES=(
  "girus/labs/iteam-git/lab.yaml"
  "girus/labs/linux-comandos-basicos/lab.yaml"
  "girus/labs/iteam-ci-local/lab.yaml"
  "girus/labs/iteam-terraform-local/lab.yaml"
  "girus/labs/iteam-kubernetes/lab.yaml"
  "girus/labs/iteam-observabilidade/lab.yaml"
)

LAB_CONFIGMAPS=(
  "iteam-git-lab"
  "linux-comandos-basicos-lab"
  "iteam-ci-local-lab"
  "iteam-terraform-local-lab"
  "iteam-kubernetes-lab"
  "iteam-observabilidade-lab"
)

LAB_IDS=(
  "iteam-git"
  "linux-comandos-basicos"
  "iteam-ci-local"
  "iteam-terraform-local"
  "iteam-kubernetes"
  "iteam-observabilidade"
)

info() { printf '[INFO] %s\n' "$*"; }
ok()   { printf '[OK]   %s\n' "$*"; }
warn() { printf '[WARN] %s\n' "$*" >&2; }
err()  { printf '[ERRO] %s\n' "$*" >&2; }

restore_original_context() {
  if [ -n "$ORIG_CONTEXT" ] && [ "$ORIG_CONTEXT" != "$GIRUS_CONTEXT" ] && command -v kubectl >/dev/null 2>&1; then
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
  if [ "$CLUSTER_CREATED" = true ]; then
    restore_original_context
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
  -y, --yes    Autoriza baixar e executar o instalador oficial do Girus sem prompt interativo
               (apenas quando o Girus ainda não estiver instalado).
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

check_os_and_arch() {
  local os arch is_wsl=false
  os="$(uname -s)"
  arch="$(uname -m)"

  case "$os" in
    Linux)
      if [ -r /proc/version ] && grep -qi microsoft /proc/version 2>/dev/null; then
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
    avail_kb="$(df -Pk "$SCRIPT_DIR" 2>/dev/null | awk 'NR==2 {print $4}')"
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
    else
      if [ ! -t 0 ]; then
        err "Autorização necessária para baixar e executar ${GIRUS_INSTALL_URL}."
        err "Execute em terminal interativo ou informe '--yes' para autorizar explicitamente."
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
    bash "$TMP_INSTALLER"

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

  if ! kubectl --context "$GIRUS_CONTEXT" get deployment girus-backend -n "$GIRUS_NAMESPACE" >/dev/null 2>&1; then
    err "Deployment 'girus-backend' não encontrado em '${GIRUS_CONTEXT}' (namespace '${GIRUS_NAMESPACE}')."
    err "Verifique o estado do cluster com 'girus status' antes de tentar novamente."
    exit 1
  fi

  ok "Cluster dedicado do Girus verificado com segurança (contexto '${GIRUS_CONTEXT}')."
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
    cmdline="$(tr '\0' ' ' < "/proc/${pid}/cmdline" 2>/dev/null || true)"
  elif command -v ps >/dev/null 2>&1; then
    cmdline="$(ps -p "$pid" -o args= 2>/dev/null || true)"
  fi
  printf '%s\n' "$cmdline" | grep -q "port-forward" && printf '%s\n' "$cmdline" | grep -q "$expected_svc"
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
    info "Encaminhamento gerenciado anterior de ${expected_svc} (PID ${pid}) encerrado para renovação."
  fi
  rm -f "$pid_file"
}

start_local_port_forward() {
  local svc="$1"
  local port_map="$2"
  local pid_file="$3"
  local log_file="$4"
  mkdir -p "$STATE_DIR"
  nohup kubectl --context "$GIRUS_CONTEXT" port-forward -n "$GIRUS_NAMESPACE" \
    --address "$GIRUS_BIND_ADDR" "svc/${svc}" "$port_map" \
    >"$log_file" 2>&1 </dev/null &
  local pf_pid=$!
  printf '%s\n' "$pf_pid" > "$pid_file"
  info "Encaminhamento local iniciado em ${GIRUS_BIND_ADDR} para svc/${svc} (${port_map}, PID ${pf_pid})."
}

ensure_local_access() {
  info "Configurando/restaurando acesso local restrito a ${GIRUS_BIND_ADDR} (sem encerrar processos de terceiros)..."

  # Após o restart do backend, renova apenas o port-forward gerenciado pelo próprio setup.sh
  stop_managed_port_forward "$BACKEND_PID_FILE" "girus-backend"
  if curl -fsS --max-time 2 "${GIRUS_API_URL}/api/v1/health" >/dev/null 2>&1; then
    ok "API local já acessível em ${GIRUS_API_URL}."
  else
    start_local_port_forward "girus-backend" "8080:8080" "$BACKEND_PID_FILE" "$BACKEND_LOG_FILE"
  fi

  if curl -fsS --max-time 2 "$GIRUS_UI_URL" >/dev/null 2>&1; then
    ok "Interface web local já acessível em ${GIRUS_UI_URL}."
  else
    stop_managed_port_forward "$FRONTEND_PID_FILE" "girus-frontend"
    start_local_port_forward "girus-frontend" "8000:80" "$FRONTEND_PID_FILE" "$FRONTEND_LOG_FILE"
  fi
}

wait_for_http() {
  local url="$1"
  local label="$2"
  local attempt=1
  while [ "$attempt" -le "$GIRUS_HEALTH_RETRIES" ]; do
    if curl -fsS --max-time 2 "$url" >/dev/null 2>&1; then
      ok "${label} acessível em ${url}."
      return 0
    fi
    if [ "$attempt" -lt "$GIRUS_HEALTH_RETRIES" ] && [ "$GIRUS_HEALTH_INTERVAL" != "0" ]; then
      sleep "$GIRUS_HEALTH_INTERVAL"
    fi
    attempt=$((attempt + 1))
  done
  err "${label} não respondeu em ${url} após ${GIRUS_HEALTH_RETRIES} tentativa(s)."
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

  if ! wait_for_http "${GIRUS_API_URL}/api/v1/health" "API do Girus"; then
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
    if ! printf '%s\n' "$templates_json" | grep -q "\"${lab_id}\""; then
      missing_ids+=("$lab_id")
    fi
  done

  if [ "${#missing_ids[@]}" -gt 0 ]; then
    err "Os seguintes laboratórios não foram carregados pela API do Girus: ${missing_ids[*]}"
    err "Verifique os logs com: kubectl --context ${GIRUS_CONTEXT} logs -n ${GIRUS_NAMESPACE} deploy/girus-backend"
    exit 1
  fi
  ok "Todos os ${#LAB_IDS[@]} laboratórios confirmados na API (${GIRUS_API_URL}/api/v1/templates): ${LAB_IDS[*]}."

  if ! wait_for_http "$GIRUS_UI_URL" "Interface web do Girus"; then
    err "Consulte o log do encaminhamento do frontend em: ${FRONTEND_LOG_FILE}"
    exit 1
  fi
}

print_final_summary() {
  printf '\n============================================================\n'
  ok "Ambiente Girus do Módulo 11 preparado e verificado com sucesso!"
  printf '============================================================\n'
  ok "Interface web (local): ${GIRUS_UI_URL}"
  ok "API backend (local):   ${GIRUS_API_URL}/api/v1/health"

  cat <<EOF

Referência de compatibilidade: Girus CLI ${GIRUS_REF_VERSION}

Laboratórios do módulo prontos no catálogo:
  - Aula 01: iteam-git
  - Aula 02: linux-comandos-basicos (patch) + docker-fundamentos
  - Aula 03: docker-fundamentos-redes + docker-volumes + docker-compose
  - Aula 04/05: iteam-ci-local
  - Aula 06: iteam-terraform-local
  - Aula 07: kubernetes-fundamentos + iteam-kubernetes
  - Aula 08: iteam-observabilidade

Lembrete importante:
  - Os pods do Girus são efêmeros: faça git push do seu progresso antes de encerrar cada sessão.
  - Para conferir o estado do ambiente: girus status
EOF
}

main() {
  parse_args "$@"
  check_os_and_arch
  check_base_prerequisites
  ensure_girus_installed
  ensure_girus_cluster
  import_module_labs
  ensure_local_access
  verify_labs_and_endpoints
  print_final_summary
}

main "$@"
