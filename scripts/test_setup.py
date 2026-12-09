#!/usr/bin/env python3
"""Testes automatizados isolados para o instalador unificado setup.sh.

Valida os cenários de instalação nova, autorização/recusa interativa,
preservação do contexto Kubernetes (inclusive em falha de create cluster),
encaminhamento local em 127.0.0.1 sem encerrar processos de terceiros ou de
outros clusters, detecção de exposição preexistente em 0.0.0.0, proteção contra
falsos positivos HTTP de serviços não relacionados em 8000/8080, limpeza de
port-forwards órfãos em falha parcial, referência v0.6.1 sem auto-update,
instalação existente, reexecução idempotente, aviso ARM64 e falhas de dependências.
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

ALL_CONFIGMAPS = [
    'iteam-git-lab',
    'linux-comandos-basicos-lab',
    'docker-fundamentos-lab',
    'docker-fundamentos-redes-lab',
    'docker-volumes-lab',
    'docker-compose-lab',
    'iteam-ci-local-lab',
    'iteam-terraform-local-lab',
    'kubernetes-fundamentos-lab',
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
        'girus_version': 'versão do girus-cli: 0.6.1',
        'create_cluster_rc': 0,
        'kind_installed': True,
        'kubectl_installed': True,
        'kind_clusters': ['girus', 'iteam-k8s-lab'],
        'contexts': ['kind-girus', 'kind-iteam-k8s-lab'],
        'current_context': 'kind-girus',
        'girus_ns_exists': True,
        'backend_exists': True,
        'frontend_exists': True,
        'girus_base_resources_exists': True,
        'iteam_k8s_create_rc': 0,
        'iteam_k8s_node_ready': True,
        'iteam_k8s_has_girus_ns': False,
        'iteam_k8s_node_ip': '172.18.0.3',
        'lab_test_user_ns_exists': True,
        'admin_crb_exists': False,
        'lab_kubeconfig_secret_data': '',
        'applied_manifests': [],
        'recovered_backend_yaml': '',
        'recovered_frontend_yaml': '',
        'deleted_resources': [],
        'coredns_corefile_girus': '.:53 {\n    forward . /etc/resolv.conf\n}',
        'coredns_corefile_lab': '.:53 {\n    forward . /etc/resolv.conf\n}',
        'coredns_restarted': [],
        'proc_version': 'Linux version 6.8.0-generic',
        'rollout_status_rc': 0,
        'applied_cms': [],
        'loaded_templates': list(ALL_LAB_IDS),
        'api_up': True,
        'ui_up': True,
        'allow_api_up': True,
        'allow_ui_up': True,
        'unrelated_8000': False,
        'unrelated_8080_health_only': False,
        'spoof_lab_in_description': False,
        'wildcard_ports': [],
        'pf_fail_ports': [],
        'pf_stay_alive_secs': 0,
    }
    state.update(overrides)
    state_file.write_text(json.dumps(state), encoding='utf-8')
    proc_version_file = tmp_path / 'proc_version'
    proc_version_file.write_text(state['proc_version'], encoding='utf-8')

    for util in (
        'bash', 'sh', 'awk', 'grep', 'sed', 'tr', 'wc', 'head', 'cat',
        'mktemp', 'mkdir', 'rm', 'cp', 'df', 'dirname', 'env', 'printf',
        'test', 'nohup', 'setsid', 'sleep', 'ps', 'kill', 'python3',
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

    write_executable(
        bin_dir / 'ss',
        f"""#!/usr/bin/env python3
import fcntl, json
sf = {str(state_file)!r}
with open(sf + '.lock', 'a+') as lk:
    fcntl.flock(lk.fileno(), fcntl.LOCK_SH)
    s = json.loads(open(sf).read())
print('State   Recv-Q Send-Q Local Address:Port Peer Address:Port')
for p in s.get('wildcard_ports', []):
    print(f'LISTEN  0      128    0.0.0.0:{{p}}       0.0.0.0:*')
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

    write_executable(
        staging_dir / 'girus',
        f"""#!/usr/bin/env python3
import fcntl, json, os, sys
sf = {str(state_file)!r}
lf = {str(log_file)!r}
args = sys.argv[1:]
with open(lf, 'a') as f:
    f.write('girus ' + ' '.join(args) + '\\n')

def save_state(obj):
    tmp = f'{{sf}}.{{os.getpid()}}.tmp'
    with open(tmp, 'w') as fh:
        fh.write(json.dumps(obj))
    os.replace(tmp, sf)

with open(sf + '.lock', 'a+') as lk:
    fcntl.flock(lk.fileno(), fcntl.LOCK_EX)
    s = json.loads(open(sf).read())
    if args[:1] == ['version']:
        print(s['girus_version'])
        sys.exit(0)
    if args[:1] == ['update']:
        sys.stderr.write('ERROR: setup.sh must not auto-update girus\\n')
        sys.exit(96)
    if args[:2] == ['create', 'cluster']:
        if 'girus' not in s['kind_clusters']:
            s['kind_clusters'].append('girus')
        if 'kind-girus' not in s['contexts']:
            s['contexts'].append('kind-girus')
        # Simula efeito colateral real do kind create cluster alterando o current-context
        s['current_context'] = 'kind-girus'
        if s['create_cluster_rc'] != 0:
            save_state(s)
            sys.stderr.write('ERROR: simulated girus create cluster failure\\n')
            sys.exit(s['create_cluster_rc'])
        s['girus_ns_exists'] = True
        s['backend_exists'] = True
        s['frontend_exists'] = True
        s['girus_base_resources_exists'] = True
        s['admin_crb_exists'] = True
        if '--skip-port-forward' in args:
            s['api_up'] = False
            s['ui_up'] = False
        save_state(s)
        print('Cluster Girus criado')
        sys.exit(0)
sys.exit(0)
""",
    )
    write_executable(
        staging_dir / 'kind',
        f"""#!/usr/bin/env python3
import fcntl, json, os, sys
sf = {str(state_file)!r}
lf = {str(log_file)!r}
args = sys.argv[1:]
with open(lf, 'a') as f:
    f.write('kind ' + ' '.join(args) + '\\n')

def save_state(obj):
    tmp = f'{{sf}}.{{os.getpid()}}.tmp'
    with open(tmp, 'w') as fh:
        fh.write(json.dumps(obj))
    os.replace(tmp, sf)

with open(sf + '.lock', 'a+') as lk:
    fcntl.flock(lk.fileno(), fcntl.LOCK_EX)
    s = json.loads(open(sf).read())
    if args[:2] == ['get', 'clusters']:
        for c in s['kind_clusters']:
            print(c)
        sys.exit(0)
    if args[:2] == ['create', 'cluster'] and '--name' in args:
        cname = args[args.index('--name') + 1]
        ctx = f'kind-{{cname}}'
        if cname not in s['kind_clusters']:
            s['kind_clusters'].append(cname)
        if ctx not in s['contexts']:
            s['contexts'].append(ctx)
        s['current_context'] = ctx
        if cname == 'iteam-k8s-lab' and s.get('iteam_k8s_create_rc', 0) != 0:
            save_state(s)
            sys.stderr.write('ERROR: simulated kind create cluster failure\\n')
            sys.exit(s['iteam_k8s_create_rc'])
        save_state(s)
        print(f'Cluster "{{cname}}" created')
        sys.exit(0)
    if args[:2] == ['get', 'kubeconfig'] and '--name' in args:
        cname = args[args.index('--name') + 1]
        if cname not in s['kind_clusters']:
            sys.exit(1)
        host = f'{{cname}}-control-plane' if '--internal' in args else '127.0.0.1'
        print(f'''apiVersion: v1
kind: Config
clusters:
- cluster:
    certificate-authority-data: ZHVtbXktY2E=
    server: https://{{host}}:6443
  name: kind-{{cname}}
contexts:
- context:
    cluster: kind-{{cname}}
    user: kind-{{cname}}
  name: kind-{{cname}}
current-context: kind-{{cname}}
users:
- name: kind-{{cname}}
  user:
    client-certificate-data: ZHVtbXktY2VydA==
    client-key-data: ZHVtbXkta2V5
''')
        sys.exit(0)
sys.exit(1)
""",
    )
    write_executable(
        staging_dir / 'kubectl',
        f"""#!/usr/bin/env python3
import base64, fcntl, json, os, re, sys, time
sf = {str(state_file)!r}
lf = {str(log_file)!r}
lockf = sf + '.lock'
args = sys.argv[1:]
with open(lf, 'a') as f:
    f.write('kubectl ' + ' '.join(args) + '\\n')

def save_state(obj):
    tmp = f'{{sf}}.{{os.getpid()}}.tmp'
    with open(tmp, 'w') as fh:
        fh.write(json.dumps(obj))
    os.replace(tmp, sf)

stdin_text = ''
if len(args) >= 5 and args[2:4] == ['apply', '-f'] and args[4] == '-':
    stdin_text = sys.stdin.read()

stay_alive = 0
with open(lockf, 'a+') as lk:
    fcntl.flock(lk.fileno(), fcntl.LOCK_EX)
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

    if args[:2] == ['config', 'use-context'] and len(args) == 3:
        target = args[2]
        if target not in s['contexts']:
            sys.exit(1)
        s['current_context'] = target
        save_state(s)
        print(f'Switched to context "{{target}}".')
        sys.exit(0)

    if len(args) < 3 or args[0] != '--context' or args[1] not in ('kind-girus', 'kind-iteam-k8s-lab'):
        sys.stderr.write(f'ERROR: missing or invalid explicit --context in {{args}}\\n')
        sys.exit(98)

    ctx = args[1]
    rest = args[2:]

    if ctx == 'kind-iteam-k8s-lab':
        if rest[:2] == ['get', 'namespace'] and rest[2] == 'girus':
            sys.exit(0 if s.get('iteam_k8s_has_girus_ns') else 1)

        if rest[:1] == ['wait'] and '--for=condition=Ready' in rest:
            sys.exit(0 if s.get('iteam_k8s_node_ready', True) else 1)

        if rest[:2] == ['get', 'nodes']:
            print(s.get('iteam_k8s_node_ip', '172.18.0.3'))
            sys.exit(0)

        if rest[:3] == ['get', 'configmap', 'coredns']:
            cf = s.get('coredns_corefile_lab', '')
            if '-o' in rest and 'jsonpath={{.data.Corefile}}' in rest:
                print(cf)
                sys.exit(0)
            if '-o' in rest and 'yaml' in rest:
                indented = '\\n'.join('    ' + ln for ln in cf.splitlines())
                print(f'apiVersion: v1\\nkind: ConfigMap\\nmetadata:\\n  name: coredns\\n  namespace: kube-system\\ndata:\\n  Corefile: |\\n{{indented}}')
                sys.exit(0)

        if rest[:2] == ['apply', '-f'] and rest[2] == '-':
            text = stdin_text
            m_cf = re.search(r'Corefile:\\s*\\|\\n((?:    .*\\n?)+)', text)
            if m_cf:
                lines = [ln[4:] if ln.startswith('    ') else ln for ln in m_cf.group(1).splitlines()]
                s['coredns_corefile_lab'] = '\\n'.join(lines).strip()
                save_state(s)
            print('configmap/coredns configured')
            sys.exit(0)

        if rest[:2] == ['rollout', 'restart'] and 'deployment/coredns' in rest:
            s.setdefault('coredns_restarted', []).append(ctx)
            save_state(s)
            print('deployment.apps/coredns restarted')
            sys.exit(0)

        if rest[:2] == ['rollout', 'status'] and 'deployment/coredns' in rest:
            print('deployment "coredns" successfully rolled out')
            sys.exit(0)

        sys.stderr.write(f'ERROR: unexpected command on kind-iteam-k8s-lab: {{rest}}\\n')
        sys.exit(1)

    if rest[:2] == ['get', 'namespace'] and rest[2] == 'girus':
        sys.exit(0 if s['girus_ns_exists'] else 1)

    if rest[:2] == ['get', 'namespace'] and rest[2] == 'lab-test-user':
        sys.exit(0 if s.get('lab_test_user_ns_exists', True) else 1)

    if rest[:3] == ['create', 'namespace', 'lab-test-user'] and '--dry-run=client' in rest:
        print('apiVersion: v1\\nkind: Namespace\\nmetadata:\\n  name: lab-test-user')
        sys.exit(0)

    if rest[:3] == ['get', 'deployment', 'girus-backend']:
        sys.exit(0 if s['backend_exists'] else 1)

    if rest[:3] == ['get', 'deployment', 'girus-frontend']:
        sys.exit(0 if s.get('frontend_exists', True) else 1)

    if rest[:3] == ['get', 'service', 'girus-backend']:
        sys.exit(0 if s.get('girus_base_resources_exists', True) else 1)

    if rest[:3] == ['get', 'configmap', 'girus-config']:
        sys.exit(0 if s.get('girus_base_resources_exists', True) else 1)

    if rest[:3] == ['get', 'clusterrolebinding', 'lab-test-user-admin-access']:
        sys.exit(0 if s.get('admin_crb_exists', False) else 1)

    if rest[:3] == ['delete', 'clusterrolebinding', 'lab-test-user-admin-access']:
        s['admin_crb_exists'] = False
        s.setdefault('deleted_resources', []).append('clusterrolebinding/lab-test-user-admin-access')
        save_state(s)
        print('clusterrolebinding.rbac.authorization.k8s.io "lab-test-user-admin-access" deleted')
        sys.exit(0)

    if rest[:4] == ['create', 'secret', 'generic', 'iteam-k8s-lab-kubeconfig']:
        from_arg = next((a for a in rest if a.startswith('--from-file=config=')), '')
        if not from_arg:
            sys.exit(1)
        src_path = from_arg.split('=', 2)[2]
        raw_bytes = open(src_path, 'rb').read()
        b64 = base64.b64encode(raw_bytes).decode('ascii')
        print(f'apiVersion: v1\\nkind: Secret\\nmetadata:\\n  name: iteam-k8s-lab-kubeconfig\\n  namespace: lab-test-user\\ndata:\\n  config: {{b64}}')
        sys.exit(0)

    if rest[:3] == ['get', 'configmap', 'coredns']:
        cf = s.get('coredns_corefile_girus', '')
        if '-o' in rest and 'jsonpath={{.data.Corefile}}' in rest:
            print(cf)
            sys.exit(0)
        if '-o' in rest and 'yaml' in rest:
            indented = '\\n'.join('    ' + ln for ln in cf.splitlines())
            print(f'apiVersion: v1\\nkind: ConfigMap\\nmetadata:\\n  name: coredns\\n  namespace: kube-system\\ndata:\\n  Corefile: |\\n{{indented}}')
            sys.exit(0)

    if rest[:2] == ['apply', '-f']:
        fpath = rest[2]
        if fpath == '-':
            text = stdin_text
            docs = [d.strip() for d in re.split(r'^---\\s*$', text, flags=re.M) if d.strip()]
            for doc in docs:
                mk = re.search(r'^kind:\\s*(\\S+)', doc, re.M)
                mn = re.search(r'^  name:\\s*(\\S+)', doc, re.M)
                mns = re.search(r'^  namespace:\\s*(\\S+)', doc, re.M)
                kind = mk.group(1) if mk else ''
                name = mn.group(1) if mn else ''
                ns = mns.group(1) if mns else ''
                s.setdefault('applied_manifests', []).append([kind, name, ns])
                if kind == 'Deployment' and name == 'girus-backend':
                    s['backend_exists'] = True
                    s['recovered_backend_yaml'] = doc
                elif kind == 'Deployment' and name == 'girus-frontend':
                    s['frontend_exists'] = True
                    s['recovered_frontend_yaml'] = doc
                elif kind == 'Namespace' and name == 'lab-test-user':
                    s['lab_test_user_ns_exists'] = True
                elif kind == 'Secret' and name == 'iteam-k8s-lab-kubeconfig':
                    mb = re.search(r'^  config:\\s*(\\S+)', doc, re.M)
                    if mb:
                        s['lab_kubeconfig_secret_data'] = base64.b64decode(mb.group(1)).decode('utf-8')
                elif kind == 'ConfigMap' and name == 'coredns':
                    m_cf = re.search(r'Corefile:\\s*\\|\\n((?:    .*\\n?)+)', doc)
                    if m_cf:
                        lines = [ln[4:] if ln.startswith('    ') else ln for ln in m_cf.group(1).splitlines()]
                        s['coredns_corefile_girus'] = '\\n'.join(lines).strip()
            save_state(s)
            print('applied stdin manifests')
            sys.exit(0)

        text = open(fpath, encoding='utf-8').read()
        m = re.search(r'^  name:\\s*(\\S+)', text, re.M)
        if not m:
            sys.exit(1)
        cm = m.group(1)
        if cm not in s['applied_cms']:
            s['applied_cms'].append(cm)
        save_state(s)
        print(f'configmap/{{cm}} configured')
        sys.exit(0)

    if rest[:2] == ['rollout', 'restart']:
        if 'deployment/coredns' in rest:
            s.setdefault('coredns_restarted', []).append(ctx)
        else:
            s['api_up'] = False
        save_state(s)
        print('restarted')
        sys.exit(0)

    if rest[:2] == ['rollout', 'status']:
        if s['rollout_status_rc'] != 0:
            sys.stderr.write('error: timed out waiting for the condition\\n')
            sys.exit(s['rollout_status_rc'])
        print('deployment successfully rolled out')
        sys.exit(0)

    if rest[:2] == ['get', 'configmap']:
        print(' '.join(s['applied_cms']))
        sys.exit(0)

    if rest[:1] == ['port-forward']:
        if '--address' not in rest or rest[rest.index('--address') + 1] != '127.0.0.1':
            sys.stderr.write(f'ERROR: port-forward must bind strictly to 127.0.0.1: {{rest}}\\n')
            sys.exit(97)
        for p in s.get('pf_fail_ports', []):
            if f'{{p}}:' in ' '.join(rest):
                sys.stderr.write(f'Unable to listen on port {{p}}: bind: address already in use\\n')
                sys.exit(1)
        if 'svc/girus-backend' in rest and s['allow_api_up']:
            s['api_up'] = True
        if 'svc/girus-frontend' in rest and s['allow_ui_up']:
            s['ui_up'] = True
        stay_alive = s.get('pf_stay_alive_secs', 0)
        save_state(s)

if stay_alive > 0:
    time.sleep(stay_alive)
sys.exit(0)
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
import fcntl, json, shutil, sys
sf = {str(state_file)!r}
lf = {str(log_file)!r}
lockf = sf + '.lock'
args = sys.argv[1:]
with open(lf, 'a') as f:
    f.write('curl ' + ' '.join(args) + '\\n')
with open(lockf, 'a+') as lk:
    fcntl.flock(lk.fileno(), fcntl.LOCK_SH)
    s = json.loads(open(sf).read())

if '-o' in args:
    out_path = args[args.index('-o') + 1]
    shutil.copy2({str(installer_payload)!r}, out_path)
    sys.exit(0)

url = next((a for a in args if a.startswith('http://') or a.startswith('https://')), '')

# Porta 8000 (frontend)
if '127.0.0.1:8000' in url:
    if s.get('unrelated_8000'):
        if url.rstrip('/').endswith(':8000'):
            print('<html><body><h1>Directory listing for /tmp</h1></body></html>')
            sys.exit(0)
        sys.exit(22)  # 404 para /api/v1/health e /api/v1/templates
    if not s['ui_up']:
        sys.exit(7)
    if '/api/v1/health' in url:
        if s['api_up']:
            print('{{"status":"ok"}}')
            sys.exit(0)
        sys.exit(22)
    if '/api/v1/templates' in url:
        if s['api_up']:
            if s.get('spoof_lab_in_description'):
                payload = {{'templates': [{{'name': 'outro-lab', 'description': ' '.join(s['loaded_templates'])}}]}}
            else:
                payload = {{'templates': [{{'name': tid, 'title': tid}} for tid in s['loaded_templates']]}}
            print(json.dumps(payload))
            sys.exit(0)
        sys.exit(22)
    print('<html><title>GIRUS</title></html>')
    sys.exit(0)

# Porta 8080 (backend API)
if '127.0.0.1:8080' in url:
    if s.get('unrelated_8080_health_only'):
        if '/api/v1/health' in url:
            print('OK')
            sys.exit(0)
        sys.exit(22)
    if not s['api_up']:
        sys.exit(7)
    if '/api/v1/health' in url:
        print('{{"status":"ok"}}')
        sys.exit(0)
    if '/api/v1/templates' in url:
        if s.get('spoof_lab_in_description'):
            payload = {{'templates': [{{'name': 'outro-lab', 'description': ' '.join(s['loaded_templates'])}}]}}
        else:
            payload = {{'templates': [{{'name': tid, 'title': tid}} for tid in s['loaded_templates']]}}
        print(json.dumps(payload))
        sys.exit(0)

sys.exit(0)
""",
        )

    env = {
        'PATH': str(bin_dir),
        'HOME': str(tmp_path),
        'TMPDIR': str(tmp_path),
        'GIRUS_HEALTH_RETRIES': '10',
        'GIRUS_HEALTH_INTERVAL': '0.05',
        'PROC_VERSION_FILE': str(proc_version_file),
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
                api_up=False,
                ui_up=False,
            )
            rc, out, err = run_setup(env, ['--yes'])
            self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
            self.assertIn('Terminal não interativo detectado', err)
            log = log_file.read_text(encoding='utf-8')
            self.assertIn('official-installer-executed', log)
            self.assertIn('girus create cluster --skip-browser --skip-port-forward', log)
            self.assertIn('kubectl --context kind-girus rollout restart deployment/girus-backend -n girus', log)
            self.assertIn('kubectl --context kind-girus port-forward -n girus --address 127.0.0.1 svc/girus-backend 8080:8080', log)
            self.assertIn('kubectl --context kind-girus port-forward -n girus --address 127.0.0.1 svc/girus-frontend 8000:80', log)
            self.assertNotIn('0.0.0.0', log)
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(sorted(state['applied_cms']), sorted(ALL_CONFIGMAPS))

    def test_context_restored_after_create_cluster_side_effect_and_failure(self):
        orig_ctx = 'arn:aws:eks:us-east-1:123:cluster/prod'
        # 1. Sucesso na criação: restaura contexto original
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, state_file = build_mock_env(
                Path(tmp),
                kind_clusters=[],
                contexts=[orig_ctx],
                current_context=orig_ctx,
                girus_ns_exists=False,
                backend_exists=False,
                api_up=False,
                ui_up=False,
            )
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(state['current_context'], orig_ctx)
            log = log_file.read_text(encoding='utf-8')
            self.assertIn(f'kubectl config use-context {orig_ctx}', log)
            for line in log.splitlines():
                if line.startswith('kubectl ') and not line.startswith('kubectl config '):
                    self.assertTrue(
                        '--context kind-girus' in line or '--context kind-iteam-k8s-lab' in line,
                        msg=f'Unexpected kubectl context in: {line}',
                    )

        # 2. Falha no girus create cluster após alterar contexto: trap EXIT deve restaurar contexto
        with tempfile.TemporaryDirectory() as tmp:
            env, _, state_file = build_mock_env(
                Path(tmp),
                kind_clusters=[],
                contexts=[orig_ctx],
                current_context=orig_ctx,
                create_cluster_rc=1,
                girus_ns_exists=False,
                backend_exists=False,
            )
            rc, _, _ = run_setup(env)
            self.assertNotEqual(rc, 0)
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(state['current_context'], orig_ctx)

    def test_fresh_install_authorization_controls(self):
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
                api_up=False,
                ui_up=False,
            )
            rc, combined = run_setup_pty(env, 's\n')
            self.assertEqual(rc, 0, msg=combined)
            self.assertIn('official-installer-executed', log_file.read_text(encoding='utf-8'))
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(sorted(state['applied_cms']), sorted(ALL_CONFIGMAPS))

    def test_existing_install_reuses_cluster_and_does_not_auto_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, state_file = build_mock_env(
                Path(tmp),
                girus_version='versão do girus-cli: 0.5.0',
            )
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
            log = log_file.read_text(encoding='utf-8')
            self.assertNotIn('official-installer-executed', log)
            self.assertNotIn('girus update', log)
            self.assertNotIn('girus create cluster', log)
            self.assertNotIn('delete', log)
            self.assertIn('v0.6.1', out)
            self.assertIn('não são atualizadas automaticamente', out)
            self.assertIn('kubectl --context kind-girus port-forward -n girus --address 127.0.0.1 svc/girus-backend 8080:8080', log)
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(sorted(state['applied_cms']), sorted(ALL_CONFIGMAPS))

    def test_does_not_kill_third_party_or_other_cluster_port_forward(self):
        """Não pode encerrar processo de terceiro nem port-forward de outro cluster."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            env, _, _ = build_mock_env(tmp_path)
            third_party = subprocess.Popen(['sleep', '30'])
            other_cluster_pf = subprocess.Popen(
                ['python3', '-c', 'import time; time.sleep(30)', '--context', 'arn:aws:eks:prod', 'port-forward', 'svc/girus-backend', '9090:8080']
            )
            try:
                girus_dir = tmp_path / '.girus'
                girus_dir.mkdir(parents=True, exist_ok=True)
                (girus_dir / 'setup-pf-backend.pid').write_text(f'{other_cluster_pf.pid}\n', encoding='utf-8')
                (girus_dir / 'setup-pf-frontend.pid').write_text(f'{third_party.pid}\n', encoding='utf-8')
                rc, out, err = run_setup(env)
                self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
                self.assertIsNone(third_party.poll(), msg='setup.sh encerrou processo de terceiro!')
                self.assertIsNone(other_cluster_pf.poll(), msg='setup.sh encerrou port-forward de outro cluster!')
            finally:
                for proc in (third_party, other_cluster_pf):
                    if proc.poll() is None:
                        proc.terminate()
                        proc.wait(timeout=5)

    def test_rejects_unrelated_http_services_on_8000_and_8080(self):
        """Regressão DEF-01/DEF-02: HTTP 200 de serviços alheios em 8000/8080 não pode gerar falso positivo."""
        # Serviço não relacionado respondendo 200 em 127.0.0.1:8000 (404 em /api/v1/*)
        with tempfile.TemporaryDirectory() as tmp:
            env, _, _ = build_mock_env(Path(tmp), unrelated_8000=True, allow_ui_up=False)
            rc, out, err = run_setup(env)
            self.assertNotEqual(rc, 0, msg=f'Falso positivo com serviço alheio na porta 8000!\nstdout={out}\nstderr={err}')
            self.assertNotIn('preparado e verificado com sucesso', out)

        # Serviço não relacionado respondendo 200 em 127.0.0.1:8080/api/v1/health (404 em /templates)
        with tempfile.TemporaryDirectory() as tmp:
            env, _, _ = build_mock_env(Path(tmp), unrelated_8080_health_only=True, allow_api_up=False)
            rc, out, err = run_setup(env)
            self.assertNotEqual(rc, 0, msg=f'Falso positivo com serviço alheio na porta 8080!\nstdout={out}\nstderr={err}')
            self.assertNotIn('preparado e verificado com sucesso', out)

        # JSON /api/v1/templates com IDs apenas na descrição (não em .templates[].name)
        with tempfile.TemporaryDirectory() as tmp:
            env, _, _ = build_mock_env(Path(tmp), spoof_lab_in_description=True)
            rc, out, err = run_setup(env)
            self.assertNotEqual(rc, 0, msg=f'Falso positivo com lab ID fora de .templates[].name!\nstdout={out}\nstderr={err}')
            self.assertNotIn('preparado e verificado com sucesso', out)

    def test_rejects_preexisting_wildcard_0000_exposure(self):
        """Regressão DEF-03: exposição preexistente em 0.0.0.0:8000/8080 não pode ser aceita silenciosamente."""
        for port in (8000, 8080):
            with self.subTest(port=port):
                with tempfile.TemporaryDirectory() as tmp:
                    env, _, _ = build_mock_env(Path(tmp), wildcard_ports=[port])
                    rc, out, err = run_setup(env)
                    self.assertNotEqual(rc, 0, msg=f'Aceitou silenciosamente exposição em 0.0.0.0:{port}!')
                    self.assertIn('0.0.0.0', err, msg=f'stderr={err}')
                    self.assertNotIn('preparado e verificado com sucesso', out)

    def test_cleans_up_newly_started_port_forward_on_partial_failure(self):
        """Regressão DEF-04: port-forward iniciado na execução atual não pode ficar órfão se verificação falhar."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            env, _, _ = build_mock_env(
                tmp_path,
                loaded_templates=ALL_LAB_IDS[:-1],  # força falha em verify_labs_and_endpoints
                pf_stay_alive_secs=30,
            )
            rc, _, _ = run_setup(env)
            self.assertNotEqual(rc, 0)
            pid_file = tmp_path / '.girus' / 'setup-pf-backend.pid'
            if pid_file.exists():
                pid = int(pid_file.read_text(encoding='utf-8').strip())
                try:
                    with self.assertRaises(ProcessLookupError, msg=f'Port-forward órfão ainda vivo (PID {pid})!'):
                        os.kill(pid, 0)
                finally:
                    try:
                        os.kill(pid, 15)
                    except ProcessLookupError:
                        pass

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
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, _ = build_mock_env(
                Path(tmp),
                contexts=['arn:aws:eks:us-east-1:123:cluster/prod', 'kind-girus', 'kind-iteam-k8s-lab'],
                current_context='arn:aws:eks:us-east-1:123:cluster/prod',
            )
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'{out}\n{err}')
            log = log_file.read_text(encoding='utf-8')
            self.assertNotIn('use-context', log)
            self.assertNotIn('cluster/prod', log)
            self.assertIn('Contexto atual do kubectl', out)

        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, _ = build_mock_env(Path(tmp), girus_ns_exists=False)
            rc, _, err = run_setup(env)
            self.assertNotEqual(rc, 0)
            self.assertIn('não possui o namespace', err)
            log = log_file.read_text(encoding='utf-8')
            self.assertNotIn('apply -f', log)
            self.assertNotIn('delete', log)

    def test_fails_when_api_or_web_ui_is_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, _, _ = build_mock_env(Path(tmp), api_up=False, allow_api_up=False)
            rc, out, err = run_setup(env)
            self.assertNotEqual(rc, 0)
            self.assertIn('API do Girus', err)
            self.assertNotIn('preparado e verificado com sucesso', out)

        with tempfile.TemporaryDirectory() as tmp:
            env, _, _ = build_mock_env(Path(tmp), ui_up=False, allow_ui_up=False)
            rc, out, err = run_setup(env)
            self.assertNotEqual(rc, 0)
            self.assertIn('Interface web do Girus', err)
            self.assertNotIn('preparado e verificado com sucesso', out)

    def test_dependency_and_verification_failures(self):
        cases = [
            ({'docker_installed': False}, 'docker'),
            ({'docker_running': False}, 'daemon'),
            ({'git_installed': False}, 'git'),
            ({'curl_installed': False}, 'curl'),
            ({'kind_installed': False}, 'kind'),
            ({'kubectl_installed': False}, 'kubectl'),
            ({'uname_s': 'MINGW64_NT-10.0'}, 'WSL2'),
            ({'rollout_status_rc': 1}, 'rollout'),
            ({'pf_fail_ports': [8080], 'api_up': False, 'allow_api_up': False}, '8080'),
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

    def test_recovery_after_girus_stop(self):
        orig_ctx = 'arn:aws:eks:us-east-1:123:cluster/prod'
        # 1. Both deployments missing (post girus stop) while girus-config/service exist
        with tempfile.TemporaryDirectory() as tmp:
            env, _, state_file = build_mock_env(
                Path(tmp),
                contexts=[orig_ctx, 'kind-girus', 'kind-iteam-k8s-lab'],
                current_context=orig_ctx,
                backend_exists=False,
                frontend_exists=False,
                girus_base_resources_exists=True,
                api_up=False,
                ui_up=False,
            )
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
            self.assertIn("cenário pós 'girus stop'", out)
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(state['current_context'], orig_ctx)
            self.assertTrue(state['backend_exists'])
            self.assertTrue(state['frontend_exists'])
            self.assertEqual(sorted(state['applied_cms']), sorted(ALL_CONFIGMAPS))
            self.assertIn('serviceAccountName: girus-sa', state['recovered_backend_yaml'])
            self.assertIn('LAB_DEFAULT_IMAGE', state['recovered_backend_yaml'])
            self.assertIn('GIN_MODE', state['recovered_backend_yaml'])
            self.assertIn('config-volume', state['recovered_backend_yaml'])
            self.assertIn('nginx-config', state['recovered_frontend_yaml'])

        # 2. Partial stop (only frontend missing)
        with tempfile.TemporaryDirectory() as tmp:
            env, _, state_file = build_mock_env(
                Path(tmp),
                backend_exists=True,
                frontend_exists=False,
                girus_base_resources_exists=True,
                ui_up=False,
            )
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertTrue(state['frontend_exists'])

        # 3. Fail-closed when deployments AND base resources are missing (not a Girus cluster)
        with tempfile.TemporaryDirectory() as tmp:
            env, _, state_file = build_mock_env(
                Path(tmp),
                backend_exists=False,
                frontend_exists=False,
                girus_base_resources_exists=False,
            )
            rc, _, err = run_setup(env)
            self.assertNotEqual(rc, 0)
            self.assertIn('recursos base', err)
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertFalse(state['backend_exists'])

    def test_isolated_k8s_lab_cluster_rbac_and_failure_context_restore(self):
        orig_ctx = 'arn:aws:eks:us-east-1:123:cluster/prod'
        with tempfile.TemporaryDirectory() as tmp:
            env, log_file, state_file = build_mock_env(
                Path(tmp),
                kind_clusters=['girus'],
                contexts=[orig_ctx, 'kind-girus'],
                current_context=orig_ctx,
                admin_crb_exists=True,
                iteam_k8s_node_ip='172.18.0.5',
            )
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(state['current_context'], orig_ctx)
            self.assertIn('iteam-k8s-lab', state['kind_clusters'])
            self.assertFalse(state['admin_crb_exists'])
            self.assertIn('clusterrolebinding/lab-test-user-admin-access', state['deleted_resources'])
            self.assertIn('https://172.18.0.5:6443', state['lab_kubeconfig_secret_data'])
            self.assertNotIn('iteam-k8s-lab-control-plane', state['lab_kubeconfig_secret_data'])
            applied = state['applied_manifests']
            self.assertIn(['Role', 'iteam-k8s-lab-kubeconfig-reader', 'lab-test-user'], applied)
            self.assertIn(['RoleBinding', 'iteam-k8s-lab-kubeconfig-reader', 'lab-test-user'], applied)
            log = log_file.read_text(encoding='utf-8')
            self.assertIn('kind create cluster --name iteam-k8s-lab', log)
            self.assertIn('kind get kubeconfig --name iteam-k8s-lab --internal', log)

        # Failure creating iteam-k8s-lab must still restore ORIG_CONTEXT via trap EXIT
        with tempfile.TemporaryDirectory() as tmp:
            env, _, state_file = build_mock_env(
                Path(tmp),
                kind_clusters=['girus'],
                contexts=[orig_ctx, 'kind-girus'],
                current_context=orig_ctx,
                iteam_k8s_create_rc=1,
            )
            rc, _, _ = run_setup(env)
            self.assertNotEqual(rc, 0)
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertEqual(state['current_context'], orig_ctx)

    def test_port_forward_persists_after_setup_exits(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            env, _, _ = build_mock_env(
                tmp_path,
                api_up=False,
                ui_up=False,
                pf_stay_alive_secs=15,
            )
            pids = []
            try:
                proc = subprocess.run(
                    [str(SETUP_SH)],
                    cwd=str(ROOT),
                    env=env,
                    stdin=subprocess.DEVNULL,
                    text=True,
                    capture_output=True,
                    start_new_session=True,
                )
                self.assertEqual(proc.returncode, 0, msg=f'stdout={proc.stdout}\nstderr={proc.stderr}')
                for name in ('setup-pf-backend.pid', 'setup-pf-frontend.pid'):
                    pid_file = tmp_path / '.girus' / name
                    self.assertTrue(pid_file.is_file(), msg=f'Missing {name}')
                    pid = int(pid_file.read_text(encoding='utf-8').strip())
                    pids.append(pid)
                    os.kill(pid, 0)
                    if shutil.which('setsid'):
                        self.assertNotEqual(os.getsid(pid), os.getsid(os.getpid()))
            finally:
                for pid in pids:
                    try:
                        os.kill(pid, 15)
                    except ProcessLookupError:
                        pass

    def test_wsl2_coredns_diagnostics_and_upstream_validation(self):
        # 1. WSL2 warning + tip without GIRUS_COREDNS_UPSTREAM
        with tempfile.TemporaryDirectory() as tmp:
            env, _, state_file = build_mock_env(
                Path(tmp),
                proc_version='Linux version 5.15.153.1-microsoft-standard-WSL2',
            )
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
            self.assertIn('WSL2 detectado', err)
            self.assertIn('GIRUS_COREDNS_UPSTREAM="1.1.1.1 8.8.8.8"', out)
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertIn('/etc/resolv.conf', state['coredns_corefile_girus'])
            self.assertEqual(state['coredns_restarted'], [])

        # 2. Valid GIRUS_COREDNS_UPSTREAM patches CoreDNS on both clusters
        with tempfile.TemporaryDirectory() as tmp:
            env, _, state_file = build_mock_env(Path(tmp))
            env['GIRUS_COREDNS_UPSTREAM'] = '1.1.1.1 8.8.8.8'
            rc, out, err = run_setup(env)
            self.assertEqual(rc, 0, msg=f'stdout={out}\nstderr={err}')
            state = json.loads(state_file.read_text(encoding='utf-8'))
            self.assertIn('forward . 1.1.1.1 8.8.8.8', state['coredns_corefile_girus'])
            self.assertIn('forward . 1.1.1.1 8.8.8.8', state['coredns_corefile_lab'])
            self.assertEqual(sorted(state['coredns_restarted']), ['kind-girus', 'kind-iteam-k8s-lab'])

        # 3. Invalid GIRUS_COREDNS_UPSTREAM values are safely rejected
        for bad_val in ('1.1.1.1; rm -rf /', '999.1.1.1', 'dns.google', '   '):
            with self.subTest(bad_val=bad_val):
                with tempfile.TemporaryDirectory() as tmp:
                    env, log_file, _ = build_mock_env(Path(tmp))
                    env['GIRUS_COREDNS_UPSTREAM'] = bad_val
                    rc, _, err = run_setup(env)
                    self.assertNotEqual(rc, 0)
                    self.assertIn('GIRUS_COREDNS_UPSTREAM', err)
                    self.assertEqual(log_file.read_text(encoding='utf-8'), '')


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
