# Aula 06 — Infraestrutura como código — Terraform

[Slides de referência](https://drive.google.com/open?id=1udPpNUx-rFdobWUUUtHpZcg7fIHMfPzb) · [Voltar à trilha](../README.md)

## Entrega desta aula — M6
**Primeiro:** [siga o guia único de entrega](../ENTREGA.md). Seu trabalho fica no seu repositório GitHub, não no clone do curso.

- **Onde trabalhar:** No Girus: pratique Terraform; no WSL: implemente/teste os arquivos do seu projeto com Terraform >= 1.4. Sem credenciais cloud.
- **Lab:** iteam-terraform-local.
- **O que entregar:** infra/main.tf, variables.tf, outputs.tf e lockfile se gerado.
- **Evidência:** evidencias/M6.md — fmt, validate, plan, apply, no-op, destroy e ausência de recursos no state; sem enviar state/plano.
- **Como enviar:** siga os passos 3.3 a 3.6 do guia (evidência → commit → push → PR → revisão → merge → confirmação). Capture as saídas durante a prática, antes da verificação final do Girus.

**Como praticar:** uma operação por vez, observe o resultado e explique o que mudou antes de continuar. Consulte o [padrão pedagógico](../PADRAO-PEDAGOGICO.md). Se a prática falhar inesperadamente, investigue antes do próximo comando.

## Você já deve saber
Concluir ou registrar as pendências dos marcos anteriores.

## O que esta aula entrega
IaC, HCL, providers e resources, state, init/plan/apply/destroy, drift.

## Laboratório
`iteam-terraform-local` (principal); `terraform-fundamentos` (demonstração opcional em LocalStack). Consulte [GIRUS.md](../GIRUS.md) e [laboratórios próprios](../girus/README.md) quando aplicável.

## Atividade versionada
1. Use `iteam-terraform-local` para a prática principal: ele exercita `fmt`, `init`, `validate`, `plan`, `apply`, no-op e `destroy` localmente sem credenciais nem download de provider. O lab oficial embutido `terraform-fundamentos` usa LocalStack (emulação AWS local, sem conta real), mas é opcional por não cobrir `destroy`/no-op e exigir download de provider externo.
2. Crie `infra/main.tf`, `variables.tf` e `outputs.tf` no seu projeto. Declare recurso integrado `terraform_data` com entrada parametrizada e um output útil. Use Terraform >= 1.4. Não adicione provider externo nem credenciais.
3. Execute `terraform fmt -check`, `init`, `validate`, `plan -out=local.tfplan`, revise e aplique o plano. Faça um segundo plan, que deve reportar nenhuma mudança. Altere uma variável e observe a diferença; restaure o valor original. Execute `destroy` e confirme ausência de recursos no state.
4. Versione somente HCL e lockfile se gerado. Registre saídas sanitizadas; não envie state, plano nem `.terraform/`.
5. Explique o que o recurso local simula e como seria diferente de provisionar uma VM AWS; diferencie Terraform e Ansible.

## Critério de pronto
HCL válido, plano revisado, apply, segundo plan sem mudanças e destroy comprovado, sem artefatos proibidos.

Use o bloco Entrega desta aula e o [guia de entrega](../ENTREGA.md) para salvar a evidência no projeto próprio e enviar o PR.

## Se você travou
Se a imagem do Girus tiver Terraform anterior a 1.4, professor deve homologar versão compatível antes da aula; não substitua por credenciais reais.

## Referência oficial
https://developer.hashicorp.com/terraform/language/resources/terraform-data
