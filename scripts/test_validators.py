#!/usr/bin/env python3
"""Testes de regressão positivos e negativos dos validadores em girus/labs/.

Extrai os comandos reais de `validation[].command` diretamente dos ConfigMaps,
executa-os em diretórios temporários isolados capturando códigos de saída reais
e verifica ausência de falsos positivos (estados iniciais, erros suprimidos,
arquivos residuais e transições de estado).

Não executa Girus, Docker, Terraform ou Kubernetes reais (homologação funcional
permanece BLOCKED até execução em ambiente com Girus instalado).
"""

from pathlib import Path
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_lab(lab_name: str) -> dict:
    path = ROOT / 'girus' / 'labs' / lab_name / 'lab.yaml'
    outer = yaml.safe_load(path.read_text(encoding='utf-8'))
    return yaml.safe_load(outer['data']['lab.yaml'])


def run_validator(command: str, *, cwd: Path, env: dict | None = None, replacements: dict[str, str] | None = None):
    cmd = command
    if replacements:
        for old, new in replacements.items():
            cmd = cmd.replace(old, new)
    run_env = os.environ.copy()
    if env:
        run_env.update(env)
    proc = subprocess.run(
        ['/bin/sh', '-c', cmd],
        cwd=str(cwd),
        env=run_env,
        text=True,
        capture_output=True,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def write_executable(path: Path, content: str):
    path.write_text(content, encoding='utf-8')
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


class TestIteamGitValidators(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = load_lab('iteam-git')
        cls.t1_cmd = cls.lab['tasks'][0]['validation'][0]['command']
        cls.t2_cmd = cls.lab['tasks'][1]['validation'][0]['command']

    def test_git_positive_and_negative(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / 'iteam-git'
            repl = {'/tmp/iteam-git': str(repo)}

            # T1 NEGATIVO: diretório inexistente
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: repo inicializado sem commit
            repo.mkdir()
            subprocess.run(['git', '-C', str(repo), 'init', '-b', 'master'], check=True, capture_output=True)
            subprocess.run(['git', '-C', str(repo), 'config', 'user.name', 'Aluno Lab'], check=True)
            subprocess.run(['git', '-C', str(repo), 'config', 'user.email', 'aluno@example.invalid'], check=True)
            (repo / 'README.md').write_text('# Teste\n', encoding='utf-8')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: commit na branch errada (master em vez de main)
            subprocess.run(['git', '-C', str(repo), 'add', 'README.md'], check=True)
            subprocess.run(['git', '-C', str(repo), 'commit', '-m', 'chore: init'], check=True, capture_output=True)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 POSITIVO: branch main com README.md commitado
            subprocess.run(['git', '-C', str(repo), 'branch', '-M', 'main'], check=True)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: sem branch feature/documentacao
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: merge fast-forward (sem merge commit)
            subprocess.run(['git', '-C', str(repo), 'checkout', '-b', 'feature/documentacao'], check=True, capture_output=True)
            (repo / 'README.md').write_text('# Teste\nlinha 2\n', encoding='utf-8')
            subprocess.run(['git', '-C', str(repo), 'add', 'README.md'], check=True)
            subprocess.run(['git', '-C', str(repo), 'commit', '-m', 'docs: linha 2'], check=True, capture_output=True)
            subprocess.run(['git', '-C', str(repo), 'checkout', 'main'], check=True, capture_output=True)
            subprocess.run(['git', '-C', str(repo), 'merge', '--ff-only', 'feature/documentacao'], check=True, capture_output=True)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # Reset para pai e fazer merge --no-ff real
            subprocess.run(['git', '-C', str(repo), 'reset', '--hard', 'HEAD~1'], check=True, capture_output=True)
            subprocess.run(['git', '-C', str(repo), 'merge', '--no-ff', '-m', 'merge docs', 'feature/documentacao'], check=True, capture_output=True)

            # T2 POSITIVO: merge commit (--no-ff) com branch preservada
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')


class TestIteamCiLocalValidators(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = load_lab('iteam-ci-local')
        cls.t1_cmd = cls.lab['tasks'][0]['validation'][0]['command']
        cls.t2_cmd = cls.lab['tasks'][1]['validation'][0]['command']

    def test_ci_local_positive_and_negative(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            proj = tmp_path / 'iteam-ci'
            repl = {'/tmp/iteam-ci': str(proj)}

            # T1 NEGATIVO: estado inicial vazio
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            shutil.copytree(ROOT / 'starter', proj)

            # T1 NEGATIVO: dist/index.html residual mas src/status.js quebrado
            subprocess.run(['npm', 'run', 'build'], cwd=str(proj), check=True, capture_output=True)
            orig_status = (proj / 'src' / 'status.js').read_text(encoding='utf-8')
            broken_status = orig_status.replace('Math.round(items.filter(item => item.operational).length / items.length * 100)', '0')
            (proj / 'src' / 'status.js').write_text(broken_status, encoding='utf-8')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # Restaura status.js e conclui build/testes reais
            (proj / 'src' / 'status.js').write_text(orig_status, encoding='utf-8')
            subprocess.run(['npm', 'ci'], cwd=str(proj), check=True, capture_output=True)
            subprocess.run(['npm', 'test'], cwd=str(proj), check=True, capture_output=True)
            subprocess.run(['npm', 'run', 'build'], cwd=str(proj), check=True, capture_output=True)

            # T1 POSITIVO
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO (falso positivo anterior): logo após T1 sem falha controlada registrada
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: ci-falha.rc = 0 (falso código de sucesso)
            (proj / 'ci-falha.log').write_text('fail 2\n', encoding='utf-8')
            (proj / 'ci-falha.rc').write_text('0\n', encoding='utf-8')
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: ci-falha.rc != 0 mas log sem falha real
            (proj / 'ci-falha.log').write_text('pass 4\nfail 0\n', encoding='utf-8')
            (proj / 'ci-falha.rc').write_text('1\n', encoding='utf-8')
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # Falha real executada no starter
            (proj / 'src' / 'status.js').write_text(broken_status, encoding='utf-8')
            fail_proc = subprocess.run(['npm', 'test'], cwd=str(proj), text=True, capture_output=True)
            self.assertNotEqual(fail_proc.returncode, 0)
            (proj / 'ci-falha.log').write_text(fail_proc.stdout + fail_proc.stderr, encoding='utf-8')
            (proj / 'ci-falha.rc').write_text(f'{fail_proc.returncode}\n', encoding='utf-8')

            # T2 NEGATIVO: falha registrada mas implementação ainda quebrada
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: Math.round em comentário mas teste ainda falhando
            (proj / 'src' / 'status.js').write_text('// Math.round\n' + broken_status, encoding='utf-8')
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 POSITIVO: restauração real com npm test passando
            (proj / 'src' / 'status.js').write_text(orig_status, encoding='utf-8')
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # Fallback Docker (sem node no PATH): erro real do daemon (rc=125) não é suprimido
            bin_dir = tmp_path / 'no-node-bin'
            bin_dir.mkdir()
            for util in ('test', 'grep', 'tr', 'sh', 'echo', 'env'):
                found = shutil.which(util)
                if found:
                    os.symlink(found, bin_dir / util)
            write_executable(
                bin_dir / 'docker',
                '#!/bin/sh\necho "Cannot connect to the Docker daemon" >&2\nexit 125\n',
            )
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env={'PATH': str(bin_dir)}, replacements=repl)
            self.assertEqual(rc, 125)
            self.assertNotEqual(out, 'ITEAM_OK')


class TestIteamTerraformLocalValidators(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = load_lab('iteam-terraform-local')
        cls.t1_cmd = cls.lab['tasks'][0]['validation'][0]['command']
        cls.t2_cmd = cls.lab['tasks'][1]['validation'][0]['command']
        cls.t3_cmd = cls.lab['tasks'][2]['validation'][0]['command']

    def _make_tf_shim(self, bin_dir: Path, state_file: Path):
        shim = bin_dir / 'terraform'
        write_executable(
            shim,
            f"""#!/usr/bin/env python3
import json, sys
cfg = json.loads(open({str(state_file)!r}).read())
args = sys.argv[1:]
if args[:1] == ['fmt']:
    sys.exit(cfg['fmt_rc'])
if args[:1] == ['validate']:
    sys.exit(cfg['validate_rc'])
if args[:2] == ['state', 'list']:
    if cfg['state_rc'] != 0:
        sys.stderr.write('terraform state error\\n')
        sys.exit(cfg['state_rc'])
    for item in cfg['state_items']:
        print(item)
    sys.exit(0)
if args[:1] == ['plan']:
    sys.exit(cfg['plan_rc'])
sys.exit(1)
""",
        )

    def test_terraform_positive_and_negative(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            tf_dir = tmp_path / 'iteam-tf'
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            state_cfg = tmp_path / 'tf_mock.json'
            self._make_tf_shim(bin_dir, state_cfg)
            env = {'PATH': f"{bin_dir}:{os.environ['PATH']}"}
            repl = {'/tmp/iteam-tf': str(tf_dir)}

            def set_cfg(**kwargs):
                base = {'fmt_rc': 0, 'validate_rc': 0, 'state_rc': 0, 'state_items': [], 'plan_rc': 0}
                base.update(kwargs)
                state_cfg.write_text(json.dumps(base), encoding='utf-8')

            set_cfg()
            # T1 NEGATIVO: diretório vazio
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            tf_dir.mkdir()
            (tf_dir / 'main.tf').write_text('terraform { required_version = ">= 1.4.0" }\nresource "terraform_data" "lab" { input = "iteam" }\n', encoding='utf-8')

            # T1 NEGATIVO: fmt falha (exit 3)
            set_cfg(fmt_rc=3)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: validate falha (exit 1)
            set_cfg(validate_rc=1)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 POSITIVO
            set_cfg()
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: sem terraform.tfstate
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T3 NEGATIVO (estado inicial antes de apply)
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # Apply realizado (serial 1)
            (tf_dir / 'terraform.tfstate').write_text('{"version": 4, "serial": 1, "resources": [{}]}\n', encoding='utf-8')

            # T2 NEGATIVO: drift (plan -detailed-exitcode retorna 2)
            set_cfg(state_items=['terraform_data.lab'], plan_rc=2)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: erro no terraform state list (não suprimido)
            set_cfg(state_rc=1, plan_rc=0)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 POSITIVO
            set_cfg(state_items=['terraform_data.lab'], plan_rc=0)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # T3 NEGATIVO: recurso ainda presente (antes do destroy)
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T3 NEGATIVO: serial 1 sem transição de destroy
            set_cfg(state_items=[])
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T3 NEGATIVO: destroy feito (serial 2), mas terraform state list retorna erro
            (tf_dir / 'terraform.tfstate').write_text('{"version": 4, "serial": 2, "resources": []}\n', encoding='utf-8')
            set_cfg(state_rc=1)
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T3 POSITIVO: serial >= 2, state vazio e nenhum arquivo residual criado
            set_cfg(state_items=[])
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')
            self.assertFalse((tf_dir / 'state-list.txt').exists())


class TestIteamObservabilidadeValidators(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = load_lab('iteam-observabilidade')
        cls.t1_cmd = cls.lab['tasks'][0]['validation'][0]['command']
        cls.t2_cmd = cls.lab['tasks'][1]['validation'][0]['command']

    def _make_shims(self, bin_dir: Path, cfg_file: Path):
        write_executable(
            bin_dir / 'docker',
            f"""#!/usr/bin/env python3
import json, sys
cfg = json.loads(open({str(cfg_file)!r}).read())
args = sys.argv[1:]
if cfg['docker_rc'] != 0:
    sys.stderr.write('Cannot connect to the Docker daemon\\n')
    sys.exit(cfg['docker_rc'])
if args[:1] == ['inspect']:
    fmt = args[2] if len(args) > 2 else ''
    if 'Running' in fmt:
        print(cfg['running'])
        sys.exit(0)
    if 'FinishedAt' in fmt:
        print(cfg['finished_at'])
        sys.exit(0)
if args[:1] == ['logs']:
    print(cfg['logs'])
    sys.exit(0)
sys.exit(1)
""",
        )
        write_executable(
            bin_dir / 'curl',
            f"""#!/usr/bin/env python3
import json, sys
cfg = json.loads(open({str(cfg_file)!r}).read())
if cfg['curl_rc'] != 0:
    sys.stderr.write('curl: connection refused\\n')
    sys.exit(cfg['curl_rc'])
sys.stdout.write(str(cfg['http_code']))
sys.exit(0)
""",
        )

    def test_observabilidade_positive_and_negative(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            cfg_file = tmp_path / 'obs_mock.json'
            self._make_shims(bin_dir, cfg_file)
            env = {'PATH': f"{bin_dir}:{os.environ['PATH']}"}

            def set_cfg(**kwargs):
                base = {
                    'docker_rc': 0,
                    'running': 'true',
                    'finished_at': '0001-01-01T00:00:00Z',
                    'logs': '127.0.0.1 - - "GET / HTTP/1.1" 200 615\n127.0.0.1 - - "GET /inexistente-iteam HTTP/1.1" 404 153',
                    'curl_rc': 0,
                    'http_code': '200',
                }
                base.update(kwargs)
                cfg_file.write_text(json.dumps(base), encoding='utf-8')

            # T1 NEGATIVO: docker daemon indisponível
            set_cfg(docker_rc=1)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: sem 404 nos logs
            set_cfg(logs='127.0.0.1 - - "GET / HTTP/1.1" 200 615')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: HTTP 500 na raiz
            set_cfg(http_code='500')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 POSITIVO
            set_cfg()
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO (regressão de falso positivo!): container nunca parado (FinishedAt=0001-...)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: container parado (Running=false)
            set_cfg(running='false', finished_at='2026-12-08T15:00:00Z', curl_rc=7)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 POSITIVO: recuperado após parada real + HTTP 200
            set_cfg(running='true', finished_at='2026-12-08T15:00:00Z', http_code='200')
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')


class TestIteamKubernetesValidators(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = load_lab('iteam-kubernetes')
        cls.t1_cmd = cls.lab['tasks'][0]['validation'][0]['command']
        cls.t2_cmd = cls.lab['tasks'][1]['validation'][0]['command']
        cls.t3_cmd = cls.lab['tasks'][2]['validation'][0]['command']
        cls.t4_cmd = cls.lab['tasks'][3]['validation'][0]['command']

    def _make_shims(self, bin_dir: Path, cfg_file: Path):
        write_executable(
            bin_dir / 'kubectl',
            f"""#!/usr/bin/env python3
import json, sys
cfg = json.loads(open({str(cfg_file)!r}).read())
args = sys.argv[1:]
if cfg['cluster_down']:
    sys.stderr.write('Unable to connect to the server: dial tcp 127.0.0.1:6443: connect: connection refused\\n')
    sys.exit(1)

if args == ['config', 'current-context']:
    print(cfg['context'])
    sys.exit(0)

if args == ['get', 'namespaces']:
    print('default\\nkube-system')
    sys.exit(0)

if args == ['get', 'namespace', 'girus']:
    if cfg['girus_ns_exists']:
        print('girus Active')
        sys.exit(0)
    sys.stderr.write('Error from server (NotFound): namespaces "girus" not found\\n')
    sys.exit(1)

if args == ['get', 'namespace', 'iteam-k8s']:
    if cfg['ns_exists']:
        print('iteam-k8s Active')
        sys.exit(0)
    sys.stderr.write(cfg['ns_missing_err'] + '\\n')
    sys.exit(1)

if args == ['get', 'nodes', '-o', 'name']:
    for n in cfg['nodes']:
        print(n)
    sys.exit(0)

if args[:2] == ['get', 'nodes']:
    print(cfg['node_ip'])
    sys.exit(0)

if '-n' in args and 'iteam-k8s' in args:
    if not cfg['ns_exists']:
        sys.stderr.write('Error from server (NotFound): namespaces "iteam-k8s" not found\\n')
        sys.exit(1)
    joined = ' '.join(args)
    if 'get deployment nginx-app' in joined:
        if not cfg['deploy_exists']:
            sys.stderr.write('Error from server (NotFound): deployments.apps "nginx-app" not found\\n')
            sys.exit(1)
        if 'containers[0].image' in joined:
            print(cfg['image'])
        elif 'matchLabels.app' in joined:
            print(cfg['selector'])
        elif 'spec.replicas' in joined:
            print(cfg['spec_replicas'])
        elif 'status.readyReplicas' in joined:
            print(cfg['ready_replicas'])
        sys.exit(0)
    if 'get service nginx-service' in joined:
        if not cfg['svc_exists']:
            sys.stderr.write('Error from server (NotFound): services "nginx-service" not found\\n')
            sys.exit(1)
        if 'ports[0].port' in joined:
            print(cfg['svc_port'])
        elif 'selector.app' in joined:
            print(cfg['svc_selector'])
        elif 'nodePort' in joined:
            print(cfg['node_port'])
        sys.exit(0)
    if 'get endpoints nginx-service' in joined:
        print(' '.join(cfg['endpoints']))
        sys.exit(0)
    if 'get pods' in joined:
        for p in cfg['running_pods']:
            print(p)
        sys.exit(0)

sys.stderr.write(f'Unexpected kubectl args: {{args}}\\n')
sys.exit(1)
""",
        )
        write_executable(
            bin_dir / 'curl',
            f"""#!/usr/bin/env python3
import json, sys
cfg = json.loads(open({str(cfg_file)!r}).read())
if cfg['curl_rc'] != 0:
    sys.stderr.write('curl: (22) HTTP error\\n')
    sys.exit(cfg['curl_rc'])
print(cfg['http_body'])
sys.exit(0)
""",
        )

    def test_kubernetes_state_transitions(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            k8s_dir = tmp_path / 'iteam-k8s'
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            cfg_file = tmp_path / 'k8s_mock.json'
            self._make_shims(bin_dir, cfg_file)
            env = {'PATH': f"{bin_dir}:{os.environ['PATH']}"}
            repl = {'/tmp/iteam-k8s': str(k8s_dir)}

            def set_cfg(**kwargs):
                base = {
                    'cluster_down': False,
                    'context': 'kind-kind',
                    'nodes': ['node/kind-control-plane'],
                    'girus_ns_exists': False,
                    'ns_exists': False,
                    'ns_missing_err': 'Error from server (NotFound): namespaces "iteam-k8s" not found',
                    'deploy_exists': False,
                    'image': 'nginx:alpine',
                    'selector': 'nginx-app',
                    'spec_replicas': '2',
                    'ready_replicas': '2',
                    'svc_exists': False,
                    'svc_port': '80',
                    'svc_selector': 'nginx-app',
                    'node_port': '30080',
                    'node_ip': '172.18.0.2',
                    'endpoints': ['10.244.0.10', '10.244.0.11'],
                    'running_pods': ['nginx-app-aaa', 'nginx-app-bbb'],
                    'curl_rc': 0,
                    'http_body': '<html><title>Welcome to nginx!</title></html>',
                }
                base.update(kwargs)
                cfg_file.write_text(json.dumps(base), encoding='utf-8')

            # T4 NEGATIVO (estado inicial limpo, antes da prática existir!): NÃO pode dar falso positivo!
            set_cfg(ns_exists=False)
            rc, out, _ = run_validator(self.t4_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: namespace inexistente
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: contexto externo (não kind-*) deve ser rejeitado
            k8s_dir.mkdir()
            (k8s_dir / 'replicas-inicial.txt').write_text('2\n', encoding='utf-8')
            set_cfg(context='prod-eks', ns_exists=True, deploy_exists=True, spec_replicas='2', ready_replicas='2')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: cluster Girus do host (com namespace girus) deve ser rejeitado
            set_cfg(context='kind-girus', girus_ns_exists=True, ns_exists=True, deploy_exists=True, spec_replicas='2', ready_replicas='2')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: cluster multi-nó (não single-node interno) deve ser rejeitado
            set_cfg(nodes=['node/kind-control-plane', 'node/kind-worker'], ns_exists=True, deploy_exists=True, spec_replicas='2', ready_replicas='2')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: 2/1 Ready (não pronto)
            set_cfg(ns_exists=True, deploy_exists=True, spec_replicas='2', ready_replicas='1')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 POSITIVO: 2/2 Ready
            set_cfg(ns_exists=True, deploy_exists=True, spec_replicas='2', ready_replicas='2')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: Service inexistente
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: HTTP falha (curl exit 22)
            set_cfg(ns_exists=True, deploy_exists=True, svc_exists=True, curl_rc=22)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 POSITIVO: Service + endpoints + HTTP 200 Nginx
            set_cfg(ns_exists=True, deploy_exists=True, svc_exists=True, curl_rc=0)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # T3 — Transição de scaling (2 -> 4) e self-healing
            pods_before = ['nginx-app-p1', 'nginx-app-p2', 'nginx-app-p3', 'nginx-app-p4']
            (k8s_dir / 'pods-antes.txt').write_text('\n'.join(pods_before) + '\n', encoding='utf-8')
            (k8s_dir / 'pod-removido.txt').write_text('nginx-app-p1\n', encoding='utf-8')

            # T3 NEGATIVO: escalado para 4 mas Pod registrado NÃO foi deletado (sem self-healing)
            set_cfg(ns_exists=True, deploy_exists=True, spec_replicas='4', ready_replicas='4', running_pods=pods_before)
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T3 NEGATIVO: Pod deletado mas ReplicaSet ainda só tem 3 Pods (não se recuperou)
            set_cfg(ns_exists=True, deploy_exists=True, spec_replicas='4', ready_replicas='3', running_pods=pods_before[1:])
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T3 NEGATIVO: transição inicial inválida (replicas-inicial != 2)
            (k8s_dir / 'replicas-inicial.txt').write_text('4\n', encoding='utf-8')
            pods_healed = ['nginx-app-p2', 'nginx-app-p3', 'nginx-app-p4', 'nginx-app-new5']
            set_cfg(ns_exists=True, deploy_exists=True, spec_replicas='4', ready_replicas='4', running_pods=pods_healed)
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T3 NEGATIVO: pod-removido.txt forjado (não estava em pods-antes.txt)
            (k8s_dir / 'replicas-inicial.txt').write_text('2\n', encoding='utf-8')
            (k8s_dir / 'pod-removido.txt').write_text('nginx-app-forjado\n', encoding='utf-8')
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T3 POSITIVO: 2 -> 4 + exclusão de nginx-app-p1 + novo Pod nginx-app-new5 (4/4 Ready)
            (k8s_dir / 'pod-removido.txt').write_text('nginx-app-p1\n', encoding='utf-8')
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # T4 NEGATIVO: namespace ainda existe
            rc, out, _ = run_validator(self.t4_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T4 NEGATIVO (erro suprimido): cluster inacessível NÃO pode passar como limpeza!
            set_cfg(cluster_down=True, ns_exists=False)
            rc, out, _ = run_validator(self.t4_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T4 NEGATIVO: erro Forbidden em vez de NotFound
            set_cfg(ns_exists=False, ns_missing_err='Error from server (Forbidden): cannot get resource "namespaces"')
            rc, out, _ = run_validator(self.t4_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T4 NEGATIVO: contexto externo ou cluster Girus do host rejeitados na limpeza
            set_cfg(context='prod-eks', ns_exists=False)
            rc, out, _ = run_validator(self.t4_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            set_cfg(context='kind-girus', girus_ns_exists=True, ns_exists=False)
            rc, out, _ = run_validator(self.t4_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T4 POSITIVO: cluster interno confirmado, prática prévia registrada e namespace removido (NotFound)
            set_cfg(ns_exists=False)
            rc, out, _ = run_validator(self.t4_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')


class TestPatchedLinuxLab(unittest.TestCase):
    def test_linux_comandos_basicos_patched_yaml_and_checks(self):
        lab = load_lab('linux-comandos-basicos')
        self.assertEqual(lab['name'], 'linux-comandos-basicos')
        self.assertEqual(len(lab['tasks']), 4)

        t1_dir_cmd = lab['tasks'][0]['validation'][0]['command']
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # NEGATIVO antes de criar lab-practice
            rc, out, _ = run_validator(t1_dir_cmd, cwd=tmp_path)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # POSITIVO após criar lab-practice
            (tmp_path / 'lab-practice').mkdir()
            rc, out, _ = run_validator(t1_dir_cmd, cwd=tmp_path)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ok')


def extract_girus_copyable_commands(task: dict) -> list[str]:
    """Replica exatamente LabWorkspace.tsx:renderStep (step.match(/`([^`]+)`/))."""
    commands = []
    for step in task['steps']:
        m = re.search(r'`([^`]+)`', step)
        if m:
            commands.append(m.group(1))
    return commands


class TestGirusStepRenderingAndWalkthrough(unittest.TestCase):
    """Testa contrato real de renderização do frontend Girus e execução literal dos comandos apresentados."""

    def test_girus_render_step_contract_all_six_labs(self):
        all_labs = [
            'iteam-git',
            'linux-comandos-basicos',
            'iteam-ci-local',
            'iteam-terraform-local',
            'iteam-kubernetes',
            'iteam-observabilidade',
        ]
        plain_forbidden = re.compile(r'(`|\*\*|__|</?[a-zA-Z][^>]*>)')
        for lab_name in all_labs:
            lab = load_lab(lab_name)
            self.assertIsNone(plain_forbidden.search(lab.get('description', '')), f'{lab_name}.description')
            for t_idx, task in enumerate(lab['tasks'], 1):
                self.assertIsNone(plain_forbidden.search(task.get('description', '')), f'{lab_name} T{t_idx}.description')
                for tip in task.get('tips') or []:
                    self.assertIsNone(plain_forbidden.search(tip.get('title', '')), f'{lab_name} T{t_idx} tip.title')
                cmds = []
                for s_idx, step in enumerate(task['steps'], 1):
                    if '`' in step:
                        self.assertRegex(
                            step.strip(),
                            r'^`[^`]+`$',
                            msg=f'Step truncável na UI do Girus em {lab_name} T{t_idx} S{s_idx}: {step!r}',
                        )
                        cmd = step.strip()[1:-1]
                        cmds.append(cmd)
                        syn = subprocess.run(['bash', '-n', '-c', cmd], capture_output=True, text=True)
                        self.assertEqual(syn.returncode, 0, msg=f'bash -n falhou em {lab_name} T{t_idx} S{s_idx}: {syn.stderr}')
                self.assertGreater(len(cmds), 0, msg=f'{lab_name} T{t_idx} sem comandos copiáveis')

    def test_walkthrough_iteam_git_clean_state_real(self):
        lab = load_lab('iteam-git')
        with tempfile.TemporaryDirectory() as tmp:
            repo_dir = Path(tmp) / 'iteam-git'
            repl = {'/tmp/iteam-git': str(repo_dir)}

            # Tarefa 1: rejeita estado limpo -> executa SOMENTE comandos extraídos -> aprova
            t1_val = lab['tasks'][0]['validation'][0]['command']
            rc, out, _ = run_validator(t1_val, cwd=Path(tmp), replacements=repl)
            self.assertNotEqual(out, 'ITEAM_OK')
            for cmd in extract_girus_copyable_commands(lab['tasks'][0]):
                rc_s, _, err_s = run_validator(cmd, cwd=Path(tmp), replacements=repl)
                self.assertEqual(rc_s, 0, msg=f'Comando T1 falhou ({cmd}): {err_s}')
            rc, out, err = run_validator(t1_val, cwd=Path(tmp), replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ITEAM_OK')

            # Tarefa 2: rejeita antes do merge -> executa SOMENTE comandos extraídos -> aprova
            t2_val = lab['tasks'][1]['validation'][0]['command']
            rc, out, _ = run_validator(t2_val, cwd=Path(tmp), replacements=repl)
            self.assertNotEqual(out, 'ITEAM_OK')
            for cmd in extract_girus_copyable_commands(lab['tasks'][1]):
                rc_s, _, err_s = run_validator(cmd, cwd=Path(tmp), replacements=repl)
                self.assertEqual(rc_s, 0, msg=f'Comando T2 falhou ({cmd}): {err_s}')
            rc, out, err = run_validator(t2_val, cwd=Path(tmp), replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ITEAM_OK')

    def test_walkthrough_iteam_ci_local_clean_state_real(self):
        lab = load_lab('iteam-ci-local')
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ci_dir = tmp_path / 'iteam-ci'
            clone_dir = tmp_path / 'modulo-devops-11'
            bak_file = tmp_path / 'iteam-ci-status.bak'
            repl = {
                '/tmp/modulo-devops-11': str(clone_dir),
                '/tmp/iteam-ci-status.bak': str(bak_file),
                '/tmp/iteam-ci': str(ci_dir),
            }
            # Redireciona o git clone público para o repo local via GIT_CONFIG_* sem alterar o comando do aluno
            env = os.environ.copy()
            env['GIT_CONFIG_COUNT'] = '1'
            env['GIT_CONFIG_KEY_0'] = f'url.file://{ROOT}.insteadOf'
            env['GIT_CONFIG_VALUE_0'] = 'https://github.com/virgiliojr94/modulo-devops-11.git'

            # Tarefa 1: negativo -> executa comandos extraídos -> positivo
            t1_val = lab['tasks'][0]['validation'][0]['command']
            rc, out, _ = run_validator(t1_val, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(out, 'ITEAM_OK')
            for cmd in extract_girus_copyable_commands(lab['tasks'][0]):
                rc_s, _, err_s = run_validator(cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc_s, 0, msg=f'Comando CI T1 falhou ({cmd}): {err_s}')
            rc, out, err = run_validator(t1_val, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ITEAM_OK')

            # Tarefa 2: negativo -> backup + falha + log/rc -> ainda negativo antes da restauração -> restaura -> positivo
            t2_val = lab['tasks'][1]['validation'][0]['command']
            rc, out, _ = run_validator(t2_val, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(out, 'ITEAM_OK')
            t2_cmds = extract_girus_copyable_commands(lab['tasks'][1])
            self.assertEqual(len(t2_cmds), 4)
            for cmd in t2_cmds[:3]:
                rc_s, _, err_s = run_validator(cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc_s, 0, msg=f'Comando CI T2 falhou ({cmd}): {err_s}')
            # Antes de restaurar src/status.js, validador DEVE rejeitar
            rc_mid, out_mid, _ = run_validator(t2_val, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(out_mid, 'ITEAM_OK')
            # Último comando restaura backup e confirma npm test verde
            rc_s, _, err_s = run_validator(t2_cmds[3], cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc_s, 0, msg=f'Restauração CI T2 falhou: {err_s}')
            rc, out, err = run_validator(t2_val, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ITEAM_OK')

    def test_walkthrough_linux_comandos_basicos_clean_state_real(self):
        lab = load_lab('linux-comandos-basicos')
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            env = os.environ.copy()
            env['HOME'] = str(fake_home)

            # Tarefas 1, 2 e 4: execução 100% real em HOME isolado
            for t_idx in (0, 1, 3):
                task = lab['tasks'][t_idx]
                for v in task['validation']:
                    _, out_before, _ = run_validator(v['command'], cwd=fake_home, env=env)
                    self.assertNotEqual(out_before, v['expectedOutput'], msg=f'Linux T{t_idx + 1} deveria falhar antes')
                for cmd in extract_girus_copyable_commands(task):
                    rc_s, _, err_s = run_validator(cmd, cwd=fake_home, env=env)
                    self.assertEqual(rc_s, 0, msg=f'Linux T{t_idx + 1} comando falhou ({cmd}): {err_s}')
                for v in task['validation']:
                    rc, out, err = run_validator(v['command'], cwd=fake_home, env=env)
                    self.assertEqual(rc, 0, msg=f'Linux T{t_idx + 1} validador falhou: {err}')
                    self.assertEqual(out, v['expectedOutput'])

            # Tarefa 3: isolada com shims sleep/ps/pkill para nunca interferir em processos do host
            bin_dir = fake_home / 'bin'
            bin_dir.mkdir()
            state_file = fake_home / 'sleep_active'
            write_executable(
                bin_dir / 'sleep',
                f"""#!/usr/bin/env python3
import sys
if len(sys.argv) > 1 and int(float(sys.argv[1])) >= 60:
    open({str(state_file)!r}, 'w').write('running')
""",
            )
            write_executable(
                bin_dir / 'ps',
                f"""#!/usr/bin/env python3
import os
print('USER PID %CPU %MEM COMMAND')
if os.path.exists({str(state_file)!r}):
    print('root 999 0.0 0.0 sleep 300')
""",
            )
            write_executable(
                bin_dir / 'pkill',
                f"""#!/usr/bin/env python3
import os
if os.path.exists({str(state_file)!r}):
    os.remove({str(state_file)!r})
""",
            )
            t3_env = env.copy()
            t3_env['PATH'] = f"{bin_dir}:{env['PATH']}"
            t3_cmds = extract_girus_copyable_commands(lab['tasks'][2])
            t3_val = lab['tasks'][2]['validation'][0]['command']
            # Executa até antes do pkill -> processo sleep ativo DEVE falhar no validador
            for cmd in t3_cmds[:-1]:
                run_validator(cmd, cwd=fake_home, env=t3_env)
            _, out_mid, _ = run_validator(t3_val, cwd=fake_home, env=t3_env)
            self.assertNotEqual(out_mid, 'ok')
            # Executa último comando (pkill sleep || true) -> validador DEVE aprovar
            rc_last, _, err_last = run_validator(t3_cmds[-1], cwd=fake_home, env=t3_env)
            self.assertEqual(rc_last, 0, msg=err_last)
            rc, out, _ = run_validator(t3_val, cwd=fake_home, env=t3_env)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ok')

    def test_walkthrough_terraform_kubernetes_observabilidade_simulated(self):
        # 1. iteam-terraform-local (shim stateful completo)
        tf_lab = load_lab('iteam-terraform-local')
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            tf_dir = tmp_path / 'iteam-tf'
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            state_meta = tmp_path / 'tf_meta.json'
            state_meta.write_text(json.dumps({'inited': False, 'applied': False, 'serial': 0}), encoding='utf-8')
            write_executable(
                bin_dir / 'terraform',
                f"""#!/usr/bin/env python3
import json, pathlib, sys
args = sys.argv[1:]
meta_p = pathlib.Path({str(state_meta)!r})
meta = json.loads(meta_p.read_text())
cwd = pathlib.Path.cwd()
if args[:1] == ['version']:
    print('Terraform v1.9.0')
    sys.exit(0)
if args[:1] == ['fmt']:
    sys.exit(0 if (cwd / 'main.tf').exists() else 1)
if args[:1] == ['init']:
    meta['inited'] = True
    meta_p.write_text(json.dumps(meta))
    sys.exit(0)
if args[:1] == ['validate']:
    sys.exit(0 if meta['inited'] and 'terraform_data' in (cwd / 'main.tf').read_text() else 1)
if args[:1] == ['plan']:
    if any(a.startswith('-out=') for a in args):
        (cwd / 'local.tfplan').write_text('plan')
        sys.exit(0)
    if '-detailed-exitcode' in args:
        sys.exit(0 if meta['applied'] else 2)
if args[:1] == ['apply']:
    meta['applied'] = True
    meta['serial'] = 1
    meta_p.write_text(json.dumps(meta))
    (cwd / 'terraform.tfstate').write_text(json.dumps({{'version': 4, 'serial': 1}}))
    sys.exit(0)
if args[:1] == ['destroy']:
    meta['applied'] = False
    meta['serial'] = 2
    meta_p.write_text(json.dumps(meta))
    (cwd / 'terraform.tfstate').write_text(json.dumps({{'version': 4, 'serial': 2}}))
    sys.exit(0)
if args[:2] == ['state', 'list']:
    if meta['applied']:
        print('terraform_data.lab')
    sys.exit(0)
sys.exit(1)
""",
            )
            env = os.environ.copy()
            env['PATH'] = f"{bin_dir}:{env['PATH']}"
            repl = {'/tmp/iteam-tf': str(tf_dir)}
            for idx, task in enumerate(tf_lab['tasks'], 1):
                val_cmd = task['validation'][0]['command']
                _, out_before, _ = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(out_before, 'ITEAM_OK', msg=f'TF T{idx} passou antes da hora')
                for cmd in extract_girus_copyable_commands(task):
                    rc_s, _, err_s = run_validator(cmd, cwd=tmp_path, env=env, replacements=repl)
                    self.assertEqual(rc_s, 0, msg=f'TF T{idx} comando falhou ({cmd}): {err_s}')
                rc, out, err = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc, 0, msg=err)
                self.assertEqual(out, 'ITEAM_OK')

        # 2. iteam-kubernetes (shim stateful completo cobrindo T1..T4)
        k8s_lab = load_lab('iteam-kubernetes')
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            k8s_dir = tmp_path / 'iteam-k8s'
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            k8s_state = tmp_path / 'k8s.json'
            k8s_state.write_text(
                json.dumps({'ns': False, 'replicas': 0, 'svc': False, 'pods': []}),
                encoding='utf-8',
            )
            write_executable(
                bin_dir / 'kubectl',
                f"""#!/usr/bin/env python3
import json, pathlib, sys
sp = pathlib.Path({str(k8s_state)!r})
st = json.loads(sp.read_text())
args = sys.argv[1:]
if args[:2] == ['config', 'current-context']:
    print('kind-girus-lab')
    sys.exit(0)
if args[:2] == ['get', 'nodes']:
    if any('InternalIP' in a for a in args):
        print('172.18.0.2')
    else:
        print('node/girus-lab-control-plane')
    sys.exit(0)
if args == ['get', 'namespaces']:
    print('default')
    sys.exit(0)
if args[:2] == ['get', 'namespace']:
    ns = args[2]
    if ns == 'iteam-k8s' and st['ns']:
        print('iteam-k8s')
        sys.exit(0)
    sys.stderr.write(f'Error from server (NotFound): namespaces "{{ns}}" not found\\n')
    sys.exit(1)
if args[:3] == ['create', 'namespace', 'iteam-k8s']:
    st['ns'] = True
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:3] == ['delete', 'namespace', 'iteam-k8s']:
    st['ns'] = False
    st['replicas'] = 0
    st['svc'] = False
    st['pods'] = []
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:2] == ['-n', 'iteam-k8s']:
    rest = args[2:]
    if rest[:2] == ['create', 'deployment']:
        st['replicas'] = 2
        st['pods'] = ['nginx-app-a1', 'nginx-app-a2']
        sp.write_text(json.dumps(st))
        sys.exit(0)
    if rest[:2] == ['rollout', 'status']:
        print('deployment "nginx-app" successfully rolled out')
        sys.exit(0)
    if rest[:2] == ['expose', 'deployment']:
        st['svc'] = True
        sp.write_text(json.dumps(st))
        sys.exit(0)
    if rest[:2] == ['scale', 'deployment']:
        st['replicas'] = 4
        st['pods'] = ['nginx-app-a1', 'nginx-app-a2', 'nginx-app-a3', 'nginx-app-a4']
        sp.write_text(json.dumps(st))
        sys.exit(0)
    if rest[:2] == ['delete', 'pod']:
        target = rest[2]
        st['pods'] = [p for p in st['pods'] if p != target] + ['nginx-app-new5']
        sp.write_text(json.dumps(st))
        sys.exit(0)
    if rest[:2] == ['get', 'deployment']:
        if not st['replicas']:
            sys.exit(1)
        joined = ' '.join(rest)
        if 'containers[0].image' in joined:
            print('nginx:alpine')
        elif 'matchLabels.app' in joined:
            print('nginx-app')
        elif 'spec.replicas' in joined or 'readyReplicas' in joined:
            print(st['replicas'])
        sys.exit(0)
    if rest[:2] == ['get', 'svc,endpoints']:
        print('svc/nginx-service 10.244.0.1,10.244.0.2')
        sys.exit(0)
    if rest[:2] in (['get', 'svc'], ['get', 'service']):
        if not st['svc']:
            sys.exit(1)
        joined = ' '.join(rest)
        if '.spec.ports[0].port' in joined:
            print('80')
        elif '.spec.selector.app' in joined:
            print('nginx-app')
        elif 'nodePort' in joined:
            print('30080')
        sys.exit(0)
    if rest[:2] == ['get', 'endpoints']:
        if not st['svc']:
            sys.exit(1)
        print('10.244.0.1 10.244.0.2')
        sys.exit(0)
    if rest[:2] == ['get', 'pods']:
        print('\\n'.join(st['pods']))
        sys.exit(0)
sys.exit(1)
""",
            )
            write_executable(
                bin_dir / 'curl',
                """#!/usr/bin/env python3
import sys
args = sys.argv[1:]
if '-w' in args:
    print('HTTP 200')
else:
    print('<html><title>Welcome to nginx!</title></html>')
sys.exit(0)
""",
            )
            env = os.environ.copy()
            env['PATH'] = f"{bin_dir}:{env['PATH']}"
            repl = {'/tmp/iteam-k8s': str(k8s_dir)}
            for idx, task in enumerate(k8s_lab['tasks'], 1):
                val_cmd = task['validation'][0]['command']
                _, out_before, _ = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(out_before, 'ITEAM_OK', msg=f'K8s T{idx} passou antes da hora')
                for cmd in extract_girus_copyable_commands(task):
                    rc_s, _, err_s = run_validator(cmd, cwd=tmp_path, env=env, replacements=repl)
                    self.assertEqual(rc_s, 0, msg=f'K8s T{idx} comando falhou ({cmd}): {err_s}')
                rc, out, err = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc, 0, msg=err)
                self.assertEqual(out, 'ITEAM_OK')

        # 3. iteam-observabilidade (shim stateful completo cobrindo T1..T2)
        obs_lab = load_lab('iteam-observabilidade')
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            obs_state = tmp_path / 'obs.json'
            obs_state.write_text(
                json.dumps({'exists': False, 'running': False, 'finished': '0001-01-01T00:00:00Z', 'logs': []}),
                encoding='utf-8',
            )
            write_executable(
                bin_dir / 'docker',
                f"""#!/usr/bin/env python3
import json, pathlib, sys
sp = pathlib.Path({str(obs_state)!r})
st = json.loads(sp.read_text())
args = sys.argv[1:]
if args[:1] == ['info']:
    sys.exit(0)
if args[:1] == ['rm']:
    st['exists'] = False
    st['running'] = False
    st['logs'] = []
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:1] == ['run']:
    st['exists'] = True
    st['running'] = True
    st['finished'] = '0001-01-01T00:00:00Z'
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:1] == ['stop']:
    st['running'] = False
    st['finished'] = '2026-12-08T12:00:00Z'
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:1] == ['start']:
    st['running'] = True
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:1] == ['logs']:
    print('\\n'.join(st['logs']))
    sys.exit(0)
if args[:1] in (['stats'], ['ps']):
    print('iteam-obs')
    sys.exit(0)
if args[:1] == ['inspect']:
    if not st['exists']:
        sys.exit(1)
    fmt = args[2]
    if 'Running' in fmt:
        print('true' if st['running'] else 'false')
    elif 'FinishedAt' in fmt:
        print(st['finished'])
    sys.exit(0)
sys.exit(1)
""",
            )
            write_executable(
                bin_dir / 'curl',
                f"""#!/usr/bin/env python3
import json, pathlib, sys
sp = pathlib.Path({str(obs_state)!r})
st = json.loads(sp.read_text())
args = sys.argv[1:]
url = next((a for a in args if a.startswith('http://')), '')
if not st['running']:
    sys.exit(7)
if '/inexistente-iteam' in url:
    st['logs'].append('127.0.0.1 - - "GET /inexistente-iteam HTTP/1.1" 404 153')
    sp.write_text(json.dumps(st))
    print('404')
    sys.exit(0)
st['logs'].append('127.0.0.1 - - "GET / HTTP/1.1" 200 615')
sp.write_text(json.dumps(st))
print('200')
sys.exit(0)
""",
            )
            env = os.environ.copy()
            env['PATH'] = f"{bin_dir}:{env['PATH']}"
            for idx, task in enumerate(obs_lab['tasks'], 1):
                val_cmd = task['validation'][0]['command']
                _, out_before, _ = run_validator(val_cmd, cwd=tmp_path, env=env)
                self.assertNotEqual(out_before, 'ITEAM_OK', msg=f'Obs T{idx} passou antes da hora')
                for cmd in extract_girus_copyable_commands(task):
                    rc_s, _, err_s = run_validator(cmd, cwd=tmp_path, env=env)
                    self.assertEqual(rc_s, 0, msg=f'Obs T{idx} comando falhou ({cmd}): {err_s}')
                rc, out, err = run_validator(val_cmd, cwd=tmp_path, env=env)
                self.assertEqual(rc, 0, msg=err)
                self.assertEqual(out, 'ITEAM_OK')


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
