# Aula 02 — Fundamentos de Linux e Docker

[Slides de referência](https://drive.google.com/open?id=1hlucL5GE__1ER33gw2eIzkZGHj2dvrBN) · [Voltar à trilha](../README.md)

## Entrega desta aula — M2
**Primeiro:** [siga o guia único de entrega](../ENTREGA.md). Seu trabalho fica no seu repositório GitHub, não no clone do curso.

- **Onde trabalhar:** No Girus: execute os dois labs. No WSL: retome o projeto próprio e execute a atividade independente usando Docker Desktop.
- **Lab:** linux-comandos-basicos + docker-fundamentos.
- **O que entregar:** scripts/check-env.sh executável e evidência de Nginx de treino.
- **Evidência:** evidencias/M2.md — Saída do script, docker ps, HTTP 200, logs e remoção do container.
- **Como enviar:** siga os passos 3.3 a 3.6 do guia (evidência → commit → push → PR → revisão → merge → confirmação). Capture as saídas durante a prática, antes da verificação final do Girus.

**Como praticar:** uma operação por vez, observe o resultado e explique o que mudou antes de continuar. Consulte o [padrão pedagógico](../PADRAO-PEDAGOGICO.md). Se a prática falhar inesperadamente, investigue antes do próximo comando.

## Você já deve saber
Concluir ou registrar as pendências dos marcos anteriores.

## O que esta aula entrega
Terminal Linux, imagem, container, Docker Hub, execução e ciclo de vida.

## Laboratório
`linux-comandos-basicos` (com patch local) + `docker-fundamentos`. Consulte [GIRUS.md](../GIRUS.md) e [laboratórios próprios](../girus/README.md) quando aplicável.

## Atividade versionada
1. Faça o laboratório Linux: navegação, arquivos, leitura e permissões básicas. Em seguida, faça o lab Docker oficial.
2. Suba um Nginx de treinamento em porta livre (ex.: 18081; 8000 e 8080 são usados pelo Girus), liste e inspecione o container, faça uma requisição HTTP com `curl` no WSL, onde executou o container de treino e veja os logs.
3. Crie no projeto `scripts/check-env.sh` que verifica a presença de Git, Docker e acesso ao daemon; deve retornar código diferente de zero quando algo faltar. Use `chmod +x`. Registre saída e remova apenas o Nginx que criou.

## Critério de pronto
Script versionado e executável; saída de `docker ps`, HTTP 200, logs e confirmação da remoção.

Use o bloco Entrega desta aula e o [guia de entrega](../ENTREGA.md) para salvar a evidência no projeto próprio e enviar o PR.

## Se você travou
Se `localhost` não responder no navegador, use `curl` no mesmo ambiente onde o container foi criado (Girus para o lab, WSL para o projeto). Verifique a porta e `docker info`.

## Referência oficial
https://docs.docker.com/get-started/
