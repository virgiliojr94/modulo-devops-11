#!/usr/bin/env python3
"""Testes automatizados isolados para o instalador unificado setup.sh.

Valida os cenários de instalação nova, autorização/recusa interativa,
instalação existente, reexecução idempotente, isolamento de clusters externos,
aviso de arquitetura ARM64 e falhas de dependências usando shims isolados no
PATH, sem instalar dependências no host nem alterar o cluster real.
"""

from pathlib import Path
import json
import os
import pty
import select
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SETUP_SH = ROOT / 'setup.sh'

ALL_LAB_IDS = [
    'iteam-git',
    'linux-comandos-basicos',
    'iteam-ci-local',
    'iteam-terraform-local',
    'iteam-kubernetes',
    'iteam-observabilidade',
]

ALL_CONFIGMAPS = [
    'iteam-git-lab',
    'linux-comandos-basicos-lab',
    'iteam-ci-local-lab',
    'iteam-terraform-local-lab',
    'iteam-kubernetes-lab',
    'iteam-observabilidade-lab',
]


def write_executable(path: Path, content: str):
    path.write_text(content, encoding='utf-8')
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def build_mock_env(tmp_path: Path, **overrides):
    """Cria diretório bin/ isolado com shims stateful e utilitários POSIX básicos."""
    bin_dir = tmp_path / 'bin'
    staging_dir = tmp_path / 'staging'
    bin_dir.mkdir()
    staging_dir.mkdir()
    state_file = tmp_path / 'state.json'
    log_file = tmp_path / 'calls.log'
    log_file.write_text('', encoding='utf-8')

    state = {
        'uname_s': 'Linux',
        'uname_m': 'x86_64',
        'docker_installed': True,
        'docker_running': True,
        'git_installed': True,
        'curl_installed': True,
        'girus_installed': True,
        'kind_installed': True,
        'kubectl_installed': True,
        'kind_clusters': ['girus'],
        'contexts': ['kind-girus'],
        'current_context': 'kind-girus',
        'girus_ns_exists': True,
        'backend_exists': True,
        'applied_cms': [],
        'loaded_templates': list(ALL_LAB_IDS),
        'ui_up': True,
    }
    state.update(overrides)
    state_file.write_text(json.dumps(state), encoding='utf-8')

    # Linkar utilitários POSIX estritamente necessários para setup.sh (isolando do PATH do host)
    for util in (
        'bash', 'sh', 'awk', 'grep', 'sed', 'tr', 'wc', 'head', 'cat',
        'mktemp', 'rm', 'cp', 'df', 'dirname', 'env', 'printf', 'test', 'python3',
    ):
        found = shutil.which(util)
        if found and not (bin_dir / util).exists():
            os.symlink(found, bin_dir / util)

    write_executable(
        bin_dir / 'uname',
        f"""#!/usr/bin/env python3
import json, sys
s = json.loads(open({str(state_file)!r}).read())
arg = sys.argv[1] if len(sys.argv) > 1 else '-s'
if arg == '-s':
    print(s['uname_s'])
elif arg == '-m':
    print(s['uname_m'])
else:
    print(s['uname_s'])
""",
    )

    if state['git_installed']:
        write_executable(bin_dir / 'git', '#!/bin/sh\necho "git version 2.43.0"\n')

    if state['docker_installed']:
        write_executable(
            bin_dir / 'docker',
            f"""#!/usr/bin/env python3
import json, sys
s = json.loads(open({str(state_file)!r}).read())
if sys.argv[1:2] == ['info']:
    sys.exit(0 if s['docker_running'] else 1)
print('Docker version 27.0.0')
""",
        )

    # Criar shims de girus/kind/kubectl em staging_dir (uma única implementação para todos os cenários)
    write_executable(
        staging_dir / 'girus',
        f"""#!/usr/bin/env python3
import json, sys
sf = {str(state_file)!r}
lf = {str(log_file)!r}
args = sys.argv[1:]
with open(lf, 'a') as f:
    f.write('girus ' + ' '.join(args) + '\\n')
s = json.loads(open(sf).read())
if args[:1] == ['version']:
    print('versão do girus-cli: 0.6.1')
    sys.exit(0)
if args[:2] == ['create', 'cluster']:
    if 'girus' not in s['kind_clusters']:
        s['kind_clusters'].append('girus')
    if 'kind-girus' not in s['contexts']:
        s['contexts'].append('kind-girus')
    s['girus_ns_exists'] = True
    s['backend_exists'] = True
    open(sf, 'w').write(json.dumps(s))
    print('Cluster Girus criado')
    sys.exit(0)
sys.exit(0)
""",
    )
    write_executable(
        staging_dir / 'kind',
        f"""#!/usr/bin/env python3
import json, sys
sf = {str(state_file)!r}
lf = {str(log_file)!r}
args = sys.argv[1:]
with open(lf, 'a') as f:
    f.write('kind ' + ' '.join(args) + '\\n')
s = json.loads(open(sf).read())
if args[:2] == ['get', 'clusters']:
    for c in s['kind_clusters']:
        print(c)
    sys.exit(0)
sys.exit(1)
""",
    )
    write_executable(
        staging_dir / 'kubectl',
        f"""#!/usr/bin/env python3
import json, re, sys
sf = {str(state_file)!r}
lf = {str(log_file)!r}
args = sys.argv[1:]
with open(lf, 'a') as f:
    f.write('kubectl ' + ' '.join(args) + '\\n')
s = json.loads(open(sf).read())

if args[:2] == ['config', 'current-context']:
    if s['current_context']:
        print(s['current_context'])
        sys.exit(0)
    sys.exit(1)

if args[:2] == ['config', 'get-contexts']:
    for c in s['contexts']:
        print(c)
    sys.exit(0)

if args[:2] == ['config', 'use-context']:
    sys.stderr.write('ERROR: setup.sh must not mutate kubeconfig current-context\\n')
    sys.exit(99)

# Exigir --context kind-girus em todas as demais operações
if len(args) < 3 or args[0] != '--context' or args[1] != 'kind-girus':
    sys.stderr.write(f'ERROR: missing explicit --context kind-girus in {{args}}\\n')
    sys.exit(98)

rest = args[2:]
if rest[:2] == ['get', 'namespace'] and rest[2] == 'girus':
    sys.exit(0 if s['girus_ns_exists'] else 1)

if rest[:2] == ['get', 'deployment'] and rest[2] == 'girus-backend':
    sys.exit(0 if s['backend_exists'] else 1)

if rest[:2] == ['apply', '-f']:
    fpath = rest[2]
    text = open(fpath, encoding='utf-8').read()
    m = re.search(r'^  name:\\s*(\\S+)', text, re.M)
    if not m:
        sys.exit(1)
    cm = m.group(1)
    if cm not in s['applied_cms']:
        s['applied_cms'].append(cm)
    open(sf, 'w').write(json.dumps(s))
    print(f'configmap/{{cm}} configured')
    sys.exit(0)

if rest[:2] == ['rollout', 'restart'] or rest[:2] == ['rollout', 'status']:
    print('deployment "girus-backend" successfully rolled out')
    sys.exit(0)

if rest[:2] == ['get', 'configmap']:
    print(' '.join(s['applied_cms']))
    sys.exit(0)

if rest[:1] == ['exec'] and 'http://localhost:8080/api/v1/templates' in rest:
    payload = {{'templates': [{{'name': tid, 'title': tid}} for tid in s['loaded_templates']]}}
    print(json.dumps(payload))
    sys.exit(0)

sys.stderr.write(f'Unexpected kubectl args: {{args}}\\n')
sys.exit(1)
""",
    )

    if state['girus_installed']:
        shutil.copy2(staging_dir / 'girus', bin_dir / 'girus')
    if state['kind_installed']:
        shutil.copy2(staging_dir / 'kind', bin_dir / 'kind')
    if state['kubectl_installed']:
        shutil.copy2(staging_dir / 'kubectl', bin_dir / 'kubectl')

    installer_payload = tmp_path / 'mock_official_installer.sh'
    write_executable(
        installer_payload,
        f"""#!/usr/bin/env bash
set -euo pipefail
echo "official-installer-executed" >> {str(log_file)!r}
cp {str(staging_dir)!r}/girus {str(staging_dir)!r}/kind {str(staging_dir)!r}/kubectl {str(bin_dir)!r}/
""",
    )

    if state['curl_installed']:
        write_executable(
            bin_dir / 'curl',
            f"""#!/usr/bin/env python3
import json, shutil, sys
sf = {str(state_file)!r}
lf = {str(log_file)!r}
args = sys.argv[1:]
with open(lf, 'a') as f:
    f.write('curl ' + ' '.join(args) + '\\n')
s = json.loads(open(sf).read())
if '-o' in args:
    out_path = args[args.index('-o') + 1]
    shutil.copy2({str(installer_payload)!r}, out_path)
    sys.exit(0)
if any('localhost:8000' in a for a in args):
    sys.exit(0 if s['ui_up'] else 7)
sys.exit(0)
""",
        )

    env = {
        'PATH': str(bin_dir),
        'HOME': str(tmp_path),
        'TMPDIR': str(tmp_path),
    }
    return env, log_file, state_file


def run_setup(env: dict, args: list[str] | None = None):
    cmd = [str(SETUP_SH)] + (args or [])
    proc = subprocess.run(
        cmd,
        cwd=str(ROOT),
        env=env,
        stdin=subprocess.DEVNULL,
        text=True,
        capture_output=True,
    )
    return proc.returncode, proc.stdout, proc.stderr


def run_setup_pty(env: dict, answer: str, args: list[str] | None = None):
    """Executa setup.sh em pseudo-TTY real para testar autorização interativa [s/N]."""
    master_fd, slave_fd = pty.openpty()
    cmd = [str(SETUP_SH)] + (args or [])
    proc = subprocess.Popen(
        cmd,
        cwd=str(ROOT),
        env=env,
        stdin=slave_fd,
        stdout=slave_fd,
        stderr=slave_fd,
        close_fds=True,
    )
    os.close(slave_fd)
    output = bytearray()
    sent = False
    deadline = time.time() + 10
    while time.time() < deadline:
        r, _, _ = select.select([master_fd], [], [], 0.1)
        if r:
            try:
                chunk = os.read(master_fd, 4096)
                if not chunk:
                    break
                output.extend(chunk)
                if not sent and b'[s/N]' in output:
                    os.write(master_fd, answer.encode('utf-8'))
                    sent = True
            except OSError:
                break
        if proc.poll() is not None:
            while True:
                r2, _, _ = select.select([master_fd], [], [], 0.05)
                if not r2:
                    break
                try:
                    chunk = os.read(master_fd, 4096)
                    if not chunk:
                        break
                    output.extend(chunk)
                except OSError:
                    break
            break
    os.close(master_fd)
    rc = proc.wait(timeout=5)
    return rc, output.decode('utf-8', errors='replace')


class TestSetupScript(unittest.TestCase):
    def test_fresh_install_with_yes_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, state_file = build_mock_env(
                Path(tmp),
                girus_installed=False,
                kind_installed=False,
                kubectl_installed=False,
                kind_clusters=[],
                contexts=[],
                current_context='',
                girus_ns_exists=False,
                backend_exists=False,
            )
            rc, out, err = run_setup(env, ['--yes'])
            self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
            log = log_file.read_text(encoding='utf-8')
            self.assertIn('official-installer-executed', log)
            self.assertIn('girus create cluster --skip-browser', log)
            self.assertIn('kubectl --context kind-girus rollout restart deployment/girus-backend -n girus', log)
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(sorted(state['applied_cms']), sorted(ALL_CONFIGMAPS))

    def test_fresh_install_authorization_controls(self):
        # 1. Não interativo sem --yes deve abortar sem executar instalador
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, _ = build_mock_env(
                Path(tmp),
                girus_installed=False,
                kind_installed=False,
                kubectl_installed=False,
                kind_clusters=[],
                contexts=[],
            )
            rc, _, err = run_setup(env)
            self.assertNotEqual(rc, 0)
            self.assertIn('--yes', err)
            self.assertNotIn('official-installer-executed', log_file.read_text(encoding='utf-8'))

        # 2. Interativo respondendo 'n' deve recusar e não executar instalador
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, _ = build_mock_env(
                Path(tmp),
                girus_installed=False,
                kind_installed=False,
                kubectl_installed=False,
                kind_clusters=[],
                contexts=[],
            )
            rc, combined = run_setup_pty(env, 'n\n')
            self.assertNotEqual(rc, 0)
            self.assertIn('não autorizada', combined)
            self.assertNotIn('official-installer-executed', log_file.read_text(encoding='utf-8'))

        # 3. Interativo respondendo 's' deve autorizar e concluir
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, state_file = build_mock_env(
                Path(tmp),
                girus_installed=False,
                kind_installed=False,
                kubectl_installed=False,
                kind_clusters=[],
                contexts=[],
                current_context='',
                girus_ns_exists=False,
                backend_exists=False,
            )
            rc, combined = run_setup_pty(env, 's\n')
            self.assertEqual(rc, 0, msg=combined)
            self.assertIn('official-installer-executed', log_file.read_text(encoding='utf-8'))
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(sorted(state['applied_cms']), sorted(ALL_CONFIGMAPS))

    def test_existing_install_reuses_cluster_non_destructively(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, state_file = build_mock_env(Path(tmp))
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
            log = log_file.read_text(encoding='utf-8')
            self.assertNotIn('official-installer-executed', log)
            self.assertNotIn('girus create cluster', log)
            self.assertNotIn('delete', log)
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(sorted(state['applied_cms']), sorted(ALL_CONFIGMAPS))

    def test_idempotent_rerun(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, state_file = build_mock_env(Path(tmp))
            rc1, out1, err1 = run_setup(env)
            rc2, out2, err2 = run_setup(env)
            self.assertEqual(rc1, 0, msg=f'{out1}\n{err1}')
            self.assertEqual(rc2, 0, msg=f'{out2}\n{err2}')
            log = log_file.read_text(encoding='utf-8')
            self.assertNotIn('girus create cluster', log)
            self.assertNotIn('delete', log)
            self.assertEqual(log.count('rollout restart deployment/girus-backend'), 2)
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(sorted(state['applied_cms']), sorted(ALL_CONFIGMAPS))

    def test_external_cluster_is_never_modified(self):
        # Contexto atual aponta para cluster prod externo; setup.sh opera apenas em --context kind-girus
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, _ = build_mock_env(
                Path(tmp),
                contexts=['arn:aws:eks:us-east-1:123:cluster/prod', 'kind-girus'],
                current_context='arn:aws:eks:us-east-1:123:cluster/prod',
            )
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'{out}\n{err}')
            log = log_file.read_text(encoding='utf-8')
            self.assertNotIn('use-context', log)
            self.assertNotIn('cluster/prod', log)
            self.assertIn('Contexto atual do kubectl', out)

        # Cluster Kind chamado 'girus' sem namespace 'girus' NÃO pode ser modificado
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, _ = build_mock_env(
                Path(tmp),
                girus_ns_exists=False,
            )
            rc, _, err = run_setup(env)
            self.assertNotEqual(rc, 0)
            self.assertIn('não possui o namespace', err)
            log = log_file.read_text(encoding='utf-8')
            self.assertNotIn('apply -f', log)
            self.assertNotIn('delete', log)

    def test_dependency_and_verification_failures(self):
        cases = [
            ({'docker_installed': False}, 'docker'),
            ({'docker_running': False}, 'daemon'),
            ({'git_installed': False}, 'git'),
            ({'curl_installed': False}, 'curl'),
            ({'kind_installed': False}, 'kind'),
            ({'kubectl_installed': False}, 'kubectl'),
            ({'uname_s': 'MINGW64_NT-10.0'}, 'WSL2'),
            ({'loaded_templates': ALL_LAB_IDS[:-1]}, 'iteam-observabilidade'),
        ]
        for overrides, expected_text in cases:
            with self.subTest(overrides=overrides):
                with tempfile.TemporaryDirectory() as tmp:
                    env, _, _ = build_mock_env(Path(tmp), **overrides)
                    rc, _, err = run_setup(env)
                    self.assertNotEqual(rc, 0, msg=f'Esperava falha para {overrides}')
                    self.assertIn(expected_text, err, msg=f'stderr={err}')

    def test_arm64_emits_compatibility_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, _, _ = build_mock_env(Path(tmp), uname_s='Darwin', uname_m='arm64')
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'{out}\n{err}')
            self.assertIn('linux/amd64', err)
            self.assertIn('arm64', err)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
