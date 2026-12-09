from decimal import Decimal
import os
from pathlib import Path
import re
import subprocess
import sys
import yaml

root = Path(__file__).resolve().parents[1]
errors = []

EXPECTED_LABS = {
    'iteam-git',
    'linux-comandos-basicos',
    'docker-fundamentos',
    'docker-fundamentos-redes',
    'docker-volumes',
    'docker-compose',
    'iteam-ci-local',
    'iteam-terraform-local',
    'kubernetes-fundamentos',
    'iteam-kubernetes',
    'iteam-observabilidade',
}

GPL_PATCHED_LABS = (
    'linux-comandos-basicos',
    'docker-fundamentos',
    'docker-fundamentos-redes',
    'docker-volumes',
    'docker-compose',
    'kubernetes-fundamentos',
)

NON_PRIVILEGED_LABS = {
    'iteam-git',
    'iteam-ci-local',
    'iteam-terraform-local',
    'iteam-kubernetes',
    'iteam-observabilidade',
    'kubernetes-fundamentos',
}

DOCKER_PRIVILEGED_LABS = {
    'docker-fundamentos',
    'docker-fundamentos-redes',
    'docker-volumes',
    'docker-compose',
}


def require(ok, message):
    if not ok:
        errors.append(message)


for n in ('01', '02', '03', '04', '05', '06', '07', '08'):
    require((root / f'aula-{n}/README.md').is_file(), f'Aula {n} ausente')

readme = (root / 'README.md').read_text(encoding='utf-8')
hours = re.findall(r'^\| \[\d{2}\].*?\| (\d+) \|', readme, re.M)
require(
    len(hours) == 8 and sum(map(int, hours)) == 32,
    f'Trilha não totaliza 32h (encontrado: {hours})',
)

rubric = (root / 'RUBRICA.md').read_text(encoding='utf-8')
points = re.findall(r'^\| (?:M[1-8]|DOC) \|.*?\| (\d+,\d+) \|', rubric, re.M)
require(
    len(points) == 9 and sum(Decimal(p.replace(',', '.')) for p in points) == Decimal('10.0'),
    f'Rubrica não totaliza 10,0 pontos (encontrado: {points})',
)

for f in root.rglob('*.md'):
    if '.git' in f.parts:
        continue
    text = f.read_text(encoding='utf-8')
    for link in re.findall(r'\[[^\]]+\]\(([^)]+)\)', text):
        if '://' in link or link.startswith('#'):
            continue
        require((f.parent / link.split('#')[0]).exists(), f'Link quebrado: {f.relative_to(root)} -> {link}')

girus_doc = (root / 'GIRUS.md').read_text(encoding='utf-8')
require('https://github.com/linuxtips/girus' not in girus_doc, 'GIRUS.md ainda referencia URL 404 linuxtips/girus')
require('https://github.com/badtuxx/girus-cli' in girus_doc, 'GIRUS.md deve referenciar badtuxx/girus-cli')
require('https://github.com/badtuxx/girus-labs' in girus_doc, 'GIRUS.md deve referenciar badtuxx/girus-labs')

girus_readme = (root / 'girus/README.md').read_text(encoding='utf-8')
require('girus create lab -f' in girus_readme, 'girus/README.md deve documentar girus create lab -f')
require('rollout restart deployment/girus-backend' in girus_readme, 'girus/README.md deve documentar restart do backend')
require('girus/labs/iteam-*/lab.yaml' in girus_readme, 'girus/README.md deve desinstalar apenas girus/labs/iteam-*/lab.yaml')
require('kubectl delete -f girus/labs/ -R' not in girus_readme.split('Não execute')[0], 'girus/README.md não deve instruir kubectl delete -f girus/labs/ -R')

for doc_name in ('README.md', 'PROFESSOR.md', 'FONTES.md', 'aula-07/README.md'):
    doc_text = (root / doc_name).read_text(encoding='utf-8').lower()
    require('em preparação' not in doc_text, f'{doc_name} ainda contém referência a slides em preparação')

aula07 = (root / 'aula-07/README.md').read_text(encoding='utf-8')
require('70 minutos' in aula07 and '10 minutos' in aula07 and '160 minutos' in aula07, 'aula-07/README.md deve alinhar 70 min teoria, 10 min preparação e 160 min prática')

for gpl_lab in GPL_PATCHED_LABS:
    gpl_license = root / f'girus/labs/{gpl_lab}/LICENSE'
    require(gpl_license.is_file(), f'Cópia integral da GPL-3.0 ausente em girus/labs/{gpl_lab}/LICENSE')
    if gpl_license.is_file():
        lic_text = gpl_license.read_text(encoding='utf-8')
        require('GNU GENERAL PUBLIC LICENSE' in lic_text and 'Version 3' in lic_text, f'LICENSE em {gpl_lab} deve conter GPL v3')
    gpl_raw = (root / f'girus/labs/{gpl_lab}/lab.yaml').read_text(encoding='utf-8')
    require('GPL-3.0' in gpl_raw and '2026-12-08' in gpl_raw, f'{gpl_lab}/lab.yaml deve conter aviso GPL-3.0 e data da modificação')

labs = sorted((root / 'girus/labs').glob('*/lab.yaml'))
found_lab_names = {p.parent.name for p in labs}
require(
    found_lab_names == EXPECTED_LABS,
    f'Conjunto de labs divergente. Esperado={sorted(EXPECTED_LABS)}, encontrado={sorted(found_lab_names)}',
)

PLAIN_TEXT_FORBIDDEN_RE = re.compile(r'(`|\*\*|__|</?[a-zA-Z][^>]*>)')
STEP_COMMAND_ONLY_RE = re.compile(r'^`[^`]+`$')
PLACEHOLDER_RE = re.compile(r'\[(PID|nome|padrão|url|arquivo)\]', re.IGNORECASE)
BARE_NON_CMD_RE = re.compile(r'^(/|\.|-[a-zA-Z0-9]|[^\s]+\.(md|txt|js|tf|ya?ml)$)')


def has_bang_in_double_quotes(cmd: str) -> bool:
    in_sq = False
    in_dq = False
    esc = False
    for ch in cmd:
        if esc:
            esc = False
            continue
        if ch == '\\' and not in_sq:
            esc = True
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
            continue
        if ch == '"' and not in_sq:
            in_dq = not in_dq
            continue
        if ch == '!' and in_dq:
            return True
    return False


def check_plain_text(value, label):
    require(
        isinstance(value, str) and not PLAIN_TEXT_FORBIDDEN_RE.search(value),
        f'Campo renderizado como texto puro contém Markdown/HTML/crase: {label}',
    )


for path in labs:
    try:
        raw = path.read_text(encoding='utf-8')
        outer = yaml.safe_load(raw)
        inner = yaml.safe_load(outer['data']['lab.yaml'])
        require('kind: ConfigMap' in raw and 'app: girus-lab-template' in raw, f'Compatibilidade AddLabFromFile falhou: {path}')
        lines = raw.splitlines()
        lab_idx = next(i for i, line in enumerate(lines) if 'lab.yaml:' in line)
        head_block = '\n'.join(lines[lab_idx:lab_idx + 11])
        require('name:' in head_block and 'title:' in head_block, f'Cabeçalho lab.yaml fora das 10 linhas esperadas pelo CLI: {path}')
        require(outer['kind'] == 'ConfigMap' and outer['metadata']['namespace'] == 'girus', str(path))
        require(outer['metadata']['labels']['app'] == 'girus-lab-template', str(path))
        require(inner['name'] == path.parent.name and bool(inner['tasks']), str(path))
        require(bool(inner.get('title')) and bool(inner.get('image')), f'Metadados incompletos: {path}')
        check_plain_text(inner.get('title', ''), f'{path.parent.name}.title')
        check_plain_text(inner.get('description', ''), f'{path.parent.name}.description')
        for t_idx, task in enumerate(inner['tasks'], 1):
            require(bool(task.get('steps')) and bool(task.get('validation')), f'Tarefa incompleta: {path} -> {task.get("name")}')
            check_plain_text(task.get('name', ''), f'{path.parent.name}.tasks[{t_idx}].name')
            check_plain_text(task.get('description', ''), f'{path.parent.name}.tasks[{t_idx}].description')
            cmd_count = 0
            for s_idx, step in enumerate(task['steps'], 1):
                require(isinstance(step, str) and bool(step.strip()), f'Step vazio: {path.parent.name} T{t_idx} S{s_idx}')
                if '`' in step:
                    stripped = step.strip()
                    require(
                        bool(STEP_COMMAND_ONLY_RE.match(stripped)),
                        f'Step viola contrato Girus renderStep (crase misturada com texto/múltiplas crases/fence): {path.parent.name} T{t_idx} S{s_idx}: {step!r}',
                    )
                    if STEP_COMMAND_ONLY_RE.match(stripped):
                        cmd = stripped[1:-1].strip()
                        cmd_count += 1
                        require(bool(cmd), f'Comando vazio entre crases: {path.parent.name} T{t_idx} S{s_idx}')
                        require('\n' not in cmd, f'Comando copiável multilinha em {path.parent.name} T{t_idx} S{s_idx}: use escape \\\\n em YAML')
                        require(
                            not PLACEHOLDER_RE.search(cmd),
                            f'Placeholder literal em comando copiável: {path.parent.name} T{t_idx} S{s_idx}: {cmd!r}',
                        )
                        first_tok = cmd.split()[0]
                        require(
                            not BARE_NON_CMD_RE.match(first_tok),
                            f'Trecho copiável não parece comando executável: {path.parent.name} T{t_idx} S{s_idx}: {cmd!r}',
                        )
                        syn = subprocess.run(['bash', '-n', '-c', cmd], capture_output=True, text=True)
                        require(
                            syn.returncode == 0,
                            f'Sintaxe bash inválida em comando copiável {path.parent.name} T{t_idx} S{s_idx}: {syn.stderr.strip()}',
                        )
                        require(
                            not has_bang_in_double_quotes(cmd),
                            f'Exclamação (!) dentro de aspas duplas dispara history expansion no Bash interativo em {path.parent.name} T{t_idx} S{s_idx}: {cmd!r}',
                        )
                else:
                    require(
                        step.count('~') < 2,
                        f'Múltiplos tiles (~) em passo explicativo disparam strikethrough no marked() em {path.parent.name} T{t_idx} S{s_idx}: use &#126;',
                    )
            require(cmd_count > 0, f'Tarefa sem nenhum comando copiável Classe B: {path.parent.name} T{t_idx}')
            for tip_idx, tip in enumerate(task.get('tips') or [], 1):
                check_plain_text(tip.get('title', ''), f'{path.parent.name}.tasks[{t_idx}].tips[{tip_idx}].title')
            for check in task['validation']:
                require(all(check.get(k) for k in ('command', 'expectedOutput', 'errorMessage')), str(path))
                require('expectedExpression' not in check, f'Campo expectedExpression não suportado pelo girus-backend em {path.parent.name} T{t_idx}')
                require('`' not in str(check.get('expectedOutput', '')), f'expectedOutput não pode conter crases em {path.parent.name} T{t_idx}')
                vsyn = subprocess.run(['sh', '-n', '-c', str(check.get('command', ''))], capture_output=True, text=True)
                require(vsyn.returncode == 0, f'Sintaxe sh inválida no validador de {path.parent.name} T{t_idx}: {vsyn.stderr.strip()}')
        if inner['name'] in NON_PRIVILEGED_LABS:
            require(inner.get('privileged') is False, f'{inner["name"]} deve usar privileged: false')
        if inner['name'] in DOCKER_PRIVILEGED_LABS:
            require(inner.get('privileged') is True, f'{inner["name"]} deve declarar privileged: true')
    except (ValueError, KeyError, TypeError, StopIteration, yaml.YAMLError) as ex:
        errors.append(f'{path}: {ex}')

for p in ('Dockerfile', 'compose.yaml', '.github/workflows/ci.yml', '.github/workflows/deploy.yml', 'infra/main.tf'):
    require(not (root / 'starter' / p).exists(), f'Gabarito indevido em starter/: {p}')
require((root / 'starter/package-lock.json').is_file(), 'Lockfile ausente em starter/')

smoke = (root / 'modelos/SMOKE-TEST.md').read_text(encoding='utf-8')
require('BLOCKED' in smoke, 'modelos/SMOKE-TEST.md deve preservar status BLOCKED até homologação real')

setup_sh = root / 'setup.sh'
require(setup_sh.is_file() and os.access(setup_sh, os.X_OK), 'setup.sh deve existir na raiz e ser executável')

if errors:
    print('\n'.join(errors))
    sys.exit(1)

print(f'OK: 8 aulas/32h, rubrica 10,0, links locais, {len(labs)} ConfigMaps válidos, starter sem gabarito.')
