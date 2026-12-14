# Aula 03 — Docker: redes, volumes e Compose

[Slides de referência](https://drive.google.com/open?id=1lnADXOsu0G3UFJw4gJx0T1PFImsgSM4r) · [Voltar à trilha](../README.md)

## Entrega desta aula — M3
**Primeiro:** [siga o guia único de entrega](../ENTREGA.md). Seu trabalho fica no seu repositório GitHub, não no clone do curso.

- **Onde trabalhar:** No Girus: pratique redes, volumes e Compose. No WSL: construa e teste seu Compose no projeto próprio.
- **Lab:** docker-fundamentos-redes + docker-volumes + docker-compose.
- **O que entregar:** compose.yaml com os requisitos abaixo.
- **Evidência:** evidencias/M3.md — Configuração válida, serviços ativos, comunicação pelo nome, persistência após recriação e limpeza.
- **Como enviar:** siga os passos 3.3 a 3.6 do guia (evidência → commit → push → PR → revisão → merge → confirmação). Capture as saídas durante a prática, antes da verificação final do Girus.

**Como praticar:** uma operação por vez, observe o resultado e explique o que mudou antes de continuar. Consulte o [padrão pedagógico](../PADRAO-PEDAGOGICO.md). Se a prática falhar inesperadamente, investigue antes do próximo comando.

## Você já deve saber
Concluir ou registrar as pendências dos marcos anteriores.

## O que esta aula entrega
Redes Docker, resolução por nome, persistência e Compose declarativo.

## Laboratório
`docker-fundamentos-redes` + `docker-volumes` + `docker-compose`. Consulte [GIRUS.md](../GIRUS.md) e [laboratórios próprios](../girus/README.md) quando aplicável.

## Atividade versionada
1. Execute os labs oficiais conforme tempo disponível (prioridade: `docker-compose`, `docker-volumes` e `docker-fundamentos-redes`). Na versão corrigida do laboratório, o campo obsoleto foi removido; no seu `compose.yaml` (M3), omita `version:` e configure explicitamente o volume nomeado com AOF no Redis.
2. Crie `compose.yaml` com Nginx e Redis em uma rede nomeada, volume nomeado para Redis, persistência habilitada (AOF) e porta HTTP livre. Não publique a porta do Redis no host.
3. Rode `docker compose config`, `docker compose up -d`, `docker compose ps`. Demonstre comunicação entre serviços pelo nome usando ferramenta de resolução ou cliente na mesma rede. Grave um valor com `redis-cli` e confirme que sobrevive a `docker compose down` seguido de `up -d`.
4. Registre as evidências e faça `docker compose down -v` somente após concluir o teste, no projeto de laboratório. Na Aula 4 você pode substituir o serviço web pela imagem da aplicação.

## Critério de pronto
Compose válido, dois serviços, rede comprovada, valor persistente após recriação e limpeza final.

Use o bloco Entrega desta aula e o [guia de entrega](../ENTREGA.md) para salvar a evidência no projeto próprio e enviar o PR.

## Se você travou
A remoção com `-v` apaga o volume: não use antes da prova. O Redis não é dependência funcional do frontend estático.

## Referência oficial
https://docs.docker.com/compose/
