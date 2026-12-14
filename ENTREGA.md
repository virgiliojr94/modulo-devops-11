# Como fazer e entregar as atividades — comece aqui

Você não precisa entregar nada no repositório do professor. A entrega é o link do **seu próprio repositório GitHub**, contendo o projeto Painel de Status, os arquivos que você criou e as evidências M1 a M8. Este guia ensina a entrega; os roteiros das aulas ensinam o que construir.

## Como executar os comandos
Use o mesmo terminal e execute uma linha por vez. Leia a saída e só prossiga após confirmar o resultado. Se um comando falhar, investigue antes de digitar o próximo. Consulte o [padrão pedagógico](PADRAO-PEDAGOGICO.md).

## Resumo em 5 passos
1. Abra o Girus e pratique o laboratório da aula.
2. Crie **uma única vez** seu repositório GitHub, conforme o passo 2, e mantenha o projeto em ~/devops-status.
3. Em cada aula, abra uma branch nesse projeto e faça a atividade do marco.
4. Salve a evidência real em evidencias/M1.md, evidencias/M2.md etc.
5. Faça commit, push e abra o PR no **seu** GitHub. O professor recebe o link do seu repositório; não o link do curso.

Se ainda não tem o projeto próprio, comece pelo passo 2 antes da prática.

## 1. Entenda os três locais de trabalho

| Local | Para que serve | O que fica lá |
| --- | --- | --- |
| Windows: PowerShell e navegador | Abrir WSL, Docker Desktop, GitHub e Girus | Acesso às ferramentas |
| Ubuntu no WSL (terminal) | Manter os dois repositórios locais, trabalhar no projeto e enviar ao GitHub | Pastas permanentes, mesmo após fechar o Girus |
| Girus (navegador, localhost:8000) | Laboratórios de treino com terminal próprio | Arquivos temporários; podem sumir ao sair |

No WSL, você terá **duas pastas separadas**, lado a lado:

```text
~/
├── modulo-devops-11/   ← material do professor; não entregue aqui
└── devops-status/     ← seu projeto; faça commits e push aqui
```

O símbolo `~` significa sua pasta pessoal do Ubuntu. O repositório do professor continua apontando para `virgiliojr94/modulo-devops-11`; o seu deve apontar para sua conta. Não faça fork, não envie PR ao professor e não copie a pasta inteira do curso. Copie apenas o conteúdo de `starter/`, que é a aplicação inicial, inclusive os arquivos ocultos.

## 2. Preparação única — antes do M1

### 2.1 Windows / WSL

Abra o Docker Desktop. No PowerShell, execute `wsl --list --verbose` e entre na distribuição Ubuntu usando `wsl -d Ubuntu` (se a lista mostrar outro nome, use exatamente esse nome). Não entre em docker-desktop. Se faltar Ubuntu, siga a preparação em [GIRUS.md](GIRUS.md).

**Agora no Ubuntu/WSL**, não no PowerShell e não no terminal do Girus:

```bash
cd ~
git --version
docker info
```

Se ainda não clonou o material do curso no WSL:

```bash
cd ~
git clone https://github.com/virgiliojr94/modulo-devops-11.git
cd modulo-devops-11
./setup.sh
```

Se já clonou, não clone novamente. Use a pasta existente; este guia assume que ela está em `~/modulo-devops-11`. Se estiver em outro lugar, ajuste o caminho na cópia do starter. Não apague seu trabalho para atualizar o curso. Abra http://localhost:8000 no navegador quando for praticar os labs.

### 2.2 Entre na sua conta GitHub

No navegador, crie uma conta ou entre na sua conta em https://github.com/. No Ubuntu/WSL pessoal, use GitHub CLI (gh) para autenticar sem colar senhas ou tokens no terminal. Se `gh --version` ou `nano --version` falhar, instale as ferramentas faltantes, com autorização do responsável pela máquina:

```bash
sudo apt update
sudo apt install -y gh nano
```

Se o pacote não estiver disponível ou você não tiver permissão, peça ao professor a preparação do ambiente. Não instale dentro do Girus.

```bash
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
gh auth status
gh api user --jq .login
```

Siga as instruções da tela de login (copie o código temporário somente para a página oficial indicada pelo CLI). Se o navegador não abrir, acesse a URL oficial exibida no Windows. O último comando mostra seu usuário GitHub: confira se é a sua conta. Se já estiver autenticado corretamente, não precisa repetir o login. Não fotografe nem versione códigos de login, tokens ou credenciais. Em computador compartilhado, use apenas o método aprovado pelo professor, não salve credenciais sem autorização e encerre a sessão ao terminar. Consulte a [documentação oficial de autenticação](https://docs.github.com/en/github-cli/github-cli/authenticating-with-github-cli).

### 2.3 Crie o SEU repositório no GitHub (navegador)

1. Acesse https://github.com/new.
2. Em Owner, selecione sua própria conta.
3. Em Repository name, digite `devops-status`.
4. Escolha a visibilidade conforme orientação do professor (GitHub Pages gratuito normalmente exige repositório público). Não publique dados pessoais.
5. Deixe desmarcada a criação de README, licença e .gitignore. O repositório deve estar vazio, pois já temos esses arquivos no projeto.
6. Clique em Create repository. Guarde o endereço que aparece, no formato `https://github.com/SEU-USUARIO/devops-status`. SEU-USUARIO é seu nome real de usuário no GitHub, não o texto literal.

### 2.4 Copie a aplicação inicial (Ubuntu/WSL)

Se ainda não criou seu projeto local, execute **uma única vez**:

```bash
cd ~
mkdir devops-status
cp -a ~/modulo-devops-11/starter/. ~/devops-status/
cd ~/devops-status
git init -b main
```

Execute cada linha separadamente. Se mkdir informar que a pasta já existe, pare antes de copiar: não copie o starter novamente sobre o seu trabalho. Use o projeto que já criou. Se você já iniciou um repositório pessoal com outro nome, mantenha-o e use seu caminho e URL reais ao longo deste guia; não crie outro.

Configure a identidade dos commits. Substitua os exemplos por seu nome e e-mail associado ao GitHub (pode usar o e-mail noreply disponibilizado nas configurações da sua conta):

```bash
git config user.name "Seu Nome"
git config user.email "SEU-EMAIL-DO-GITHUB"
```

Conecte a pasta ao seu repositório remoto vazio, identificando a conta autenticada e usando a URL real do seu repositório:

```bash
gh api user --jq .login
```

Leia o seu usuário GitHub. No navegador, copie a URL HTTPS do repositório próprio recém-criado. No comando abaixo, substitua SEU-USUARIO pelo nome que você acabou de conferir (ou cole a URL real copiada do GitHub). Não digite o exemplo literalmente.

```bash
git remote add origin https://github.com/SEU-USUARIO/devops-status.git
git remote -v
```

Confira: a URL precisa mostrar **seu usuário**, não `virgiliojr94/modulo-devops-11`. Se origin já existir, não o substitua às cegas; verifique se está correto antes de continuar. Agora registre o projeto inicial:

```bash
git status
git add .
git diff --cached --stat
```

Se a lista estiver correta, conclua:

```bash
git commit -m "chore: adiciona projeto inicial"
git push -u origin main
```

Abra o **seu** repositório no navegador e atualize a página. Você deve ver README.md, src/, scripts/, test/, package.json e AGENTS.md. Se aparecer apenas a página de repositório vazio, o push ainda não foi concluído. Em caso de erro, leia a mensagem e confirme `gh auth status` e `git remote -v`. Não tente enviar ao repositório do professor.

**Atenção:** esse primeiro push prepara o projeto, mas ainda não conclui M1. Falta realizar a branch, o PR, a revisão e o registro do marco conforme [Aula 01](aula-01/README.md).

## 3. Fluxo de TODAS as aulas

### 3.1 Abra o projeto certo e prepare sua branch

No Ubuntu/WSL, a partir da segunda sessão (ou logo após o primeiro push):

```bash
cd ~/devops-status
git status
git remote -v
```

Se houver alterações não salvas ou PR anterior pendente, termine ou registre essa pendência antes de trocar de branch. Nunca descarte alterações para forçar a atualização.

Se o marco anterior estiver integrado e o status estiver limpo:

```bash
git switch main
git pull --ff-only origin main
```

Crie uma branch (linha de trabalho separada da main) para o marco atual. Para M1, use `git switch -c docs/objetivo`. Para M2, por exemplo:

```bash
git switch -c marco/m2
```

Nos próximos marcos, substitua m2 por m3, m4 etc. Se a branch já existir, use `git switch marco/m2` (sem -c), com o nome correto. Se estiver em outro computador, primeiro clone **seu** repositório (não o do professor); por exemplo, depois de autenticar: `gh repo clone SEU-USUARIO/devops-status ~/devops-status`, substituindo SEU-USUARIO. Retome a branch correspondente se houver trabalho remoto ainda não integrado.

### 3.2 Faça o lab e depois a atividade do marco

Antes de iniciar o lab, abra o arquivo de evidência no WSL conforme o passo 3.3. Você pode deixar uma janela do WSL e o navegador do Girus abertos ao mesmo tempo.

- Abra http://localhost:8000, selecione o lab indicado na aula e siga o roteiro. O botão VERIFICAR valida a prática; a tela Parabéns confirma a conclusão daquele lab. Não envia a atividade ao GitHub.
- Ao executar o lab, copie os comandos e resultados relevantes para o seu arquivo de evidências no WSL **antes de clicar na última verificação ou sair**. Se o terminal desaparecer na tela final, você ainda terá o registro salvo. Print de conclusão é opcional e não substitui execução.
- A atividade independente é feita no seu projeto `~/devops-status`, no WSL, não no clone do professor nem no repositório temporário criado pelo lab. Para os marcos Docker use o Docker Desktop integrado ao WSL. Para M4/M5 use Node 22 no WSL conforme [instalação oficial](https://nodejs.org/pt-br/download); confira node e npm antes de começar. Para M6 use Terraform >= 1.4 no WSL conforme [instalação oficial](https://developer.hashicorp.com/terraform/install); confira a versão. O professor deve preparar essas ferramentas antes dos respectivos marcos se a máquina for restrita. Não instale tudo na primeira aula.
- M7 é a exceção: a prática Kubernetes é feita no Girus; no projeto próprio, registre as evidências e a análise pedida, sem criar um deploy do Painel de Status em Kubernetes.
- Se uma ferramenta necessária não estiver disponível no WSL, registre o impedimento e combine com o professor a execução em ambiente autorizado. Se usar um pod para a atividade independente, transfira seus arquivos não sensíveis de volta ao projeto WSL antes de sair; não dependa de credenciais no Girus. Não substitua execução real por simulação.

### 3.3 Registre as evidências enquanto executa

Evidência é um registro verificável do que você fez: comando executado, saída real, resultado esperado, resultado observado e sua explicação. Não é só um print e não é uma resposta inventada pela IA.

No Ubuntu/WSL, na sua branch, por exemplo para M2:

```bash
cd ~/devops-status
mkdir -p evidencias
nano evidencias/M2.md
```

No editor nano, cole ou escreva o conteúdo usando o [modelo de evidência](modelos/EVIDENCIA.md). Para copiar do terminal Girus, selecione a saída e use a função de copiar do terminal/navegador; cole no nano com Ctrl+Shift+V (ou botão direito, conforme o terminal). Para salvar no nano: Ctrl+O, Enter; para sair: Ctrl+X. Confira com `cat evidencias/M2.md`. Troque M2 por M1, M3 etc. em cada aula. O modelo inclui um exemplo de estrutura com campos a preencher, não resultados prontos.

Se usar imagens, salve somente as necessárias e sanitizadas em `evidencias/` (por exemplo, `evidencias/M2-container.png`), cite o arquivo no Markdown e confira se foi versionado. Para encontrar a pasta no Explorador do Windows, execute `explorer.exe .` no WSL, estando em ~/devops-status/evidencias; copie a imagem para essa pasta. Não inclua tokens, kubeconfig, state, planos, dados pessoais ou segredos. Não cole saídas que você não obteve. Registre também falhas, hipóteses e correções.

### 3.4 Envie a branch e abra o PR

No WSL, após concluir ou registrar pendências:

```bash
cd ~/devops-status
git status
git remote -v
```

Confirme que está na branch do marco (não na main) e que origin aponta para sua conta. Execute o bloco seguinte somente depois de conferir:

```bash
git --no-pager diff
git add .
git diff --cached --stat
git --no-pager diff --cached
```

Confira se só aparecem os arquivos do seu marco. Não adicione segredos nem artefatos locais proibidos; se algo indevido foi preparado, retire-o do staging com `git restore --staged CAMINHO` (substitua CAMINHO pelo arquivo), sem apagar o trabalho. Em seguida, use uma mensagem que descreva sua mudança. Exemplo para M2:

```bash
git commit -m "feat: conclui atividades do M2"
git push -u origin HEAD
```

Se estiver incompleto, use uma mensagem verdadeira, como "docs: registra pendencias do M2". O push envia a branch atual para seu GitHub. No navegador, abra **seu repositório**:

1. Clique em Pull requests → New pull request (ou Compare & pull request se aparecer).
2. Base: main, no seu repositório. Compare: a branch do marco (ex.: marco/m2). Não selecione o repositório do professor como base.
3. Confira os arquivos e mudanças; preencha o título (ex.: M2 — Linux e Docker) e a descrição conforme [modelo de PR](modelos/PR.md).
4. Clique em Create pull request. Copie o link do PR. Um PR é uma solicitação para integrar mudanças; não é ainda um merge.
5. Antes de integrar, copie a URL do PR para o arquivo de evidência, salve, faça novo commit e push na mesma branch. Em seguida, solicite revisão na área Reviewers do PR, conforme a orientação do professor. Se for outro aluno, ele precisa de acesso ao repositório; não invente revisão ou aprovação. Se não houver revisor definido, deixe o PR aberto e registre a pendência.
6. Após revisão e verificações aplicáveis, clique em Merge pull request (ou opção de merge autorizada) e confirme. Não mergeie uma atividade com CI falhando; M4 exige primeiro registrar a falha e depois corrigir. Se não concluiu, mantenha a pendência explícita.
7. Confira no navegador que a main contém os arquivos e a evidência do marco. A palavra Merged confirma a integração.

### 3.5 Evidências que surgem depois de abrir ou mergear o PR

- Antes de abrir o PR, registre o commit e as evidências disponíveis no arquivo. Deixe o campo de URL do PR/resultado posterior como pendente; nunca invente links.
- M1: use o histórico real da sua branch, por exemplo, obtido com `git --no-pager log --oneline --graph --all`, depois do primeiro commit de alteração do README. Adicione o link do PR ao arquivo, faça novo commit/push na mesma branch e, após o merge, registre a confirmação em comentário no PR.
- M4: mantenha o mesmo PR aberto durante os runs vermelho e verde. Registre os links reais em evidencias/M4.md, faça commit e push, confira que o CI final está verde e só então integre.
- M5: o deploy ocorre após o merge. Registre a URL e o run no comentário do PR já integrado; depois atualize evidencias/M5.md em uma branch de documentação e abra um PR complementar. O mesmo vale para outros resultados pós-merge que não couberam no arquivo. Trata-se de completar a evidência do mesmo marco, não de uma nova atividade ou nota. Nunca altere diretamente a main para burlar o fluxo.
Para o complemento pós-merge do M5, depois de confirmar que o PR principal foi integrado e que não há alterações locais pendentes, execute no WSL:

```bash
cd ~/devops-status
git switch main
git pull --ff-only origin main
git switch -c docs/evidencia-m5
nano evidencias/M5.md
```

Preencha somente os resultados reais do deploy. Salve e siga o passo 3.4 para commit, push e PR complementar. O link da execução que demonstrou o marco continua válido mesmo que a atualização documental dispare outra execução.

- Mantenha a referência ao PR principal no arquivo. Se a revisão ainda não tiver ocorrido, o marco está pendente, não aprovado.

### 3.6 Quando considerar o marco entregue

O marco tem arquivos exigidos, evidência real em `evidencias/Mn.md` (n é o número do marco), commits, link do PR e revisão/integração conforme orientação. Se houver pendência, informe-a. Confirme no GitHub, não apenas no terminal. Para retomar na aula seguinte, volte ao passo 3.1. O Girus não guarda seu progresso entre sessões; a pasta WSL e o GitHub guardam o projeto, salvo perda/redefinição da distro ou da máquina.

## 4. O que entregar em cada marco

| Marco | Arquivos e resultados obrigatórios | Evidência mínima conforme a aula |
| --- | --- | --- |
| [M1 — Git](aula-01/README.md) | starter no GitHub, README alterado em branch, PR revisado e integrado | evidencias/M1.md: histórico Git e link do PR/revisão/merge |
| [M2 — Linux/Docker](aula-02/README.md) | scripts/check-env.sh executável; Nginx de treino | evidencias/M2.md: script executado, docker ps, HTTP 200, logs, remoção |
| [M3 — Compose](aula-03/README.md) | compose.yaml, dois serviços, rede e volume | evidencias/M3.md: config, ps, comunicação por nome, persistência após recriação, limpeza |
| [M4 — Docker/CI](aula-04/README.md) | Dockerfile, .dockerignore, .github/workflows/ci.yml | evidencias/M4.md: imagem, HTTP 200, runs de falha e sucesso, testes preservados |
| [M5 — CD/Pages](aula-05/README.md) | .github/workflows/deploy.yml, site publicado | evidencias/M5.md: run após merge, URL, HTTP e conteúdo, diferença entre Pages e Docker |
| [M6 — Terraform](aula-06/README.md) | infra/ com HCL local, lockfile se gerado | evidencias/M6.md: fmt, validate, plan, apply, segundo plan sem mudanças e destroy; sem state/plano |
| [M7 — Kubernetes](aula-07/README.md) | análise de adoção e prática Girus | evidencias/M7.md: Deployment 2 réplicas, Service, HTTP 200, escala 4, self-healing, limpeza e análise |
| [M8 — Observabilidade](aula-08/README.md) | RUNBOOK.md e apresentação | evidencias/M8.md: HTTP 200/404, logs, métricas, incidente, recuperação, limites de traces |

Os roteiros contêm os critérios técnicos completos; a tabela não substitui a [rubrica](RUBRICA.md).

## 5. Entrega final

Envie **o link do seu repositório GitHub** e o link do GitHub Pages (quando disponível), no canal e prazo definidos pelo professor. Se o repo for privado, garanta acesso ao avaliador conforme orientação. Não envie o link do repositório do curso, nem apenas prints, nem credenciais. A modalidade individual/dupla é definida em sala.

Checklist final:

- [ ] README com instalação, teste, build, execução e limitações.
- [ ] Histórico de commits e PRs com evidências M1 a M8 ou indicação das pendências.
- [ ] Script de Linux/Docker executável e resultado registrado.
- [ ] Compose com rede, volume, persistência e limpeza.
- [ ] Dockerfile multi-stage, .dockerignore, build e HTTP 200.
- [ ] CI no PR com links de falha e sucesso; teste não removido.
- [ ] CD após merge, URL acessível ao avaliador, HTTP e conteúdo verificados.
- [ ] Terraform local com HCL, fmt, validate, plan, apply, no-op e destroy.
- [ ] Kubernetes no Girus: evidencias/M7.md, Deployment, Service, escala, self-healing, limpeza e análise.
- [ ] Runbook com sintoma, diagnóstico, hipótese, correção, validação e limites de traces.
- [ ] Nenhum token, .env, *.tfstate*, .terraform/, *.tfplan, node_modules/ ou dist/ versionado.

A demonstração final confirma autoria e compreensão: mostre o projeto, reproduza o que o professor pedir e explique suas decisões. Entrega parcial é aceita. Veja [ATIVIDADE.md](ATIVIDADE.md) e [RUBRICA.md](RUBRICA.md).

## 6. Já fez as primeiras aulas antes de receber este guia?

Não invente evidências antigas. Se você ainda tem as saídas reais, registre-as com a data correta. Se perdeu a sessão Girus, reproduza apenas as operações necessárias em ambiente autorizado e registre a nova execução. Se o seu projeto ainda não existe, comece pelo passo 2; se já existe, retome pelo passo 3. Não copie o starter novamente por cima de seus arquivos. Se já alterou arquivos dentro do clone do professor, preserve essa pasta, crie seu projeto separado e transfira apenas os arquivos de sua autoria e suas evidências, sem copiar a pasta .git do curso. Se o trabalho estiver em um lab ainda aberto, copie o conteúdo não sensível para os arquivos correspondentes no WSL antes de sair. Se já fez push para seu próprio GitHub, clone/retome esse repositório em vez de reinicializar. Registre o que está incompleto para o professor acompanhar.
