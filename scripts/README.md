# Validação e publicação

## Validação estática e regressão de validadores (sem dependências de runtime no host)
No repositório do curso, execute:

```bash
python3 scripts/validate_course.py
python3 scripts/test_validators.py
python3 scripts/test_setup.py
```

- `scripts/validate_course.py` (Python 3 + PyYAML): verifica as 8 aulas totalizando **32h**, rubrica totalizando **10,0 pontos**, links Markdown relativos, sintaxe externa e interna dos **11 manifests** em `girus/labs/*/lab.yaml`, compatibilidade com `girus create lab -f`, existência/permissão de `setup.sh` e ausência de gabaritos em `starter/`.
- `scripts/test_validators.py` (Python 3 + PyYAML + `git` + `node`/`npm`): executa **testes de regressão positivos e negativos** diretamente sobre os comandos `validation[].command` extraídos dos manifests em `girus/labs/`, capturando códigos de saída reais e comprovando proteção contra falsos positivos (erros suprimidos, arquivos residuais, estados iniciais e transições de estado do Kubernetes).
- `scripts/test_setup.py` (Python 3): executa **testes automatizados isolados** do instalador `setup.sh` cobrindo instalação nova (com autorização interativa, `--yes` e recusa), preservação do contexto Kubernetes original após `girus create cluster`, encaminhamento local em `127.0.0.1` sem encerrar processos de terceiros, verificação obrigatória de API e interface web, referência `v0.6.1` sem auto-update, instalação existente, reexecução idempotente, isolamento de clusters externos, aviso ARM64 e falhas de dependências, sem instalar nada no host.

Em `starter/`, execute um comando por vez:

```bash
npm ci
npm test
npm run build
```

Confira cada resultado antes de continuar. A atividade ainda não contém Dockerfile ou workflows porque são entregáveis do aluno.

> **Importante:** esses scripts comprovam integridade estrutural e lógica dos validadores, mas **não executam Girus, Docker, Terraform ou Kubernetes reais**. A homologação funcional da nova revisão de steps permanece `BLOCKED` até execução em máquina com Girus instalado ([modelos/SMOKE-TEST.md](../modelos/SMOKE-TEST.md)).

## Publicar no GitHub
O arquivo ZIP inclui a árvore de trabalho; o arquivo `.bundle` separado preserva o histórico Git. Se usar o bundle, rode `git clone iteam-devops-modulo-11.bundle iteam-devops-modulo-11`, entre no diretório e altere o remote. Crie um repositório vazio (sem README) em sua conta. Com GitHub CLI autenticado e sem repositório remoto preexistente, `gh repo create virgiliojr94/iteam-devops-modulo-11 --private --source=. --remote=origin --push` para a árvore sem origin. Revise a visibilidade antes de tornar público; o material contém links aos slides institucionais. Se clonar o bundle, remova o origin local antes do comando (`git remote remove origin`). Alternativamente crie pelo navegador, configure `git remote add origin <URL do repositório criado>` e `git push -u origin main`. Não sobrescreva repositórios existentes.
