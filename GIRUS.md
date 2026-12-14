# Ambiente de laboratório — Girus

Documentação oficial ativa: [portal](https://girus.io/), [CLI e plataforma](https://github.com/badtuxx/girus-cli), [catálogo padrão (`girus-labs`)](https://github.com/badtuxx/girus-labs).

## Como usar os passos de um lab
Execute cada comando em um mesmo terminal, um por vez. Confira a saída, explique o que mudou e só avance após entender. Os passos de apoio técnico não são conteúdo a decorar. Veja [PADRAO-PEDAGOGICO.md](PADRAO-PEDAGOGICO.md).

## Preparação no host
**Alunos Windows:** abra Docker Desktop, execute `wsl --list --verbose` no PowerShell e entre no Ubuntu com `wsl -d Ubuntu` (ajuste o nome à listagem). Se Ubuntu não existir, o responsável pela máquina pode instalar com `wsl --install -d Ubuntu` em PowerShell administrador, reiniciar se necessário e habilitar a integração da distro no Docker Desktop (Settings → Resources → WSL Integration). Não use docker-desktop como terminal de trabalho. Se aparecer bash com CRLF, confirme que está no Ubuntu e execute `bash -n setup.sh` após normalizar o arquivo com `sed -i 's/\\r$//' setup.sh` no clone do curso. Veja [ENTREGA.md](ENTREGA.md) para criar e manter o projeto separado no WSL.

Docker funcional, Linux/macOS ou Windows com WSL2 e integração do Docker. O portal recomenda pelo menos 4 GB de RAM e 5 GB de disco; reserve espaço adicional (recomendado >= 15 GB livres) para imagens de laboratório e camadas Docker-in-Docker. Use ambiente dedicado, nunca servidores ou clusters compartilhados de produção.

> **Caminho rápido recomendado (alunos):** execute `./setup.sh` na raiz do repositório (veja [setup.sh](setup.sh), referência de compatibilidade **Girus CLI `v0.6.1`**, sem atualizar automaticamente instalações existentes). O script verifica SO, arquitetura e pré-requisitos, solicita autorização antes de instalar o Girus quando ausente, cria (`--skip-port-forward`) ou reutiliza o cluster dedicado `kind-girus` (recuperando automaticamente os deployments oficiais após `girus stop`), provisiona o cluster Kubernetes isolado `kind-iteam-k8s-lab` com RBAC de menor privilégio (revogando `lab-test-user-admin-access` do host), preserva o contexto original do `kubectl`, importa os 11 `ConfigMap`s do módulo, inicia encaminhamentos locais persistentes em `127.0.0.1` (`8000` e `8080`) sem encerrar processos de terceiros e valida efetivamente a API, a interface web e os 11 laboratórios antes de declarar conclusão.

> **Windows / WSL2 (não certificado):** em ambientes WSL2 com Docker Desktop, o CoreDNS dos clusters Kind usando `forward . /etc/resolv.conf` pode sofrer timeouts de DNS dentro dos pods. O `setup.sh` diagnostica esse cenário e permite configurar um upstream explícito via `GIRUS_COREDNS_UPSTREAM="1.1.1.1 8.8.8.8" ./setup.sh`. A compatibilidade com Windows/WSL2 permanece **não certificada** até homologação dedicada em runtime.

> **Atenção à arquitetura:** as imagens de laboratório `linuxtips/girus-devops:0.1`, `linuxtips/girus-kind-single-node:0.1` e `linuxtips/girus-localstack:0.1` estão publicadas apenas para `linux/amd64`. Em máquinas Apple Silicon (ARM64), valide previamente a emulação ou utilize máquinas `x86_64` do laboratório. Os runtimes nativos `node:22.14.0-bookworm` e `nginx:1.27.4` executam com `privileged: false`.

Para instalação manual passo a passo pela documentação oficial, confira sempre o script antes da execução:

```bash
curl -fsSL https://girus.linuxtips.io -o girus-install.sh
less girus-install.sh
# Execute apenas depois de conferir o arquivo:
bash girus-install.sh
girus create cluster
girus list labs
```

O comando `girus create cluster` já aplica automaticamente os 26 templates PT-BR embutidos no binário do CLI (IDs com hífen) e inicia o port-forward para a interface web (`http://localhost:8000`). Caso precise instalar ou reinstalar um laboratório do catálogo oficial (`badtuxx/girus-labs`) ou um manifesto local, utilize `girus create lab`:

```bash
# Instalar laboratório oficial do catálogo padrão por ID (com hífen):
girus create lab docker-fundamentos

# Instalar laboratório local ou patch a partir de ConfigMap:
girus create lab -f girus/labs/iteam-git/lab.yaml
```

> **Não use** `girus repo add girus-cli https://raw.githubusercontent.com/badtuxx/girus-cli/main/index.yaml` nem `girus lab install`: na CLI `v0.6.1`, o repositório padrão já aponta para `badtuxx/girus-labs`, `repo add` concatena `/index.yaml` à URL e `girus lab install` apenas baixa o arquivo para o cache local sem aplicar o `ConfigMap` no cluster.

## Laboratórios por aula (estratégia PATCH / EXTEND / CREATE — 11 manifests locais)

| Aula | Laboratório(s) no Girus | Estratégia |
|---|---|---|
| 01 | `iteam-git` | `CREATE` (lab próprio, `linuxtips/girus-devops:0.1`, `privileged: false`) |
| 02 | `linux-comandos-basicos` + `docker-fundamentos` | `PATCH` + `PATCH` (GPL-3.0, fallback `sudo dockerd`) |
| 03 | `docker-fundamentos-redes`, `docker-volumes`, `docker-compose` | `PATCH` + `PATCH` + `PATCH` (GPL-3.0, fallback `sudo dockerd`) |
| 04 | `iteam-ci-local` + GitHub Actions (externo) | `CREATE` (runtime nativo `node:22.14.0-bookworm`, `privileged: false`) |
| 05 | `iteam-ci-local` (reuso para build) + GitHub Pages (externo) | `CREATE` (reuso) |
| 06 | `iteam-terraform-local` (`terraform-fundamentos` LocalStack opcional) | `CREATE` (`linuxtips/girus-devops:0.1`, `privileged: false`) |
| 07 | `kubernetes-fundamentos` + `iteam-kubernetes` | `PATCH` (GPL-3.0) + `EXTEND` (`linuxtips/girus-kind-single-node:0.1`, `privileged: false`, alvo `iteam-k8s-lab`) |
| 08 | `iteam-observabilidade` (`linux-monitoramento-sistema` apoio opcional) | `CREATE` (runtime nativo `nginx:1.27.4`, `privileged: false`) |

Os IDs oficiais acima foram verificados no catálogo embutido de `badtuxx/girus-cli v0.6.1` e em `badtuxx/girus-labs`. Todos os seis laboratórios oficiais corrigidos (`linux-comandos-basicos`, `docker-fundamentos`, `docker-fundamentos-redes`, `docker-volumes`, `docker-compose` e `kubernetes-fundamentos`) mantêm conformidade integral com a **GNU GPL-3.0** (`LICENSE` + aviso de modificação com data `2026-12-08`), e os detalhes completos dos 11 manifests estão em [girus/README.md](girus/README.md). A homologação Linux x86_64 da v1.2.2 registrou 11/11 laboratórios e 34/34 tarefas aprovados em [FINAL_VALIDATION_v1.2.2.md](FINAL_VALIDATION_v1.2.2.md); não equivale a homologação integral do Windows/WSL2.

## Durante a aula
Use o terminal do laboratório. Antes de clonar, verifique `git --version`; nos laboratórios Docker privilegiados (`docker-*`), valide `docker info || (sudo dockerd >/tmp/dockerd.log 2>&1 & sleep 3 && docker info)` — **não use `inicia-docker`** quando `/sys` estiver montado em modo somente leitura; para CI local (`iteam-ci-local`), `node` e `npm` já estão disponíveis nativamente na imagem `node:22.14.0-bookworm`; para Terraform, `terraform version`; para Kubernetes (`kubernetes-fundamentos` e `iteam-kubernetes`), obtenha o kubeconfig isolado do cluster `iteam-k8s-lab` via Secret `iteam-k8s-lab-kubeconfig` conforme orientado nos roteiros do lab; para Observabilidade (`iteam-observabilidade`), o runtime `nginx:1.27.4` executa nativamente sem privilégios extras. Não confunda `localhost` do laboratório com o do host: prefira `curl` dentro do lab.

O fluxo padrão do aluno é manter o projeto e a autenticação no Ubuntu/WSL, fora dos pods efêmeros. Copie comandos e saídas reais do Girus para evidencias/ no seu projeto antes da última validação. Não grave tokens no Git, URLs ou logs, nem copie kubeconfig. Consulte [ENTREGA.md](ENTREGA.md).

## Encerramento e solução de problemas
- Recuperação após `girus stop` ou queda dos encaminhamentos: reexecute `./setup.sh`. O script recria os deployments oficiais (`girus-backend` e `girus-frontend`) mantendo o cluster `kind-girus` e os `ConfigMap`s, garante o cluster isolado `kind-iteam-k8s-lab` e restaura os port-forwards persistentes em `127.0.0.1`.
- Falha de cluster: `girus status`, `kind get clusters`, `kubectl --context kind-girus get pods -n girus`, `kubectl --context kind-girus get services -n girus` e `kubectl --context kind-iteam-k8s-lab get nodes` no host.
- Falha de Docker no pod: execute `docker info >/dev/null 2>&1 || (sudo dockerd >/tmp/dockerd.log 2>&1 & sleep 3 && docker info)` (evite `inicia-docker` em `/sys` somente leitura); se persistir, reinicie apenas o lab afetado.
- Timeouts de DNS no WSL2: reexecute com `GIRUS_COREDNS_UPSTREAM="1.1.1.1 8.8.8.8" ./setup.sh` (lembrando que Windows/WSL2 ainda não é plataforma certificada).
- Registry indisponível: professor deve pré-carregar as imagens necessárias nos ambientes corretos e confirmar que cada lab as acessa; não prometa execução offline antes disso.
- Persistência: os pods do Girus são efêmeros (não usam PVC). Antes de encerrar, copie as evidências e arquivos necessários para o seu projeto WSL. Faça push a partir do projeto próprio e confirme no GitHub.
- Remova somente recursos que você criou. Não use `docker system prune -a` nem apague clusters de terceiros.
