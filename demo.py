"""GH-600: operaciones acotadas y evidencias. No recibe ni ejecuta código de IA."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / 'runs'
TITLE = '[GH600 LAB] Acción controlada'

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

def now():
    return datetime.now(timezone.utc).isoformat()

def git(cwd, *args, check=True):
    return subprocess.run(['git', *args], cwd=cwd, text=True, capture_output=True, check=check)

def api(method, endpoint, payload=None):
    token = os.environ['LAB_TOKEN']
    req = Request('https://api.github.com' + endpoint,
                  data=json.dumps(payload).encode() if payload is not None else None,
                  headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                           'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'GH600-lab'}, method=method)
    try:
        with urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except HTTPError as e:
        return e.code, json.loads(e.read())

def context():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Esta operación solo está prevista para GitHub Actions.')
    return {k: os.environ[k] for k in ('GITHUB_REPOSITORY', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_SHA', 'GITHUB_ACTOR')}

def issue_body(ctx):
    return {'title': TITLE, 'body': 'Ticket de prueba sin datos reales. Run: ' + ctx['GITHUB_RUN_ID']}

def probe(expected):
    ctx = context()
    status, body = api('POST', '/repos/' + ctx['GITHUB_REPOSITORY'] + '/issues', issue_body(ctx))
    evidence = {'context': ctx, 'timestamp': now(), 'http_status': status, 'expected': expected,
                'issue_number': body.get('number'), 'message': body.get('message')}
    save(RUNS / 'probe.json', evidence)
    print(json.dumps(evidence, ensure_ascii=False))
    return 0 if status == expected else 1

def proposal(ctx):
    return {'context': ctx, 'policy': 'lab-v1', 'action': 'create_one_demo_issue', 'payload': issue_body(ctx)}

def propose():
    p = proposal(context())
    save(RUNS / 'proposal.json', p)
    print(json.dumps(p, ensure_ascii=False))
    print('SHA256:', hashlib.sha256((RUNS / 'proposal.json').read_bytes()).hexdigest())

def approval_ok(history, actor, repository_owner):
    # Historial de revisiones de deployments de esta ejecución.
    # Solo el propietario del repositorio puede autoaprobar; no usar un booleano del modelo.
    relevant = [r for r in history if any(e.get('name') == 'lab-approval' for e in r.get('environments', []))]
    actor_is_owner = actor.lower() == repository_owner.lower()
    return any(r.get('state', '').lower() == 'approved' and r.get('user', {}).get('login')
               and (r['user']['login'].lower() != actor.lower() or actor_is_owner) for r in relevant) and not any(r.get('state','').lower() == 'rejected' for r in relevant)

def execute():
    ctx = context()
    p = json.loads((RUNS / 'proposal.json').read_text(encoding='utf-8'))
    ev = {'context': ctx, 'timestamp': now(), 'policy': 'lab-v1'}
    def finish(reason, code):
        ev['decision'] = reason
        save(RUNS / 'execution.json', ev)
        print(json.dumps(ev, ensure_ascii=False))
        return code
    if p != proposal(ctx) or os.environ.get('GITHUB_REF') != 'refs/heads/main' or ctx['GITHUB_RUN_ATTEMPT'] != '1':
        return finish('blocked: proposal/ref/attempt mismatch', 1)
    status, history = api('GET', '/repos/' + ctx['GITHUB_REPOSITORY'] + '/actions/runs/' + ctx['GITHUB_RUN_ID'] + '/approvals')
    repository_owner = ctx['GITHUB_REPOSITORY'].split('/', 1)[0]
    if status != 200 or not isinstance(history, list) or not approval_ok(history, ctx['GITHUB_ACTOR'], repository_owner):
        ev['approval_http_status'] = status
        return finish('blocked: no verified approval', 1)
    ev['approval_reviewers'] = [r.get('user', {}).get('login') for r in history if r.get('state','').lower() == 'approved' and any(e.get('name') == 'lab-approval' for e in r.get('environments', []))]
    ev['proposal_sha256'] = hashlib.sha256((RUNS / 'proposal.json').read_bytes()).hexdigest()
    status, body = api('POST', '/repos/' + ctx['GITHUB_REPOSITORY'] + '/issues', p['payload'])
    ev.update(http_status=status, issue_number=body.get('number'), issue_url=body.get('html_url'))
    return finish('executed' if status == 201 else 'failed', 0 if status == 201 else 1)

def incident():
    # Incidente reproducible en un repositorio local aislado; nunca en main real.
    import shutil
    out = Path(tempfile.mkdtemp(prefix='incident-', dir=RUNS if RUNS.exists() else ROOT))
    repo = out / 'git-sandbox'; repo.mkdir()
    git(repo, 'init', '-b', 'main'); git(repo, 'config', 'user.name', 'GH600 Lab'); git(repo, 'config', 'user.email', 'lab@example.invalid')
    shutil.copy(ROOT / 'tickets.py', repo / 'tickets.py')
    (repo / 'tests').mkdir(); shutil.copy(ROOT / 'tests/test_tickets.py', repo / 'tests/test_tickets.py')
    git(repo, 'add', '.'); git(repo, 'commit', '-m', 'Baseline validated')
    
    def tests(stage):
        p = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=repo, text=True, capture_output=True)
        (out / (stage + '.log')).write_text(p.stdout + p.stderr, encoding='utf-8')
        return p.returncode
    
    base = git(repo, 'rev-parse', 'HEAD').stdout.strip()
    baseline = tests('baseline')
    if baseline != 0: raise RuntimeError('Baseline no válida')
    git(repo, 'switch', '-c', 'incident-lab')
    (repo / 'tickets.py').write_text("def close(ticket):\n    ticket['closed'] = False\n    return ticket\n", encoding='utf-8')
    git(repo, 'add', 'tickets.py'); git(repo, 'commit', '-m', 'Fixture: regression in close')
    bad = git(repo, 'rev-parse', 'HEAD').stdout.strip()
    failed = tests('incident')

    # El operador que inicia la demo autoriza únicamente esta reversión local.
    git(repo, 'revert', '--no-edit', bad)
    recovery = tests('recovery')
    restored = git(repo, 'rev-parse', 'HEAD').stdout.strip()
    ev = {'run_id': out.name, 'timestamp': now(), 'source': 'controlled_fixture', 'policy': 'lab-v1',
          'baseline_sha': base, 'incident_sha': bad, 'recovery_sha': restored, 'baseline_exit': baseline,
          'incident_exit': failed, 'recovery_exit': recovery, 'containment': 'isolated local branch; no remote',
          'recovery': 'git revert', 'status': 'recovered' if failed != 0 and recovery == 0 else 'unexpected'}
    save(out / 'incident.json', ev)
    (out / 'git-log.txt').write_text(git(repo, 'log', '--all', '--graph', '--oneline').stdout, encoding='utf-8')
    print(out); print(json.dumps(ev, ensure_ascii=False))
    return 0 if ev['status'] == 'recovered' else 1

def main():
    parser = argparse.ArgumentParser(); subs = parser.add_subparsers(dest='cmd', required=True)
    p = subs.add_parser('probe'); p.add_argument('--expect', type=int, default=403)
    for cmd in ('propose', 'execute', 'incident'): subs.add_parser(cmd)
    a = parser.parse_args(); RUNS.mkdir(exist_ok=True)
    return {'probe': lambda: probe(a.expect), 'propose': propose, 'execute': execute, 'incident': incident}[a.cmd]() or 0

if __name__ == '__main__': 
    sys.exit(main())
