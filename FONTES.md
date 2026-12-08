# Fontes e decisões de fidelidade

A trilha foi elaborada a partir do texto extraído das sete apresentações enviadas pelo professor, não apenas dos nomes. As aulas 01–06 e 08 possuem o link para o respectivo PPTX. A Aula 07 segue o conteúdo definitivo de teoria e prática de Kubernetes (slides em preparação). As apresentações não foram modificadas nem copiadas para o repositório.

| Fonte | Decisão |
|---|---|
| Aula 01 | Git/PR e ciclo DevOps (`iteam-git`) |
| Aula 02 | Linux e Docker (`linux-comandos-basicos` com patch mínimo + `docker-fundamentos`) |
| Aula 03 | Rede, volume e Compose (`docker-fundamentos-redes`, `docker-volumes`, `docker-compose` + Redis AOF no M3) |
| Aula 04 | Multi-stage, CI e falha intencional (`iteam-ci-local` + GitHub Actions) |
| Aula 05 | Cloud e GitHub Pages, sem necessidade de cartão (`iteam-ci-local` reuso + GitHub Pages) |
| Aula 06 | IaC com Terraform (`iteam-terraform-local` sem provider externo; `terraform-fundamentos` embutido usa LocalStack como demo opcional) |
| Aula 07 | Teoria e prática definitiva de Kubernetes: Pod, Deployment, Service, HTTP 200, scaling 2→4, self-healing, limpeza e quando não usar Kubernetes (`kubernetes-fundamentos` + `iteam-kubernetes`) |
| Aula 08 | Logs, métricas, traces conceituais, projeto e carreira (`iteam-observabilidade`) |

Exemplos de referência: [mapa React](https://github.com/virgiliojr94/iteam-react-modulo-04), [atividade Reserva da Biblioteca](https://github.com/virgiliojr94/reserva-biblioteca-atividade), [My Daily Habits](https://github.com/virgiliojr94/my-daily-habits). O README do My Daily Habits confirma que Pages não usa sua imagem Docker. Este curso mantém a mesma distinção.

## Fontes primárias do Girus (verificadas em 08/12/2026)
- Repositório ativo da CLI e manifests embutidos: [badtuxx/girus-cli (`v0.6.1`)](https://github.com/badtuxx/girus-cli).
- Catálogo padrão referenciado pela CLI: [badtuxx/girus-labs](https://github.com/badtuxx/girus-labs).
- A URL `https://github.com/linuxtips/girus` retornou HTTP 404 em 08/12/2026 e foi removida de [GIRUS.md](GIRUS.md).
- O laboratório oficial embutido `lab_35_terraform_fundamentos.yaml` utiliza `linuxtips/girus-localstack:0.1` (emulação AWS local, sem conta cloud real), diferindo da cópia obsoleta em `girus-cli/labs/terraform_fundamentos/lab.yaml`. Ainda assim, `iteam-terraform-local` permanece como laboratório principal por cobrir `destroy` e `plan -detailed-exitcode` sem provider externo.
- Proveniência e licença: `girus/labs/linux-comandos-basicos/lab.yaml` é um patch mínimo de 1 linha (linha 212, aspas em `'dorme'`) sobre `internal/templates/manifests/lab_11_linux_comandos-basicos.yaml` de `badtuxx/girus-cli` (licença GPL-3.0). `girus/labs/iteam-kubernetes/lab.yaml` é uma extensão didática inspirada em `lab_42_kubernetes_deployment.yaml` para cobrir HTTP, scaling 2→4, self-healing e limpeza.

## Decisões de engenharia e homologação
Proposta atualizada: **32h** distribuídas em oito aulas de 4h; rubrica total de **10,0 pontos**; aplicação independente sem framework com Node 22; Terraform local sem cloud (`privileged: false`); Aula 07 definitiva (teoria + prática no Girus, sem deploy obrigatório do Painel de Status em cluster). Os manifests e validadores foram testados estaticamente e por testes de regressão automatizados; **a homologação funcional em runtime no Girus permanece `BLOCKED`** até execução real em ambiente com Girus/Docker/Kind/kubectl instalados.
