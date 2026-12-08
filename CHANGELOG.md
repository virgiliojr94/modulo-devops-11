# Changelog

## 1.1.0 — 2026-12-08
- Remediação completa da integração Girus conforme estratégia `REUSE → PATCH → EXTEND → CREATE` (`GIRUS_AUDIT.md`, Issue #1).
- Documentação corrigida (`GIRUS.md`, `girus/README.md`, `FONTES.md`, `PROFESSOR.md`): removido link quebrado `linuxtips/girus` (404), substituídos comandos incompatíveis (`girus repo add .../index.yaml` e `girus lab install`) por `girus create cluster` / `girus list labs` / `girus create lab -f`, padronizados IDs oficiais com hífen e documentado reinício obrigatório do `girus-backend` ao aplicar `ConfigMap`s manualmente.
- Aplicado patch mínimo de 1 linha em `girus/labs/linux-comandos-basicos/lab.yaml` (aspas em `'dorme'`) com conformidade GPL-3.0 (aviso de modificação/data e cópia integral da licença em `girus/labs/linux-comandos-basicos/LICENSE`) e procedimento de desinstalação preservando o laboratório oficial (`girus/labs/iteam-*/lab.yaml`).
- Corrigidos os quatro laboratórios próprios (`iteam-git`, `iteam-ci-local`, `iteam-terraform-local`, `iteam-observabilidade`): captura real de códigos de saída, eliminação de falsos positivos em `iteam-ci-local` (T2), `iteam-observabilidade` (T2) e `iteam-terraform-local` (T3), remoção de arquivo residual (`state-list.txt`) e ajuste de menor privilégio (`privileged: false` em `iteam-terraform-local`).
- Implementado `girus/labs/iteam-kubernetes/lab.yaml` como extensão mínima do laboratório oficial para a Aula 07 definitiva, exigindo identificação do cluster Kubernetes interno (`kind-*`, nó único `control-plane`, ausência do namespace `girus`) antes de criar ou excluir recursos e validando Deployment Nginx (2 réplicas), Service, acesso HTTP 200, transições de scaling (2→4) e self-healing (`kubectl delete pod` + novo Pod), e limpeza do namespace.
- Trilha atualizada para **32h** propostas (Aula 07 definitiva alinhada à apresentação: 70 min teoria, 10 min preparação e 160 min prática) mantendo rubrica total de **10,0 pontos** e `starter/` sem gabaritos.
- Atualizado `scripts/validate_course.py` (6 manifests, 32h, rubrica 10,0) e adicionada suíte de regressão `scripts/test_validators.py` (testes positivos e negativos dos validadores).
- Checklist de homologação pré-aula enxugado em `modelos/SMOKE-TEST.md`; homologação funcional em runtime mantida explicitamente como **`BLOCKED`** até execução real em máquina com Girus instalado.

## 1.0.0 — 2026-12-08
- Trilha curricular de oito aulas; roteiro teórico da Aula 07 conforme resumo do professor, slides em preparação.
- Atividade independente, starter, rubrica, modelos de evidência e guia de entrega.
- Integração com catálogo oficial do Girus e laboratórios próprios em ConfigMaps.
- Validação local da estrutura e do starter; homologação do Girus e GitHub Actions/Pages pendente.
