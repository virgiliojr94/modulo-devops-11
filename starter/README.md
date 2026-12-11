# Painel de Status — atividade DevOps

Aplicação estática de status de serviços fictícios, sem dependências externas. O objetivo é construir a infraestrutura e o fluxo de entrega, não o frontend. Node 22 recomendado; Node >= 20 aceito para desenvolvimento local. A mesma versão deve ser usada no CI e na imagem.

## Começar — este é o projeto que você entrega
O curso está em https://github.com/virgiliojr94/modulo-devops-11; este projeto deve estar em um repositório separado na sua própria conta. Siga o [guia completo de entrega](https://github.com/virgiliojr94/modulo-devops-11/blob/main/ENTREGA.md), inclusive criação, autenticação, branch, evidências e Pull Request. Se já copiou o starter, não copie novamente por cima do seu trabalho.

A partir da pasta do seu projeto no Ubuntu/WSL, quando chegar à aula que utiliza Node.js (verifique Node 22 ou a versão homologada pelo professor):

```bash
node --version
npm --version
npm ci
npm test
npm run build
npm run dev
```

Em outro terminal WSL, use `curl -f http://localhost:5173/`. Pare o servidor com Ctrl+C. Se Node não estiver disponível, siga a preparação do guia antes de executar. O laboratório guiado do Girus é separado do seu projeto.

## Entregas por aula
Crie evidencias/M1.md até evidencias/M8.md com suas execuções reais e explicações. Consulte os [marcos da atividade](https://github.com/virgiliojr94/modulo-devops-11/blob/main/ATIVIDADE.md), o [modelo de evidência](https://github.com/virgiliojr94/modulo-devops-11/blob/main/modelos/EVIDENCIA.md), o [modelo de PR](https://github.com/virgiliojr94/modulo-devops-11/blob/main/modelos/PR.md) e a [rubrica](https://github.com/virgiliojr94/modulo-devops-11/blob/main/RUBRICA.md). O guia de entrega é a referência única do procedimento.

## Estrutura
`src/` contém HTML, CSS e JS; `test/` possui testes; `scripts/` contém build e servidor de desenvolvimento. O build gera `dist/` (não versione). O app usa caminhos relativos para funcionar em GitHub Pages de projeto. `availability()` calcula a porcentagem de serviços operacionais.

## O que falta construir
Dockerfile, Compose, script de ambiente, CI, CD, Terraform e runbook são sua atividade. Consulte a trilha no repositório do curso. Não remova os testes fornecidos.

## Uso de IA
Preserve [AGENTS.md](AGENTS.md), CLAUDE.md, GEMINI.md e .github/copilot-instructions.md ao copiar ou versionar o projeto. O AGENTS.md contém o protocolo de tutoria socrática: utilize a IA para entender, diagnosticar e revisar suas tentativas, sem delegar a solução avaliada. Caso a ferramenta não descubra as instruções automaticamente, compartilhe o AGENTS.md no início do chat. O protocolo é uma orientação pública; cabe a você compreender, implementar e demonstrar cada marco.
