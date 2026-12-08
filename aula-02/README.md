# Aula 02 — Fundamentos de Linux e Docker

[Slides de referência](https://drive.google.com/open?id=1hlucL5GE__1ER33gw2eIzkZGHj2dvrBN) · [Voltar à trilha](../README.md)

## Você já deve saber
Concluir ou registrar as pendências dos marcos anteriores.

## O que esta aula entrega
Terminal Linux, imagem, container, Docker Hub, execução e ciclo de vida.

## Laboratório
`linux-comandos-basicos` (com patch local) + `docker-fundamentos`. Consulte [GIRUS.md](../GIRUS.md) e [laboratórios próprios](../girus/README.md) quando aplicável.

## Atividade versionada
1. Faça o laboratório Linux: navegação, arquivos, leitura e permissões básicas. Em seguida, faça o lab Docker oficial.
2. Suba um Nginx de treinamento em porta livre (ex.: 8080), liste e inspecione o container, faça uma requisição HTTP com `curl` no mesmo lab e veja os logs.
3. Crie no projeto `scripts/check-env.sh` que verifica a presença de Git, Docker e acesso ao daemon; deve retornar código diferente de zero quando algo faltar. Use `chmod +x`. Registre saída e remova apenas o Nginx que criou.

## Critério de pronto
Script versionado e executável; saída de `docker ps`, HTTP 200, logs e confirmação da remoção.

Registre o marco M2 em `evidencias/M2.md` no seu repositório, abra PR com o [modelo](../modelos/PR.md) e faça push antes de encerrar o Girus.

## Se você travou
Se `localhost` não responder no navegador, use `curl` dentro do laboratório. Verifique a porta e `docker info`.

## Referência oficial
https://docs.docker.com/get-started/
