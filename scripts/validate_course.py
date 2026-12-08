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
    'iteam-ci-local',
    'iteam-terraform-local',
    'iteam-kubernetes',
    'iteam-observabilidade',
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

linux_license = root / 'girus/labs/linux-comandos-basicos/LICENSE'
require(linux_license.is_file(), 'Cópia integral da GPL-3.0 ausente em girus/labs/linux-comandos-basicos/LICENSE')
if linux_license.is_file():
    lic_text = linux_license.read_text(encoding='utf-8')
    require('GNU GENERAL PUBLIC LICENSE' in lic_text and 'Version 3' in lic_text, 'LICENSE em linux-comandos-basicos deve conter GPL v3')

linux_raw = (root / 'girus/labs/linux-comandos-basicos/lab.yaml').read_text(encoding='utf-8')
require('GPL-3.0' in linux_raw and '2026-12-08' in linux_raw, 'linux-comandos-basicos/lab.yaml deve conter aviso GPL-3.0 e data da modificação')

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
            require(cmd_count > 0, f'Tarefa sem nenhum comando copiável Classe B: {path.parent.name} T{t_idx}')
            for tip_idx, tip in enumerate(task.get('tips') or [], 1):
                check_plain_text(tip.get('title', ''), f'{path.parent.name}.tasks[{t_idx}].tips[{tip_idx}].title')
            for check in task['validation']:
                require(all(check.get(k) for k in ('command', 'expectedOutput', 'errorMessage')), str(path))
        if inner['name'] in ('iteam-git', 'iteam-terraform-local'):
            require(inner.get('privileged') is False, f'{inner["name"]} deve usar privileged: false')
        if inner['name'] == 'iteam-kubernetes':
            require(inner.get('privileged') is True, 'iteam-kubernetes deve declarar privileged: true')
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
