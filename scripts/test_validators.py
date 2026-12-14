#!/usr/bin/env python3
"""Testes de regressão positivos e negativos dos validadores em girus/labs/.

Extrai os comandos reais de `validation[].command` diretamente dos ConfigMaps,
executa-os em diretórios temporários isolados capturando códigos de saída reais
e verifica ausência de falsos positivos (estados iniciais, erros suprimidos,
arquivos residuais, sessões cruzadas e transições de estado).

Não executa Girus, Docker, Terraform ou Kubernetes reais (homologação funcional
permanece BLOCKED até execução em ambiente com Girus instalado).
"""

import base64
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]

ALL_ELEVEN_LABS = [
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
]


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


def current_hostname() -> str:
    return subprocess.check_output(['hostname'], text=True).strip()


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
        self.assertEqual(self.lab['image'], 'node:22.14.0-bookworm')
        self.assertFalse(self.lab['privileged'])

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

            # Restaura status.js e conclui build/testes reais com node/npm nativos
            (proj / 'src' / 'status.js').write_text(orig_status, encoding='utf-8')
            subprocess.run(['npm', 'ci'], cwd=str(proj), check=True, capture_output=True)
            subprocess.run(['npm', 'test'], cwd=str(proj), check=True, capture_output=True)
            subprocess.run(['npm', 'run', 'build'], cwd=str(proj), check=True, capture_output=True)

            # T1 POSITIVO
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: logo após T1 sem falha controlada registrada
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

            # T2 POSITIVO: restauração real com npm test nativo passando
            (proj / 'src' / 'status.js').write_text(orig_status, encoding='utf-8')
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, replacements=repl)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: sem npm disponível no PATH (sem fallback Docker) deve falhar sem falso positivo
            bin_dir = tmp_path / 'no-node-bin'
            bin_dir.mkdir()
            for util in ('test', 'grep', 'tr', 'sh', 'echo', 'env'):
                found = shutil.which(util)
                if found:
                    os.symlink(found, bin_dir / util)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env={'PATH': str(bin_dir)}, replacements=repl)
            self.assertNotEqual(rc, 0)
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

    def _make_curl_shim(self, bin_dir: Path, cfg_file: Path):
        write_executable(
            bin_dir / 'curl',
            f"""#!/usr/bin/env python3
import json, sys
cfg = json.loads(open({str(cfg_file)!r}).read())
args = sys.argv[1:]
if cfg['curl_rc'] != 0:
    sys.stderr.write('curl: connection refused\\n')
    sys.exit(cfg['curl_rc'])
if any('/nginx_status' in a for a in args):
    print(cfg['status_body'])
    sys.exit(0)
sys.stdout.write(str(cfg['http_code']))
sys.exit(0)
""",
        )

    def test_observabilidade_positive_and_negative(self):
        self.assertEqual(self.lab['image'], 'nginx:1.27.4')
        self.assertFalse(self.lab['privileged'])

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            obs_dir = tmp_path / 'iteam-obs'
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            cfg_file = tmp_path / 'obs_mock.json'
            self._make_curl_shim(bin_dir, cfg_file)
            env = {'PATH': f"{bin_dir}:{os.environ['PATH']}"}
            repl = {'/tmp/iteam-obs': str(obs_dir)}

            def set_cfg(**kwargs):
                base = {
                    'curl_rc': 0,
                    'http_code': '200',
                    'status_body': 'Active connections: 1 \nserver accepts handled requests\n 2 2 2 \nReading: 0 Writing: 1 Waiting: 0 ',
                }
                base.update(kwargs)
                cfg_file.write_text(json.dumps(base), encoding='utf-8')

            procs = []
            try:
                set_cfg()

                # T1 NEGATIVO: estado inicial limpo (sem nginx.pid nem access.log)
                rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')

                # T2 NEGATIVO: estado inicial limpo
                rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')

                obs_dir.mkdir()
                (obs_dir / 'access.log').write_text(
                    '127.0.0.1 - - "GET / HTTP/1.1" 200 615\n127.0.0.1 - - "GET /inexistente-iteam HTTP/1.1" 404 153\n',
                    encoding='utf-8',
                )

                # T1 NEGATIVO: processo sem 'nginx' em /proc/$pid/cmdline (sleep comum)
                non_nginx = subprocess.Popen(['sleep', '30'])
                procs.append(non_nginx)
                (obs_dir / 'nginx.pid').write_text(f'{non_nginx.pid}\n', encoding='utf-8')
                rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')

                # Inicia processo real com argv[0]='nginx' via bash exec -a nginx
                nginx_p1 = subprocess.Popen(['bash', '-c', 'exec -a nginx sleep 30'])
                procs.append(nginx_p1)
                (obs_dir / 'nginx.pid').write_text(f'{nginx_p1.pid}\n', encoding='utf-8')

                # T1 NEGATIVO: sem 404 em access.log
                (obs_dir / 'access.log').write_text('127.0.0.1 - - "GET / HTTP/1.1" 200 615\n', encoding='utf-8')
                rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')

                # Restaura access.log com 404
                (obs_dir / 'access.log').write_text(
                    '127.0.0.1 - - "GET / HTTP/1.1" 200 615\n127.0.0.1 - - "GET /inexistente-iteam HTTP/1.1" 404 153\n',
                    encoding='utf-8',
                )

                # T1 NEGATIVO: HTTP 500 na raiz
                set_cfg(http_code='500')
                rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')

                # T1 NEGATIVO: stub_status sem Active connections
                set_cfg(http_code='200', status_body='not-status')
                rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')

                # T1 POSITIVO: /proc/<pid>/cmdline tem nginx, 404 no log, HTTP 200 e stub_status ok
                set_cfg()
                rc, out, err = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc, 0, msg=err)
                self.assertEqual(out, 'ITEAM_OK')

                # T2 NEGATIVO: sem pid-antes.txt
                rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')

                # T2 NEGATIVO: pid-antes.txt igual ao nginx.pid atual (nunca foi parado/reiniciado)
                (obs_dir / 'pid-antes.txt').write_text(f'{nginx_p1.pid}\n', encoding='utf-8')
                (obs_dir / 'relatorio-incidente.txt').write_text(
                    'Sintoma: conexao recusada\nCorrecao: nginx -c /tmp/iteam-obs/nginx.conf\n',
                    encoding='utf-8',
                )
                rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')

                # Para o primeiro processo e inicia um segundo processo nginx (novo PID)
                nginx_p1.terminate()
                nginx_p1.wait(timeout=5)
                nginx_p2 = subprocess.Popen(['bash', '-c', 'exec -a nginx sleep 30'])
                procs.append(nginx_p2)
                (obs_dir / 'nginx.pid').write_text(f'{nginx_p2.pid}\n', encoding='utf-8')

                # T2 NEGATIVO: relatório sem Sintoma/Correcao
                (obs_dir / 'relatorio-incidente.txt').write_text('relatorio incompleto\n', encoding='utf-8')
                rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')

                # T2 NEGATIVO: HTTP indisponível (curl_rc=7)
                (obs_dir / 'relatorio-incidente.txt').write_text(
                    'Sintoma: conexao recusada\nHipotese: processo parado\nCorrecao: nginx -c /tmp/iteam-obs/nginx.conf\nResultado: HTTP 200\n',
                    encoding='utf-8',
                )
                set_cfg(curl_rc=7)
                rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')

                # T2 POSITIVO: novo PID ativo com nginx em cmdline, relatório completo e HTTP 200
                set_cfg()
                rc, out, err = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc, 0, msg=err)
                self.assertEqual(out, 'ITEAM_OK')

                # T2 NEGATIVO: novo processo encerrado após relatório
                nginx_p2.terminate()
                nginx_p2.wait(timeout=5)
                rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0)
                self.assertNotEqual(out, 'ITEAM_OK')
            finally:
                for p in procs:
                    if p.poll() is None:
                        p.terminate()
                        p.wait(timeout=5)


def make_isolated_kubectl_shim(bin_dir: Path, cfg_file: Path):
    write_executable(
        bin_dir / 'kubectl',
        f"""#!/usr/bin/env python3
import base64, json, os, pathlib, sys
cfg = json.loads(open({str(cfg_file)!r}).read())
args = sys.argv[1:]
if cfg['cluster_down']:
    sys.stderr.write('Unable to connect to the server: dial tcp 127.0.0.1:6443: connect: connection refused\\n')
    sys.exit(1)

if args[:6] == ['-n', 'lab-test-user', 'get', 'secret', 'iteam-k8s-lab-kubeconfig']:
    print(base64.b64encode(b'apiVersion: v1\\nkind: Config\\ncurrent-context: kind-iteam-k8s-lab\\n').decode())
    sys.exit(0)

if cfg.get('require_kubeconfig', True):
    kc = pathlib.Path(os.environ['HOME']) / '.kube' / 'config'
    if not kc.exists():
        sys.stderr.write('The connection to the server localhost:8080 was refused\\n')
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
    joined = ' '.join(args)
    if 'metadata.name' in joined:
        print(cfg['node_name'])
    else:
        print(cfg['node_ip'])
    sys.exit(0)

# iteam-kubernetes queries (-n iteam-k8s ...)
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
        elif 'girus-session' in joined:
            print(cfg['session'])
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

# kubernetes-fundamentos queries (-n k8s-demo ...)
if '-n' in args and 'k8s-demo' in args:
    joined = ' '.join(args)
    if 'get pod nginx-pod' in joined:
        if not cfg.get('kf_pod_exists'):
            sys.stderr.write('Error from server (NotFound): pods "nginx-pod" not found\\n')
            sys.exit(1)
        if 'status.phase' in joined:
            print(cfg['kf_pod_phase'])
        elif 'Ready' in joined:
            print(cfg['kf_pod_ready'])
        elif 'girus-session' in joined:
            print(cfg['session'])
        sys.exit(0)
    if 'get deployment nginx-deployment' in joined:
        if not cfg.get('kf_deploy_exists'):
            sys.stderr.write('Error from server (NotFound): deployments.apps "nginx-deployment" not found\\n')
            sys.exit(1)
        if 'spec.replicas' in joined:
            print(cfg['kf_spec_replicas'])
        elif 'status.readyReplicas' in joined:
            print(cfg['kf_ready_replicas'])
        elif 'girus-session' in joined:
            print(cfg['session'])
        sys.exit(0)

sys.stderr.write(f'Unexpected kubectl args: {{args}}\\n')
sys.exit(1)
""",
    )


class TestIteamKubernetesValidators(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = load_lab('iteam-kubernetes')
        cls.t1_cmd = cls.lab['tasks'][0]['validation'][0]['command']
        cls.t2_cmd = cls.lab['tasks'][1]['validation'][0]['command']
        cls.t3_cmd = cls.lab['tasks'][2]['validation'][0]['command']
        cls.t4_cmd = cls.lab['tasks'][3]['validation'][0]['command']

    def _make_shims(self, bin_dir: Path, cfg_file: Path):
        make_isolated_kubectl_shim(bin_dir, cfg_file)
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
        host = current_hostname()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_home = tmp_path / 'home'
            fake_home.mkdir()
            k8s_dir = tmp_path / 'iteam-k8s'
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            cfg_file = tmp_path / 'k8s_mock.json'
            self._make_shims(bin_dir, cfg_file)
            env = {
                'HOME': str(fake_home),
                'PATH': f"{bin_dir}:{os.environ['PATH']}",
            }
            repl = {'/tmp/iteam-k8s': str(k8s_dir)}

            def set_cfg(**kwargs):
                base = {
                    'cluster_down': False,
                    'require_kubeconfig': True,
                    'context': 'kind-iteam-k8s-lab',
                    'nodes': ['node/iteam-k8s-lab-control-plane'],
                    'node_name': 'iteam-k8s-lab-control-plane',
                    'girus_ns_exists': False,
                    'ns_exists': False,
                    'ns_missing_err': 'Error from server (NotFound): namespaces "iteam-k8s" not found',
                    'deploy_exists': False,
                    'image': 'nginx:1.27.4-alpine',
                    'selector': 'nginx-app',
                    'session': host,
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

            # Estado inicial limpo (SEM ~/.kube/config): T1, T2, T3, T4 DEVEM falhar!
            set_cfg()
            for idx, cmd in enumerate((self.t1_cmd, self.t2_cmd, self.t3_cmd, self.t4_cmd), 1):
                rc, out, _ = run_validator(cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0, msg=f'iteam-kubernetes T{idx} passou sem ~/.kube/config')
                self.assertNotEqual(out, 'ITEAM_OK')

            # Carrega ~/.kube/config simulado e prepara diretório
            (fake_home / '.kube').mkdir()
            (fake_home / '.kube' / 'config').write_text('current-context: kind-iteam-k8s-lab\n', encoding='utf-8')
            k8s_dir.mkdir()
            (k8s_dir / 'replicas-inicial.txt').write_text('2\n', encoding='utf-8')

            # T1 NEGATIVO: namespace inexistente
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: contexto externo (não kind-*) deve ser rejeitado
            set_cfg(context='prod-eks', ns_exists=True, deploy_exists=True)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: cluster Girus do host (kind-girus / girus-control-plane / ns girus) deve ser rejeitado
            set_cfg(context='kind-girus', ns_exists=True, deploy_exists=True)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            set_cfg(nodes=['node/girus-control-plane'], ns_exists=True, deploy_exists=True)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            set_cfg(girus_ns_exists=True, ns_exists=True, deploy_exists=True)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: recurso residual de outra sessão (girus-session != $(hostname)) deve ser rejeitado
            set_cfg(session='other-pod-session', ns_exists=True, deploy_exists=True)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: imagem mutável (nginx:alpine em vez de nginx:1.27.4-alpine)
            set_cfg(image='nginx:alpine', ns_exists=True, deploy_exists=True)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: cluster multi-nó (não single-node interno) deve ser rejeitado
            set_cfg(nodes=['node/iteam-k8s-lab-control-plane', 'node/iteam-k8s-lab-worker'], ns_exists=True, deploy_exists=True)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 NEGATIVO: 2/1 Ready (não pronto)
            set_cfg(ns_exists=True, deploy_exists=True, spec_replicas='2', ready_replicas='1')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T1 POSITIVO: cluster isolado kind-iteam-k8s-lab, imagem fixada, girus-session=$(hostname), 2/2 Ready
            set_cfg(ns_exists=True, deploy_exists=True, spec_replicas='2', ready_replicas='2')
            rc, out, err = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: Service inexistente
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: recurso de outra sessão
            set_cfg(ns_exists=True, deploy_exists=True, svc_exists=True, session='other-pod-session')
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 NEGATIVO: HTTP falha (curl exit 22)
            set_cfg(ns_exists=True, deploy_exists=True, svc_exists=True, curl_rc=22)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T2 POSITIVO: Service + endpoints + HTTP 200 Nginx + girus-session atual
            set_cfg(ns_exists=True, deploy_exists=True, svc_exists=True, curl_rc=0)
            rc, out, err = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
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

            # T3 NEGATIVO: Pod deletado mas ReplicaSet ainda só tem 3 Pods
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

            # T3 NEGATIVO: cross-session stale resource
            (k8s_dir / 'pod-removido.txt').write_text('nginx-app-p1\n', encoding='utf-8')
            set_cfg(ns_exists=True, deploy_exists=True, spec_replicas='4', ready_replicas='4', running_pods=pods_healed, session='other-pod')
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T3 POSITIVO: 2 -> 4 + exclusão de nginx-app-p1 + novo Pod nginx-app-new5 (4/4 Ready) + girus-session atual
            set_cfg(ns_exists=True, deploy_exists=True, spec_replicas='4', ready_replicas='4', running_pods=pods_healed)
            rc, out, err = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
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

            set_cfg(context='kind-girus', ns_exists=False)
            rc, out, _ = run_validator(self.t4_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            set_cfg(girus_ns_exists=True, ns_exists=False)
            rc, out, _ = run_validator(self.t4_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ITEAM_OK')

            # T4 POSITIVO: cluster interno confirmado, prática prévia registrada e namespace removido (NotFound)
            set_cfg(ns_exists=False)
            rc, out, err = run_validator(self.t4_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ITEAM_OK')


class TestKubernetesFundamentosValidators(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = load_lab('kubernetes-fundamentos')
        cls.t1_cmd = cls.lab['tasks'][0]['validation'][0]['command']
        cls.t2_cmd = cls.lab['tasks'][1]['validation'][0]['command']
        cls.t3_cmd = cls.lab['tasks'][2]['validation'][0]['command']

    def test_kubernetes_fundamentos_positive_and_negative(self):
        host = current_hostname()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_home = tmp_path / 'home'
            fake_home.mkdir()
            kf_dir = tmp_path / 'k8s-fundamentos'
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            cfg_file = tmp_path / 'kf_mock.json'
            make_isolated_kubectl_shim(bin_dir, cfg_file)
            env = {
                'HOME': str(fake_home),
                'PATH': f"{bin_dir}:{os.environ['PATH']}",
            }
            repl = {'/tmp/k8s-fundamentos': str(kf_dir)}

            def set_cfg(**kwargs):
                base = {
                    'cluster_down': False,
                    'require_kubeconfig': True,
                    'context': 'kind-iteam-k8s-lab',
                    'nodes': ['node/iteam-k8s-lab-control-plane'],
                    'node_name': 'iteam-k8s-lab-control-plane',
                    'node_ip': '172.18.0.2',
                    'girus_ns_exists': False,
                    'ns_exists': False,
                    'ns_missing_err': 'Error from server (NotFound): namespaces "iteam-k8s" not found',
                    'session': host,
                    'kf_pod_exists': False,
                    'kf_pod_phase': 'Running',
                    'kf_pod_ready': 'True',
                    'kf_deploy_exists': False,
                    'kf_spec_replicas': '5',
                    'kf_ready_replicas': '5',
                }
                base.update(kwargs)
                cfg_file.write_text(json.dumps(base), encoding='utf-8')

            # Estado inicial limpo (sem ~/.kube/config nem arquivos): T1, T2, T3 DEVEM falhar
            set_cfg()
            for idx, cmd in enumerate((self.t1_cmd, self.t2_cmd, self.t3_cmd), 1):
                rc, out, _ = run_validator(cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(rc, 0, msg=f'kubernetes-fundamentos T{idx} passou em estado limpo')
                self.assertNotEqual(out, 'ok')

            # Configura ~/.kube/config
            (fake_home / '.kube').mkdir()
            (fake_home / '.kube' / 'config').write_text('current-context: kind-iteam-k8s-lab\n', encoding='utf-8')
            kf_dir.mkdir()

            # T1 NEGATIVO: node.txt ausente
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # T1 NEGATIVO: node.txt com nome errado
            (kf_dir / 'node.txt').write_text('outro-no\n', encoding='utf-8')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # T1 NEGATIVO: cluster Girus do host (kind-girus / girus-control-plane / ns girus) rejeitado
            (kf_dir / 'node.txt').write_text('iteam-k8s-lab-control-plane\n', encoding='utf-8')
            set_cfg(context='kind-girus')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            set_cfg(nodes=['node/girus-control-plane'], node_name='girus-control-plane')
            (kf_dir / 'node.txt').write_text('girus-control-plane\n', encoding='utf-8')
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            (kf_dir / 'node.txt').write_text('iteam-k8s-lab-control-plane\n', encoding='utf-8')
            set_cfg(girus_ns_exists=True)
            rc, out, _ = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # T1 POSITIVO
            set_cfg()
            rc, out, err = run_validator(self.t1_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ok')

            # T2 NEGATIVO: sem pod.yaml
            set_cfg(kf_pod_exists=True)
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # T2 NEGATIVO: Pod não está Ready
            (kf_dir / 'pod.yaml').write_text('kind: Pod\n', encoding='utf-8')
            set_cfg(kf_pod_exists=True, kf_pod_phase='Pending', kf_pod_ready='False')
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # T2 NEGATIVO: cross-session stale resource (girus-session != $(hostname))
            set_cfg(kf_pod_exists=True, session='other-pod')
            rc, out, _ = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # T2 POSITIVO: cluster isolado + Pod Running/Ready + girus-session atual
            set_cfg(kf_pod_exists=True)
            rc, out, err = run_validator(self.t2_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ok')

            # T3 NEGATIVO: sem deployment.yaml
            set_cfg(kf_deploy_exists=True)
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # T3 NEGATIVO: apenas 3 réplicas em vez de 5
            (kf_dir / 'deployment.yaml').write_text('kind: Deployment\n', encoding='utf-8')
            set_cfg(kf_deploy_exists=True, kf_spec_replicas='3', kf_ready_replicas='3')
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # T3 NEGATIVO: cross-session stale resource
            set_cfg(kf_deploy_exists=True, session='other-pod')
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # T3 NEGATIVO: cluster Girus do host rejeitado
            set_cfg(kf_deploy_exists=True, context='kind-girus')
            rc, out, _ = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            # T3 POSITIVO: cluster isolado + 5/5 réplicas + girus-session atual
            set_cfg(kf_deploy_exists=True)
            rc, out, err = run_validator(self.t3_cmd, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ok')


class TestPatchedLinuxLab(unittest.TestCase):
    def test_linux_comandos_basicos_patched_yaml_and_checks(self):
        lab = load_lab('linux-comandos-basicos')
        self.assertEqual(lab['name'], 'linux-comandos-basicos')
        self.assertEqual(len(lab['tasks']), 4)

        t1_dir_cmd = lab['tasks'][0]['validation'][0]['command']
        t3_checks = [v['command'] for v in lab['tasks'][2]['validation']]
        t4_perm_file_cmd = lab['tasks'][3]['validation'][0]['command']
        t4_perm_dir_cmd = lab['tasks'][3]['validation'][1]['command']

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # T1 NEGATIVO antes de criar lab-practice -> POSITIVO após criar
            rc, out, _ = run_validator(t1_dir_cmd, cwd=tmp_path)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            (tmp_path / 'lab-practice').mkdir()
            rc, out, _ = run_validator(t1_dir_cmd, cwd=tmp_path)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ok')

            # T3 NEGATIVO em estado inicial limpo (regressão do achado BLACK_BOX_AUDIT!)
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            sleep_flag = tmp_path / 'sleep_active'
            write_executable(
                bin_dir / 'ps',
                f"""#!/usr/bin/env python3
import os
print('USER PID %CPU %MEM COMMAND')
if os.path.exists({str(sleep_flag)!r}):
    print('root 999 0.0 0.0 sleep 300')
""",
            )
            t3_env = {'PATH': f"{bin_dir}:{os.environ['PATH']}"}

            t3_initial_results = [run_validator(c, cwd=tmp_path, env=t3_env)[1] for c in t3_checks]
            self.assertTrue(
                any(out != 'ok' for out in t3_initial_results),
                msg='T3 não pode aprovar estado inicial limpo sem evidência de processos',
            )

            # T3 NEGATIVO quando processo sleep ainda está ativo
            (tmp_path / 'lab-practice' / 'sleep-pid.txt').write_text('999\n', encoding='utf-8')
            (tmp_path / 'lab-practice' / 'processos-nice.txt').write_text('  PID  NI COMMAND\n 1000  10 sleep\n', encoding='utf-8')
            sleep_flag.write_text('1', encoding='utf-8')
            rc_s, out_s, _ = run_validator(t3_checks[2], cwd=tmp_path, env=t3_env)
            self.assertNotEqual(rc_s, 0)
            self.assertNotEqual(out_s, 'ok')

            # T3 POSITIVO quando evidências existem e nenhum sleep está ativo
            sleep_flag.unlink()
            for idx, c in enumerate(t3_checks, 1):
                rc, out, err = run_validator(c, cwd=tmp_path, env=t3_env)
                self.assertEqual(rc, 0, msg=f'T3 check {idx} falhou: {err}')
                self.assertEqual(out, 'ok')

            # T4 NEGATIVO com permissões erradas (600 / 700) -> POSITIVO com 644 / 750
            perm_file = tmp_path / 'lab-practice' / 'perm_test.txt'
            perm_file.write_text('teste\n', encoding='utf-8')
            perm_file.chmod(0o600)
            rc, out, _ = run_validator(t4_perm_file_cmd, cwd=tmp_path)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            perm_file.chmod(0o644)
            rc, out, _ = run_validator(t4_perm_file_cmd, cwd=tmp_path)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ok')

            perm_dir = tmp_path / 'lab-practice' / 'test_dir'
            perm_dir.mkdir()
            perm_dir.chmod(0o700)
            rc, out, _ = run_validator(t4_perm_dir_cmd, cwd=tmp_path)
            self.assertNotEqual(rc, 0)
            self.assertNotEqual(out, 'ok')

            perm_dir.chmod(0o750)
            rc, out, _ = run_validator(t4_perm_dir_cmd, cwd=tmp_path)
            self.assertEqual(rc, 0)
            self.assertEqual(out, 'ok')


class TestDockerLabsValidatorsNegativeInitialState(unittest.TestCase):
    """Prova zero falsos positivos em estado inicial limpo em TODAS as tarefas dos 4 labs Docker."""

    def test_all_four_docker_labs_reject_clean_initial_state(self):
        host = current_hostname()
        docker_labs = [
            'docker-fundamentos',
            'docker-fundamentos-redes',
            'docker-volumes',
            'docker-compose',
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_home = tmp_path / 'home'
            fake_home.mkdir()
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()

            write_executable(
                bin_dir / 'docker',
                f"""#!/usr/bin/env python3
import sys
args = sys.argv[1:]
if args[:1] == ['info']:
    sys.exit(0)
if args[:2] == ['network', 'inspect']:
    net = args[-1]
    if net in ('bridge', 'host', 'none'):
        if '-f' in args:
            print(net)
        else:
            print('{{"Driver": "' + net + '"}}')
        sys.exit(0)
    sys.stderr.write(f'Error: No such network: {{net}}\\n')
    sys.exit(1)
if args[:2] in (['network', 'create'], ['network', 'rm']):
    sys.exit(0)
if args[:1] == ['ps']:
    sys.exit(0)
if args[:2] == ['compose', 'ps']:
    sys.exit(0)
if args[:2] == ['compose', 'config']:
    sys.stderr.write('no configuration file provided: not found\\n')
    sys.exit(1)
if args[:1] == ['run'] and '--network' in args and 'host' in args:
    if 'hostname' in args:
        print({host!r})
        sys.exit(0)
    if 'ip' in args and 'addr' in args:
        print('3: docker0: <BROADCAST,MULTICAST,UP,LOWER_UP>')
        sys.exit(0)
if args[:1] == ['inspect'] or args[:2] == ['image', 'inspect'] or args[:2] == ['volume', 'inspect']:
    sys.stderr.write('Error: No such object\\n')
    sys.exit(1)
sys.exit(1)
""",
            )
            write_executable(
                bin_dir / 'ifconfig',
                """#!/usr/bin/env python3
print('docker0: flags=4099<UP,BROADCAST,MULTICAST>  mtu 1500')
print('        inet 172.17.0.1  netmask 255.255.0.0  broadcast 172.17.255.255')
""",
            )
            write_executable(
                bin_dir / 'curl',
                """#!/usr/bin/env python3
import sys
sys.stderr.write('curl: (7) Failed to connect to localhost port 8080\\n')
sys.exit(7)
""",
            )

            env = {
                'HOME': str(fake_home),
                'PATH': f"{bin_dir}:{os.environ['PATH']}",
            }
            repl = {
                '/tmp/docker-fundamentos': str(tmp_path / 'docker-fundamentos'),
                '/tmp/docker-redes': str(tmp_path / 'docker-redes'),
                '/tmp/docker-volumes': str(tmp_path / 'docker-volumes'),
                '/tmp/docker-compose-evidencia.txt': str(tmp_path / 'docker-compose-evidencia.txt'),
            }

            for lab_name in docker_labs:
                lab = load_lab(lab_name)
                self.assertTrue(lab['privileged'], msg=f'{lab_name} deve manter privileged: true')
                for t_idx, task in enumerate(lab['tasks'], 1):
                    for v_idx, val in enumerate(task['validation'], 1):
                        rc, out, _ = run_validator(
                            val['command'],
                            cwd=fake_home,
                            env=env,
                            replacements=repl,
                        )
                        self.assertNotEqual(
                            out,
                            val['expectedOutput'],
                            msg=f'Falso positivo em estado inicial limpo: {lab_name} T{t_idx} V{v_idx} (rc={rc})',
                        )


def extract_girus_copyable_commands(task: dict) -> list[str]:
    """Replica exatamente LabWorkspace.tsx:renderStep (step.match(/`([^`]+)`/))."""
    commands = []
    for step in task['steps']:
        m = re.search(r'`([^`]+)`', step)
        if m:
            commands.append(m.group(1))
    return commands


def run_student_steps(commands, *, cwd: Path, env=None, replacements=None, expected_failures=None):
    """Execute the copied steps in one Bash session, as in the Girus terminal.

    Only an explicitly enumerated step can fail, and only with its expected
    exit code. Any unexpected status aborts the walkthrough immediately.
    Validator executions stay independent from the student shell.
    """
    expected_failures = expected_failures or {}
    script = []
    for i, cmd in enumerate(commands):
        if replacements:
            for old, new in replacements.items():
                cmd = cmd.replace(old, new)
        expected = expected_failures.get(i, 0)
        script.extend([
            "printf '%s\\n' " + __import__("shlex").quote(f"ITEAM step {i + 1}: {cmd}"),
            cmd,
            "__iteam_step_rc=$?",
            f'if [ "$__iteam_step_rc" -ne {expected} ]; then',
            f'  echo "Unexpected exit code at step {i + 1}: $__iteam_step_rc (expected {expected})" >&2',
            '  exit 97',
            'fi',
        ])
    run_env = os.environ.copy()
    if env:
        run_env.update(env)
    proc = subprocess.run(
        ['bash', '-c', '\n'.join(script)], cwd=str(cwd), env=run_env,
        text=True, capture_output=True, timeout=180,
    )
    return proc.returncode, proc.stdout, proc.stderr


class TestGirusStepRenderingAndWalkthrough(unittest.TestCase):
    """Testa contrato real de renderização do frontend Girus e execução literal dos comandos apresentados."""

    def test_girus_render_step_contract_all_eleven_labs(self):
        plain_forbidden = re.compile(r'(`|\*\*|__|</?[a-zA-Z][^>]*>)')
        for lab_name in ALL_ELEVEN_LABS:
            lab = load_lab(lab_name)
            self.assertIsNone(plain_forbidden.search(lab.get('title', '')), f'{lab_name}.title')
            self.assertIsNone(plain_forbidden.search(lab.get('description', '')), f'{lab_name}.description')
            for t_idx, task in enumerate(lab['tasks'], 1):
                self.assertIsNone(plain_forbidden.search(task.get('name', '')), f'{lab_name} T{t_idx}.name')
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
                        self.assertNotIn('\n', cmd, msg=f'Comando multilinha em {lab_name} T{t_idx} S{s_idx}')
                        cmds.append(cmd)
                        syn = subprocess.run(['bash', '-n', '-c', cmd], capture_output=True, text=True)
                        self.assertEqual(syn.returncode, 0, msg=f'bash -n falhou em {lab_name} T{t_idx} S{s_idx}: {syn.stderr}')
                self.assertGreater(len(cmds), 0, msg=f'{lab_name} T{t_idx} sem comandos copiáveis')
                for v_idx, check in enumerate(task['validation'], 1):
                    self.assertNotIn('expectedExpression', check, msg=f'{lab_name} T{t_idx} V{v_idx} usa expectedExpression')
                    self.assertNotIn('`', str(check.get('expectedOutput', '')), msg=f'{lab_name} T{t_idx} V{v_idx} tem crase em expectedOutput')
                    vsyn = subprocess.run(['sh', '-n', '-c', str(check['command'])], capture_output=True, text=True)
                    self.assertEqual(vsyn.returncode, 0, msg=f'sh -n falhou em {lab_name} T{t_idx} V{v_idx}: {vsyn.stderr}')

    def test_walkthrough_iteam_git_clean_state_real(self):
        lab = load_lab('iteam-git')
        with tempfile.TemporaryDirectory() as tmp:
            repo_dir = Path(tmp) / 'iteam-git'
            repl = {'/tmp/iteam-git': str(repo_dir)}

            # Tarefa 1: rejeita estado limpo -> executa SOMENTE comandos extraídos -> aprova
            t1_val = lab['tasks'][0]['validation'][0]['command']
            rc, out, _ = run_validator(t1_val, cwd=Path(tmp), replacements=repl)
            self.assertNotEqual(out, 'ITEAM_OK')
            rc_s, stdout_s, err_s = run_student_steps(extract_girus_copyable_commands(lab['tasks'][0]), cwd=Path(tmp), replacements=repl)
            self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
            rc, out, err = run_validator(t1_val, cwd=Path(tmp), replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ITEAM_OK')

            # Tarefa 2: rejeita antes do merge -> executa SOMENTE comandos extraídos -> aprova
            t2_val = lab['tasks'][1]['validation'][0]['command']
            rc, out, _ = run_validator(t2_val, cwd=Path(tmp), replacements=repl)
            self.assertNotEqual(out, 'ITEAM_OK')
            rc_s, stdout_s, err_s = run_student_steps(extract_girus_copyable_commands(lab['tasks'][1]), cwd=Path(tmp), replacements=repl)
            self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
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
            rc_s, stdout_s, err_s = run_student_steps(extract_girus_copyable_commands(lab['tasks'][0]), cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
            rc, out, err = run_validator(t1_val, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ITEAM_OK')

            # Tarefa 2: negativo -> backup + falha + log/rc -> ainda negativo antes da restauração -> restaura -> positivo
            t2_val = lab['tasks'][1]['validation'][0]['command']
            rc, out, _ = run_validator(t2_val, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(out, 'ITEAM_OK')
            t2_cmds = extract_girus_copyable_commands(lab['tasks'][1])
            restore = next(i for i, cmd in enumerate(t2_cmds)
                           if cmd.startswith('cp /tmp/iteam-ci-status.bak /tmp/iteam-ci/src/status.js'))
            fail_steps = t2_cmds[:restore]
            red = [i for i, cmd in enumerate(fail_steps) if cmd == 'npm test']
            self.assertEqual(len(red), 1)
            rc_s, stdout_s, err_s = run_student_steps(
                fail_steps, cwd=tmp_path, env=env, replacements=repl,
                expected_failures={red[0]: 1})
            self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
            self.assertIn('not ok', stdout_s)
            # The original strict validator must reject the broken implementation.
            rc_mid, out_mid, _ = run_validator(t2_val, cwd=tmp_path, env=env, replacements=repl)
            self.assertNotEqual(rc_mid, 0)
            self.assertNotEqual(out_mid, 'ITEAM_OK')
            rc_s, stdout_s, err_s = run_student_steps(
                t2_cmds[restore:], cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
            rc, out, err = run_validator(t2_val, cwd=tmp_path, env=env, replacements=repl)
            self.assertEqual(rc, 0, msg=err)
            self.assertEqual(out, 'ITEAM_OK')

    def test_walkthrough_linux_comandos_basicos_clean_state_real(self):
        lab = load_lab('linux-comandos-basicos')
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            env = os.environ.copy()
            env['HOME'] = str(fake_home)

            # Tarefas 1, 2 e 4: execução 100% real em HOME isolado (T4 testa permissões exatas 644/750)
            for t_idx in (0, 1, 3):
                task = lab['tasks'][t_idx]
                for v in task['validation']:
                    _, out_before, _ = run_validator(v['command'], cwd=fake_home, env=env)
                    self.assertNotEqual(out_before, v['expectedOutput'], msg=f'Linux T{t_idx + 1} deveria falhar antes')
                commands = extract_girus_copyable_commands(task)
                expected_failures = {}
                if t_idx == 1:
                    diffs = [i for i, cmd in enumerate(commands) if cmd == 'diff notes.txt notes-backup.txt']
                    self.assertEqual(len(diffs), 2)
                    expected_failures[diffs[1]] = 1
                rc_s, stdout_s, err_s = run_student_steps(
                    commands, cwd=fake_home, env=env,
                    expected_failures=expected_failures)
                self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
                for v in task['validation']:
                    rc, out, err = run_validator(v['command'], cwd=fake_home, env=env)
                    self.assertEqual(rc, 0, msg=f'Linux T{t_idx + 1} validador falhou: {err}')
                    self.assertEqual(out, v['expectedOutput'])

            # Tarefa 3: isolada com shims sleep/nice/ps/pkill para nunca interferir em processos do host
            bin_dir = fake_home / 'bin'
            bin_dir.mkdir()
            state_file = fake_home / 'sleep_active'
            nice_file = fake_home / 'nice_active'
            write_executable(
                bin_dir / 'sleep',
                f"""#!/usr/bin/env python3
import sys
if len(sys.argv) > 1 and int(float(sys.argv[1])) >= 60:
    open({str(state_file)!r}, 'w').write('running')
""",
            )
            write_executable(
                bin_dir / 'nice',
                f"""#!/usr/bin/env python3
import subprocess, sys
args = sys.argv[1:]
if len(args) >= 2 and args[0] == '-n':
    val = args[1]
    cmd = args[2:]
else:
    val = '10'
    cmd = args
open({str(nice_file)!r}, 'w').write(val)
sys.exit(subprocess.call(cmd))
""",
            )
            write_executable(
                bin_dir / 'ps',
                f"""#!/usr/bin/env python3
import os, sys
args = sys.argv[1:]
if '-o' in args:
    fmt = args[args.index('-o') + 1]
    if 'ni' in fmt:
        print('  PID  NI COMMAND')
        ni = open({str(nice_file)!r}).read().strip() if os.path.exists({str(nice_file)!r}) else '0'
        print(f' 1000  {{ni}} sleep')
    else:
        print('  PID COMMAND         COMMAND')
        print('  999 sleep           sleep 300')
else:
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
            t3_task = lab['tasks'][2]
            t3_cmds = extract_girus_copyable_commands(t3_task)
            t3_vals = t3_task['validation']

            # T3 NEGATIVO em estado limpo (regressão BLACK_BOX_AUDIT: não pode passar sem sleep-pid.txt/processos-nice.txt)
            clean_outs = [run_validator(v['command'], cwd=fake_home, env=t3_env)[1] for v in t3_vals]
            self.assertTrue(any(o != 'ok' for o in clean_outs), msg='T3 não pode passar antes da execução')

            # Executa até antes do pkill -> processo sleep ativo DEVE falhar no validador[2]
            rc_s, stdout_s, err_s = run_student_steps(t3_cmds[:-1], cwd=fake_home, env=t3_env)
            self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
            rc_mid, out_mid, _ = run_validator(t3_vals[2]['command'], cwd=fake_home, env=t3_env)
            self.assertNotEqual(rc_mid, 0)
            self.assertNotEqual(out_mid, 'ok')

            # Executa último comando (pkill -x sleep ...) -> TODOS os validadores da T3 DEVEM aprovar
            rc_last, _, err_last = run_validator(t3_cmds[-1], cwd=fake_home, env=t3_env)
            self.assertEqual(rc_last, 0, msg=err_last)
            for idx, v in enumerate(t3_vals, 1):
                rc, out, err = run_validator(v['command'], cwd=fake_home, env=t3_env)
                self.assertEqual(rc, 0, msg=f'Linux T3 validador {idx} falhou: {err}')
                self.assertEqual(out, v['expectedOutput'])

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
                rc_s, stdout_s, err_s = run_student_steps(extract_girus_copyable_commands(task), cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
                rc, out, err = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc, 0, msg=err)
                self.assertEqual(out, 'ITEAM_OK')

        # 2. iteam-kubernetes (shim stateful completo cobrindo T1..T4 + kubeconfig secret + girus-session)
        k8s_lab = load_lab('iteam-kubernetes')
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_home = tmp_path / 'home'
            fake_home.mkdir()
            k8s_dir = tmp_path / 'iteam-k8s'
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            k8s_state = tmp_path / 'k8s.json'
            k8s_state.write_text(
                json.dumps({'ns': False, 'replicas': 0, 'image': '', 'session': '', 'svc': False, 'pods': []}),
                encoding='utf-8',
            )
            write_executable(
                bin_dir / 'kubectl',
                f"""#!/usr/bin/env python3
import base64, json, os, pathlib, sys
sp = pathlib.Path({str(k8s_state)!r})
st = json.loads(sp.read_text())
args = sys.argv[1:]

if args[:6] == ['-n', 'lab-test-user', 'get', 'secret', 'iteam-k8s-lab-kubeconfig']:
    print(base64.b64encode(b'apiVersion: v1\\nkind: Config\\ncurrent-context: kind-iteam-k8s-lab\\n').decode())
    sys.exit(0)

if not (pathlib.Path(os.environ['HOME']) / '.kube' / 'config').exists():
    sys.stderr.write('The connection to the server localhost:8080 was refused\\n')
    sys.exit(1)

if args[:2] == ['config', 'current-context']:
    print('kind-iteam-k8s-lab')
    sys.exit(0)
if args[:2] == ['get', 'nodes']:
    if any('InternalIP' in a for a in args):
        print('172.18.0.2')
    else:
        print('node/iteam-k8s-lab-control-plane')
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
    st['image'] = ''
    st['session'] = ''
    st['svc'] = False
    st['pods'] = []
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:2] == ['-n', 'iteam-k8s']:
    rest = args[2:]
    if rest[:2] == ['create', 'deployment']:
        img_arg = next((a.split('=', 1)[1] for a in rest if a.startswith('--image=')), '')
        st['image'] = img_arg
        st['replicas'] = 2
        st['pods'] = ['nginx-app-a1', 'nginx-app-a2']
        sp.write_text(json.dumps(st))
        sys.exit(0)
    if rest[:2] == ['label', 'deployment']:
        sess_arg = next((a.split('=', 1)[1] for a in rest if a.startswith('girus-session=')), '')
        st['session'] = sess_arg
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
            print(st['image'])
        elif 'matchLabels.app' in joined:
            print('nginx-app')
        elif 'girus-session' in joined:
            print(st['session'])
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
            env['HOME'] = str(fake_home)
            env['PATH'] = f"{bin_dir}:{env['PATH']}"
            repl = {'/tmp/iteam-k8s': str(k8s_dir)}
            for idx, task in enumerate(k8s_lab['tasks'], 1):
                val_cmd = task['validation'][0]['command']
                _, out_before, _ = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(out_before, 'ITEAM_OK', msg=f'K8s T{idx} passou antes da hora')
                rc_s, stdout_s, err_s = run_student_steps(extract_girus_copyable_commands(task), cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
                rc, out, err = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc, 0, msg=err)
                self.assertEqual(out, 'ITEAM_OK')

        # 3. kubernetes-fundamentos (shim stateful completo cobrindo T1..T3)
        kf_lab = load_lab('kubernetes-fundamentos')
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_home = tmp_path / 'home'
            fake_home.mkdir()
            kf_dir = tmp_path / 'k8s-fundamentos'
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            kf_state = tmp_path / 'kf.json'
            kf_state.write_text(
                json.dumps({'ns': False, 'pod_session': '', 'pod_ready': False, 'deploy_session': '', 'deploy_replicas': 0}),
                encoding='utf-8',
            )
            write_executable(
                bin_dir / 'kubectl',
                f"""#!/usr/bin/env python3
import base64, json, os, pathlib, sys, yaml
sp = pathlib.Path({str(kf_state)!r})
st = json.loads(sp.read_text())
args = sys.argv[1:]

if args[:6] == ['-n', 'lab-test-user', 'get', 'secret', 'iteam-k8s-lab-kubeconfig']:
    print(base64.b64encode(b'apiVersion: v1\\nkind: Config\\ncurrent-context: kind-iteam-k8s-lab\\n').decode())
    sys.exit(0)

if not (pathlib.Path(os.environ['HOME']) / '.kube' / 'config').exists():
    sys.stderr.write('The connection to the server localhost:8080 was refused\\n')
    sys.exit(1)

if args[:2] == ['config', 'current-context']:
    print('kind-iteam-k8s-lab')
    sys.exit(0)
if args[:1] == ['version']:
    print('Client Version: v1.31.0\\nServer Version: v1.31.0')
    sys.exit(0)
if args[:2] == ['get', 'nodes']:
    joined = ' '.join(args)
    if 'metadata.name' in joined:
        print('iteam-k8s-lab-control-plane')
    elif '-o name' in joined:
        print('node/iteam-k8s-lab-control-plane')
    else:
        print('iteam-k8s-lab-control-plane   Ready   control-plane   10m   v1.31.0')
    sys.exit(0)
if args[:2] == ['describe', 'node']:
    print('Name: iteam-k8s-lab-control-plane')
    sys.exit(0)
if args == ['get', 'namespaces']:
    print('default\\nkube-system')
    sys.exit(0)
if args[:2] == ['get', 'namespace']:
    ns = args[2]
    if ns == 'k8s-demo' and st['ns']:
        print('k8s-demo Active')
        sys.exit(0)
    sys.stderr.write(f'Error from server (NotFound): namespaces "{{ns}}" not found\\n')
    sys.exit(1)
if args[:3] == ['delete', 'namespace', 'k8s-demo']:
    st['ns'] = False
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:3] == ['create', 'namespace', 'k8s-demo']:
    st['ns'] = True
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:2] == ['apply', '-f']:
    manifest = yaml.safe_load(pathlib.Path(args[2]).read_text())
    kind = manifest.get('kind')
    sess = manifest.get('metadata', {{}}).get('labels', {{}}).get('girus-session', '')
    if kind == 'Pod':
        st['pod_ready'] = True
        st['pod_session'] = sess
    elif kind == 'Deployment':
        st['deploy_replicas'] = int(manifest.get('spec', {{}}).get('replicas', 0))
        st['deploy_session'] = sess
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:1] == ['wait']:
    sys.exit(0 if st['pod_ready'] else 1)
if args[:1] == ['logs'] or args[:1] == ['exec'] or args[:2] == ['describe', 'pod']:
    print('Welcome to nginx!')
    sys.exit(0)
if args[:2] == ['rollout', 'status'] or args[:2] == ['rollout', 'history']:
    print('deployment "nginx-deployment" successfully rolled out')
    sys.exit(0)
if args[:2] == ['scale', 'deployment']:
    rep = next((int(a.split('=')[1]) for a in args if a.startswith('--replicas=')), 0)
    st['deploy_replicas'] = rep
    sp.write_text(json.dumps(st))
    sys.exit(0)
if args[:2] == ['get', 'pods']:
    print('coredns-1 1/1 Running')
    sys.exit(0)
if args[:2] == ['get', 'deployments,pods']:
    print('deployment.apps/nginx-deployment 3/3')
    sys.exit(0)
if args[:3] == ['get', 'pod', 'nginx-pod']:
    if not st['pod_ready']:
        sys.exit(1)
    joined = ' '.join(args)
    if 'status.phase' in joined:
        print('Running')
    elif 'Ready' in joined:
        print('True')
    elif 'girus-session' in joined:
        print(st['pod_session'])
    sys.exit(0)
if args[:3] == ['get', 'deployment', 'nginx-deployment']:
    if not st['deploy_replicas']:
        sys.exit(1)
    joined = ' '.join(args)
    if 'spec.replicas' in joined or 'readyReplicas' in joined:
        print(st['deploy_replicas'])
    elif 'girus-session' in joined:
        print(st['deploy_session'])
    sys.exit(0)
sys.exit(1)
""",
            )
            env = os.environ.copy()
            env['HOME'] = str(fake_home)
            env['PATH'] = f"{bin_dir}:{env['PATH']}"
            repl = {'/tmp/k8s-fundamentos': str(kf_dir)}
            for idx, task in enumerate(kf_lab['tasks'], 1):
                val_cmd = task['validation'][0]['command']
                _, out_before, _ = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertNotEqual(out_before, 'ok', msg=f'K8s Fundamentos T{idx} passou antes da hora')
                rc_s, stdout_s, err_s = run_student_steps(extract_girus_copyable_commands(task), cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
                rc, out, err = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                self.assertEqual(rc, 0, msg=err)
                self.assertEqual(out, 'ok')

        # 4. iteam-observabilidade (Nginx nativo simulado via processo real exec -a nginx + curl shim)
        obs_lab = load_lab('iteam-observabilidade')
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            obs_dir = tmp_path / 'iteam-obs'
            bin_dir = tmp_path / 'bin'
            bin_dir.mkdir()
            obs_state = tmp_path / 'obs.json'
            obs_state.write_text(json.dumps({'running': False, 'pid': None}), encoding='utf-8')
            write_executable(
                bin_dir / 'nginx',
                f"""#!/usr/bin/env python3
import json, os, pathlib, signal, subprocess, sys
sp = pathlib.Path({str(obs_state)!r})
st = json.loads(sp.read_text())
args = sys.argv[1:]
pid_path = pathlib.Path({str(obs_dir / 'nginx.pid')!r})
if '-v' in args:
    sys.stderr.write('nginx version: nginx/1.27.4\\n')
    sys.exit(0)
if '-s' in args and 'stop' in args:
    if pid_path.exists():
        pid = int(pid_path.read_text().strip())
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        pid_path.unlink(missing_ok=True)
    st['running'] = False
    st['pid'] = None
    sp.write_text(json.dumps(st))
    sys.exit(0)
if '-c' in args:
    proc = subprocess.Popen(
        ['bash', '-c', 'exec -a nginx sleep 30'],
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    pid_path.parent.mkdir(parents=True, exist_ok=True)
    pid_path.write_text(f'{{proc.pid}}\\n')
    st['running'] = True
    st['pid'] = proc.pid
    sp.write_text(json.dumps(st))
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
if '--version' in args:
    print('curl 8.5.0')
    sys.exit(0)
if not st['running']:
    sys.stderr.write('curl: (7) Failed to connect to 127.0.0.1 port 18080: Connection refused\\n')
    sys.exit(7)
url = next((a for a in args if a.startswith('http://')), '')
log_path = pathlib.Path({str(obs_dir / 'access.log')!r})
if '/nginx_status' in url:
    print('Active connections: 1 ')
    print('server accepts handled requests')
    print(' 3 3 3 ')
    sys.exit(0)
if '/inexistente-iteam' in url:
    with log_path.open('a') as fh:
        fh.write('127.0.0.1 - - "GET /inexistente-iteam HTTP/1.1" 404 153\\n')
    if '-w' in args:
        print('404' if '%{{http_code}}' in ' '.join(args) and 'HTTP' not in ' '.join(args) else 'HTTP 404')
    sys.exit(0)
with log_path.open('a') as fh:
    fh.write('127.0.0.1 - - "GET / HTTP/1.1" 200 615\\n')
if '-w' in args:
    w_idx = args.index('-w')
    fmt = args[w_idx + 1]
    print('200' if fmt == '%{{http_code}}' else 'HTTP 200')
sys.exit(0)
""",
            )
            env = os.environ.copy()
            env['PATH'] = f"{bin_dir}:{env['PATH']}"
            repl = {'/tmp/iteam-obs': str(obs_dir)}
            try:
                for idx, task in enumerate(obs_lab['tasks'], 1):
                    val_cmd = task['validation'][0]['command']
                    _, out_before, _ = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                    self.assertNotEqual(out_before, 'ITEAM_OK', msg=f'Obs T{idx} passou antes da hora')
                    commands = extract_girus_copyable_commands(task)
                    expected_failures = {}
                    if idx == 2:
                        red = [i for i, cmd in enumerate(commands)
                               if cmd == 'curl -sv http://127.0.0.1:18080/']
                        self.assertEqual(len(red), 1)
                        expected_failures[red[0]] = 7
                    rc_s, stdout_s, err_s = run_student_steps(
                        commands, cwd=tmp_path, env=env, replacements=repl,
                        expected_failures=expected_failures)
                    self.assertEqual(rc_s, 0, msg=stdout_s + err_s)
                    rc, out, err = run_validator(val_cmd, cwd=tmp_path, env=env, replacements=repl)
                    self.assertEqual(rc, 0, msg=err)
                    self.assertEqual(out, 'ITEAM_OK')
            finally:
                import signal
                st = json.loads(obs_state.read_text(encoding='utf-8'))
                if st.get('pid'):
                    try:
                        os.kill(int(st['pid']), signal.SIGTERM)
                    except ProcessLookupError:
                        pass


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
