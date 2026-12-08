# Entrega — checklist

Envie o link do seu repositório e do GitHub Pages, conforme canal e prazo definidos em sala. Se não concluiu todos os marcos, informe quais faltam. Não apague a evidência das falhas.

- [ ] README com comandos para instalar, testar, buildar e executar, além das limitações.
- [ ] Histórico de commits e PRs com evidências dos marcos M1, M2, M3, M4, M5, M6, M7 e M8 (ou indicação dos incompletos).
- [ ] Script de Linux/Docker executável e resultado registrado.
- [ ] Compose com rede, volume, prova de persistência e limpeza.
- [ ] Dockerfile multi-stage, `.dockerignore`, build e HTTP 200.
- [ ] CI no PR: links de uma execução com falha e outra bem-sucedida; teste não removido.
- [ ] CD: execução bem-sucedida após merge; URL pública ou acessível ao avaliador, HTTP e conteúdo verificados.
- [ ] Terraform: arquivos `.tf`, `fmt`, `validate`, `plan`, `apply`, segundo plan sem mudanças e `destroy` (logs sanitizados, sem state ou binários).
- [ ] Kubernetes (`evidencias/M7.md`): evidências da prática no Girus (Deployment Nginx 2 réplicas, Service, HTTP 200, scaling 2→4, self-healing e limpeza) e análise de Pod, Deployment, Service e quando não utilizar Kubernetes.
- [ ] Runbook com sintoma, diagnóstico, hipótese, correção, validação e limitações de traces.
- [ ] Nenhum token, `.env`, `*.tfstate*`, `.terraform/`, `*.tfplan`, `node_modules/` ou `dist/` versionado.

Modelo de registro: [EVIDENCIA.md](modelos/EVIDENCIA.md). Não versionar screenshots com informações sensíveis. A avaliação é [RUBRICA.md](RUBRICA.md).
