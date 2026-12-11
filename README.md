# Módulo 11 — DevOps e Cloud Computing
**Capacitação em Desenvolvimento Full Stack · ITEAM · Boa Vista/RR**  
Professor: Esp. Virgílio do Rego Monteiro Borges Junior

Neste módulo, você levará uma aplicação do código versionado ao build, teste, entrega e operação. O foco é o processo de engenharia, não a aparência da aplicação.

## Comece aqui — alunos
**[Como fazer e entregar as atividades (passo a passo)](ENTREGA.md).** Leia este guia antes da primeira entrega. Este repositório é o material do professor: você vai criar um repositório na sua própria conta e copiar apenas o starter. Os laboratórios Girus são treino, não enviam a entrega automaticamente.

## Como funciona
- **Slides:** conceitos e exemplos discutidos em aula.
- **[Girus](GIRUS.md):** terminal e laboratórios práticos. GitHub Actions e Pages são serviços externos acessados pelo navegador e pela rede; não são executados pelo Girus.
- **[My Daily Habits](https://github.com/virgiliojr94/my-daily-habits):** exemplo demonstrado pelo professor.
- **[Atividade integradora](ATIVIDADE.md):** desafio independente, realizado no seu próprio repositório a partir de [starter](starter/README.md). Não copie a solução do exemplo.

## Trilha do módulo
Proposta de 32 horas para oito aulas; a carga horária oficial será confirmada pelo professor.

| Aula | Conteúdo | Horas | Laboratório / entrega |
|---|---|---:|---|
| [01](aula-01/README.md) | DevOps e Git | 4 | `iteam-git`, branch e PR |
| [02](aula-02/README.md) | Linux e Docker | 4 | `linux-comandos-basicos` (patch), `docker-fundamentos`, Nginx |
| [03](aula-03/README.md) | Redes, volumes e Compose | 4 | `docker-fundamentos-redes`, `docker-volumes`, `docker-compose` |
| [04](aula-04/README.md) | Conteinerização e CI | 4 | `iteam-ci-local`, Dockerfile, CI vermelho → verde |
| [05](aula-05/README.md) | Cloud e entrega contínua | 4 | `iteam-ci-local` (reuso), publicação automática no Pages |
| [06](aula-06/README.md) | Terraform e IaC | 4 | `iteam-terraform-local`, plan, apply e destroy locais |
| [07](aula-07/README.md) | Kubernetes: teoria, prática e critérios de adoção | 4 | `kubernetes-fundamentos`, `iteam-kubernetes` e análise de cenário |
| [08](aula-08/README.md) | Observabilidade, projeto e carreira | 4 | `iteam-observabilidade`, diagnóstico e demonstração final |
| **Total** | | **32** | |

A Aula 07 é definitiva, com 70 minutos de teoria, 10 minutos de preparação e 160 minutos de prática guiada de Kubernetes no Girus. O projeto Painel de Status continua sem deploy obrigatório em Kubernetes, preservando o critério arquitetural de quando não adotar orquestração.

## Quick Start (alunos)
No Windows, abra o Docker Desktop, abra o PowerShell e entre no Ubuntu/WSL2 (veja [passo 2 do guia](ENTREGA.md#2-preparação-única--antes-do-m1)). Execute os comandos abaixo no Ubuntu, não no PowerShell nem no terminal do Girus. Se já clonou o curso, não clone novamente. Em Linux/macOS, use o terminal local.

```bash
cd ~
git clone https://github.com/virgiliojr94/modulo-devops-11.git
cd modulo-devops-11
./setup.sh
```

O [setup.sh](setup.sh) prepara o Girus v0.6.1, os dois clusters locais e os 11 laboratórios, com acesso em http://localhost:8000. Veja [GIRUS.md](GIRUS.md) para detalhes e solução de problemas. Depois da instalação, siga [ENTREGA.md](ENTREGA.md) para criar o seu projeto separado.

## Antes da primeira aula
Execute o Quick Start acima (ou siga o passo a passo manual em [GIRUS.md](GIRUS.md)) no computador pessoal ou no laboratório autorizado e crie uma conta GitHub. Não utilize contas cloud pagas, credenciais institucionais ou dados reais. Os laboratórios são descartáveis: copie os resultados reais para o seu projeto persistente no WSL antes de encerrar cada sessão.

## Como entregar
Um único repositório próprio por aluno ou dupla, conforme orientação em sala. Cada marco tem arquivos, evidências e um PR principal. O [guia de entrega](ENTREGA.md) explica cada clique e comando, inclusive registros pós-merge. A [rubrica](RUBRICA.md) define a nota. Entrega parcial conta; canal, datas e modalidade são definidos pelo professor.

## Para o professor
[Guia de preparação](PROFESSOR.md) · [Mapa de fidelidade](FONTES.md) · [Laboratórios próprios](girus/README.md) · [Validação local](scripts/README.md).

Girus é um projeto da LINUXtips. Este material didático é independente e não representa documentação oficial do Girus.

## Uso de IA na atividade integradora
A IA é permitida como tutora: conceitos, diagnóstico, pistas graduais e revisão de tentativas próprias. A autoria e as evidências permanecem com o estudante. Ao copiar o starter, preserve também [starter/AGENTS.md](starter/AGENTS.md) e os adaptadores de contexto. Em chats que não carregam instruções do repositório, forneça explicitamente o AGENTS.md. Nos laboratórios guiados, siga os comandos do roteiro; na atividade independente, construa a própria solução. As instruções não garantem que toda ferramenta seguirá o protocolo.
