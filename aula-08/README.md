# Aula 08 — Observabilidade, projeto e carreira

[Slides de referência](https://drive.google.com/open?id=1FfTN6fxuxbSr-XfIeNipJ9liHQk4XH3L) · [Voltar à trilha](../README.md)

## Entrega desta aula — M8
**Primeiro:** [siga o guia único de entrega](../ENTREGA.md). Seu trabalho fica no seu repositório GitHub, não no clone do curso.

- **Onde trabalhar:** No Girus: pratique com Nginx nativo; no WSL: execute e diagnostique sua imagem Docker; no navegador: apresente GitHub e Pages.
- **Lab:** iteam-observabilidade.
- **O que entregar:** RUNBOOK.md e apresentação do projeto.
- **Evidência:** evidencias/M8.md — HTTP 200/404, logs, métricas, incidente, recuperação, reteste e limites de traces.
- **Como enviar:** siga os passos 3.3 a 3.6 do guia (evidência → commit → push → PR → revisão → merge → confirmação). Capture as saídas durante a prática, antes da verificação final do Girus.

**Como praticar:** uma operação por vez, observe o resultado e explique o que mudou antes de continuar. Consulte o [padrão pedagógico](../PADRAO-PEDAGOGICO.md). Se a prática falhar inesperadamente, investigue antes do próximo comando.

## Você já deve saber
Concluir ou registrar as pendências dos marcos anteriores.

## O que esta aula entrega
Monitoramento versus observabilidade; logs, métricas, traces; projeto final.

## Laboratório
iteam-observabilidade. Consulte [GIRUS.md](../GIRUS.md) e [laboratórios próprios](../girus/README.md) quando aplicável.

## Atividade versionada
1. No Girus, execute `iteam-observabilidade` e observe logs HTTP, códigos de resposta, conexões/requisições em stub_status e memória VmRSS do processo Nginx nativo. Diferencie contagem de requisições e uso de recursos de logs individuais.
2. No WSL, rode sua imagem Docker do projeto em porta livre. Faça requisições de sucesso e a um caminho inexistente. Colete logs e uma amostra de `docker stats --no-stream`. Não invente métricas nem traces.
3. Pare apenas o container da atividade para simular indisponibilidade. Registre sintoma (falha de conexão), status, hipótese, ação de recuperação e novo HTTP 200. Remova o container no final.
4. Crie `RUNBOOK.md`: sintomas, comandos, interpretação, recuperação e critérios de escalonamento; descreva como traces ajudariam em uma aplicação distribuída e por que o frontend estático não os oferece.
5. Revise `ENTREGA.md` e apresente o repositório, CI/CD real, IaC local, URL e diagnóstico. Explique o fluxo sem depender de prints.

## Critério de pronto
Evidências de HTTP 200/404, logs, métricas, falha/recuperação e runbook; demonstração final.

Use o bloco Entrega desta aula e o [guia de entrega](../ENTREGA.md) para salvar a evidência no projeto próprio e enviar o PR.

## Se você travou
O Pages não expõe os logs do Nginx local: não atribua métricas desse container ao serviço publicado. Actions logs são logs de pipeline.

## Referência oficial
https://opentelemetry.io/docs/concepts/signals/
