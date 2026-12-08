# Checklist Enxuto de Homologação Pré-Aula (Professor)

Data: ___ | Girus CLI (`girus version`): ___ | SO/Arch: ___ | Docker: ___ | Kind: ___ | kubectl: ___

> **Status inicial obrigatório:** todos os itens abaixo permanecem **`BLOCKED`** até execução real em máquina com Girus, Docker, Kind e `kubectl` instalados. A validação estática (`scripts/validate_course.py`) e a regressão dos validadores (`scripts/test_validators.py`) **não** aprovam esta tabela.

| # | Item de Homologação Funcional | Aula(s) | Status | Evidência / Observação |
|---:|---|---|---|---|
| 1 | Cluster `girus create cluster`, `girus status`, `kubectl get pods -n girus` e UI `http://localhost:8000` | Todas | `BLOCKED` | |
| 2 | Instalação dos 6 manifests (`for f in girus/labs/*/lab.yaml; do girus create lab -f "$f"; done`) + `girus list labs` | Todas | `BLOCKED` | |
| 3 | `iteam-git`: validação negativa → positiva em T1 (commit em `main`) e T2 (`merge --no-ff`) | 01 | `BLOCKED` | |
| 4 | `linux-comandos-basicos` (patch carregando na UI) + `docker-fundamentos` (Nginx + `curl`) | 02 | `BLOCKED` | |
| 5 | `docker-fundamentos-redes`, `docker-volumes`, `docker-compose` + persistência Redis AOF após `down`/`up -d` | 03 | `BLOCKED` | |
| 6 | `iteam-ci-local`: `docker info \|\| inicia-docker`, bind mount `-v /tmp/iteam-ci:/app` com `node:22-alpine`, T2 falha controlada → recuperação | 04/05 | `BLOCKED` | |
| 7 | `iteam-terraform-local` (`privileged: false`): `terraform version` >= 1.4, `fmt`/`init`/`validate`/`plan`/`apply`/no-op/`destroy` (T3 falha antes de destroy e passa após) | 06 | `BLOCKED` | |
| 8 | `kubernetes-fundamentos` + `iteam-kubernetes`: identificação do cluster interno (`kind-*`, nó único, sem ns `girus`), Deployment Nginx 2 réplicas, Service NodePort + HTTP 200, scaling 2→4, self-healing (`delete pod` + novo Pod), limpeza `NotFound` | 07 | `BLOCKED` | |
| 9 | `iteam-observabilidade`: T1 (HTTP 200/404 + `docker stats`), T2 falha antes de `docker stop` e passa após `stop`/`start` + HTTP 200 | 08 | `BLOCKED` | |
| 10 | Egress GitHub de dentro do pod (`git clone`, `curl -fL` Pages), fluxo seguro de push e runs reais de Actions/Pages | 01/04/05 | `BLOCKED` | |

## Critério Go / No-Go para a turma
- **GO:** itens 1–10 marcados como `PASS` com evidências reais registradas acima.
- **NO-GO / BLOCKED:** qualquer item falhando (`FAIL`) ou ainda não executado em runtime (`BLOCKED`).
