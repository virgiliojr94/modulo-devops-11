# Aula 03 — Docker: redes, volumes e Compose

[Slides de referência](https://drive.google.com/open?id=1lnADXOsu0G3UFJw4gJx0T1PFImsgSM4r) · [Voltar à trilha](../README.md)

## Você já deve saber
Concluir ou registrar as pendências dos marcos anteriores.

## O que esta aula entrega
Redes Docker, resolução por nome, persistência e Compose declarativo.

## Laboratório
`docker-fundamentos-redes` + `docker-volumes` + `docker-compose`. Consulte [GIRUS.md](../GIRUS.md) e [laboratórios próprios](../girus/README.md) quando aplicável.

## Atividade versionada
1. Execute os labs oficiais conforme tempo disponível (prioridade: `docker-compose`, `docker-volumes` e `docker-fundamentos-redes`). O warning sobre a chave `version: '3.8'` no lab oficial é esperado; no seu `compose.yaml` do projeto (M3), omita `version:` e configure explicitamente o volume nomeado com AOF no Redis.
2. Crie `compose.yaml` com Nginx e Redis em uma rede nomeada, volume nomeado para Redis, persistência habilitada (AOF) e porta HTTP livre. Não publique a porta do Redis no host.
3. Rode `docker compose config`, `docker compose up -d`, `docker compose ps`. Demonstre comunicação entre serviços pelo nome usando ferramenta de resolução ou cliente na mesma rede. Grave um valor com `redis-cli` e confirme que sobrevive a `docker compose down` seguido de `up -d`.
4. Registre as evidências e faça `docker compose down -v` somente após concluir o teste, no projeto de laboratório. Na Aula 4 você pode substituir o serviço web pela imagem da aplicação.

## Critério de pronto
Compose válido, dois serviços, rede comprovada, valor persistente após recriação e limpeza final.

Registre o marco M3 em `evidencias/M3.md` no seu repositório, abra PR com o [modelo](../modelos/PR.md) e faça push antes de encerrar o Girus.

## Se você travou
A remoção com `-v` apaga o volume: não use antes da prova. O Redis não é dependência funcional do frontend estático.

## Referência oficial
https://docs.docker.com/compose/
