# Aula 04 — Conteinerização e integração contínua

[Slides de referência](https://drive.google.com/open?id=1dHpxUWE_ph5FJh0M3LBzS1ZikvZhTfZv) · [Voltar à trilha](../README.md)

## Entrega desta aula — M4
**Primeiro:** [siga o guia único de entrega](../ENTREGA.md). Seu trabalho fica no seu repositório GitHub, não no clone do curso.

- **Onde trabalhar:** No Girus: pratique CI local; no WSL: prepare a imagem e os arquivos do projeto com Node 22 e Docker; no navegador: acompanhe Actions no seu GitHub.
- **Lab:** iteam-ci-local.
- **O que entregar:** Dockerfile, .dockerignore e .github/workflows/ci.yml.
- **Evidência:** evidencias/M4.md — Build, HTTP 200, conteúdo e links dos runs vermelho/verde do mesmo PR.
- **Como enviar:** siga os passos 3.3 a 3.6 do guia (evidência → commit → push → PR → revisão → merge → confirmação). Capture as saídas durante a prática, antes da verificação final do Girus.

**Como praticar:** uma operação por vez, observe o resultado e explique o que mudou antes de continuar. Consulte o [padrão pedagógico](../PADRAO-PEDAGOGICO.md). Se a prática falhar inesperadamente, investigue antes do próximo comando.

## Você já deve saber
Concluir ou registrar as pendências dos marcos anteriores.

## O que esta aula entrega
Dockerfile, multi-stage, GitHub Actions, teste automatizado no PR.

## Laboratório
iteam-ci-local + GitHub Actions. Consulte [GIRUS.md](../GIRUS.md) e [laboratórios próprios](../girus/README.md) quando aplicável.

## Atividade versionada
1. No Girus, execute `iteam-ci-local`. No seu projeto, use Node 22 (ou versão homologada pelo professor) para `npm ci`, `npm test`, `npm run build`. O exemplo dos slides usa Node 20; a atividade independente usa 22.
2. Escreva `Dockerfile` multi-stage: Node para build e Nginx para servir `dist/`. Escreva `.dockerignore`. Construa, rode em porta livre e valide HTTP e conteúdo.
3. Crie `.github/workflows/ci.yml`: gatilho `pull_request` para `main`, runner Linux, checkout, configuração Node, `npm ci`, `npm test`, `npm run build`. Não copie o workflow pronto do exemplo.
4. Em branch, altere propositalmente a função `availability` de modo que um teste falhe. Abra PR, capture o link do run vermelho; corrija sem remover teste, envie commit, capture run verde. Se o repositório permitir, exija o check na proteção da main; caso contrário, siga a regra manual de só mergear verde.

## Critério de pronto
Imagem com duas etapas, HTTP 200 e conteúdo; PR com dois runs reais (falha e sucesso); testes íntegros.

Use o bloco Entrega desta aula e o [guia de entrega](../ENTREGA.md) para salvar a evidência no projeto próprio e enviar o PR.

## Se você travou
Se CI não dispara, confira nome da branch, `on`, caminho do workflow e permissões. CI por si só não bloqueia merge sem proteção.

## Referência oficial
https://docs.github.com/en/actions
