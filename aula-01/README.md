# Aula 01 — Introdução ao DevOps e versionamento

[Slides de referência](https://drive.google.com/open?id=1JcZasKNMX8QTsxK40mbF5zcT-VRYWql_) · [Voltar à trilha](../README.md)

## Entrega desta aula — M1
**Primeiro:** [siga o guia único de entrega](../ENTREGA.md). Seu trabalho fica no seu repositório GitHub, não no clone do curso.

- **Onde trabalhar:** No WSL: crie o projeto próprio uma vez conforme o passo 2. No Girus: pratique Git no repositório temporário. Não use o repositório /tmp/iteam-git como entrega.
- **Lab:** iteam-git.
- **O que entregar:** README.md, starter no GitHub e branch docs/objetivo.
- **Evidência:** evidencias/M1.md — Histórico Git, URL real do PR, revisão e confirmação de merge.
- **Como enviar:** siga os passos 3.3 a 3.6 do guia (evidência → commit → push → PR → revisão → merge → confirmação). Capture as saídas durante a prática, antes da verificação final do Girus.

**Como praticar:** uma operação por vez, observe o resultado e explique o que mudou antes de continuar. Consulte o [padrão pedagógico](../PADRAO-PEDAGOGICO.md). Se a prática falhar inesperadamente, investigue antes do próximo comando.

## Você já deve saber
Nenhum conhecimento prévio de DevOps; noções de informática e aplicação web.

## O que esta aula entrega
Cultura DevOps, ciclo contínuo, Git, commits, branches, PR, revisão.

## Laboratório
iteam-git. Consulte [GIRUS.md](../GIRUS.md) e [laboratórios próprios](../girus/README.md) quando aplicável.

## Atividade versionada
1. Execute o lab `iteam-git` no Girus: inicialize o repositório de treino, crie uma branch, faça commit e merge. Observe o histórico.
2. No desafio, siga o passo 2 do guia para criar seu repositório vazio, copiar o starter para o WSL, autenticar e fazer o primeiro push da `main`.
3. Abra uma branch `docs/objetivo`, abra o README com nano README.md (no WSL, dentro do projeto próprio), descreva a aplicação com suas palavras, salve, faça commit e push conforme o guia. Abra PR no seu próprio GitHub, peça revisão conforme instrução do professor e faça merge após revisão. Registre o link antes do merge e confirme a integração conforme o guia. Não faça alterações diretamente na main nos próximos marcos.

## Critério de pronto
`git --no-pager log --oneline --graph --all`, PR com revisão e merge, arquivos iniciais no GitHub.

Use o bloco Entrega desta aula e o [guia de entrega](../ENTREGA.md) para salvar a evidência no projeto próprio e enviar o PR.

## Se você travou
Se o push falhar, confira `git remote -v`, autenticação e upstream. Não grave credenciais no repositório.

## Referência oficial
https://git-scm.com/docs
