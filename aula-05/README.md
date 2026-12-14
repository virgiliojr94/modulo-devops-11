# Aula 05 — Cloud Computing e entrega contínua

[Slides de referência](https://drive.google.com/open?id=1wizSbRFYbZVIG_F4JKc0gN2aKT9r0Vts) · [Voltar à trilha](../README.md)

## Entrega desta aula — M5
**Primeiro:** [siga o guia único de entrega](../ENTREGA.md). Seu trabalho fica no seu repositório GitHub, não no clone do curso.

- **Onde trabalhar:** No Girus: pratique build; no WSL: trabalhe no projeto; no GitHub: habilite Pages e acompanhe o deploy. Registre a evidência pós-merge pelo procedimento 3.5 do guia.
- **Lab:** iteam-ci-local (reuso).
- **O que entregar:** .github/workflows/deploy.yml e site publicado.
- **Evidência:** evidencias/M5.md — Run após merge, URL, HTTP e conteúdo confirmado, distinção Pages/Docker.
- **Como enviar:** siga os passos 3.3 a 3.6 do guia (evidência → commit → push → PR → revisão → merge → confirmação). Capture as saídas durante a prática, antes da verificação final do Girus.

**Como praticar:** uma operação por vez, observe o resultado e explique o que mudou antes de continuar. Consulte o [padrão pedagógico](../PADRAO-PEDAGOGICO.md). Se a prática falhar inesperadamente, investigue antes do próximo comando.

## Você já deve saber
Concluir ou registrar as pendências dos marcos anteriores.

## O que esta aula entrega
Nuvem, IaaS/PaaS/SaaS, modelos de implantação, CD e GitHub Pages.

## Laboratório
iteam-ci-local (build local) + GitHub Pages. Consulte [GIRUS.md](../GIRUS.md) e [laboratórios próprios](../girus/README.md) quando aplicável.

## Atividade versionada
1. No Girus, valide o build e confirme que `dist/` contém a aplicação e links relativos. Classifique Pages quanto à responsabilidade de infraestrutura e compare cloud pública, privada e híbrida.
2. Crie `.github/workflows/deploy.yml` com gatilho `push` na `main`, testes antes do build, permissões mínimas (`contents: read`, `pages: write`, `id-token: write` nos jobs necessários), upload do artefato `dist/` e job de deploy dependente do build. Use as actions oficiais do Pages e configure o ambiente `github-pages`.
3. No navegador, habilite Settings → Pages → Source: GitHub Actions. Abra PR com uma alteração textual identificável, confirme CI verde e faça merge. Verifique o run de deploy e abra a URL fornecida pelo GitHub.
4. No Girus, verifique a URL com `curl -fL` e confirme a alteração. Registre os links. Explique por que isso é implantação contínua automática e não publicação da imagem Docker.

## Critério de pronto
URL acessível, execução após merge, conteúdo correspondente e teste HTTP; documentação do fluxo separado do Docker.

Use o bloco Entrega desta aula e o [guia de entrega](../ENTREGA.md) para salvar a evidência no projeto próprio e enviar o PR.

## Se você travou
Pages requer rede e configuração/permissão do repositório. Se bloqueado por política, registre o impedimento; não declare deploy concluído.

## Referência oficial
https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
