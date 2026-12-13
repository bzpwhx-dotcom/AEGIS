"""AEGIS v1.1 - validazione e risoluzione del routing approvato.

Valida la forma di una policy, calcola il digest per l'approvazione esplicita,
risolve una categoria in coordinatore / deterministico / worker. Non verifica
l'identita' reale del modello, i budget o i permessi: quelli restano al runtime.
"""
import argparse, hashlib, json, re, shutil, subprocess, sys, platform
from pathlib import Path

CRITICAL = {'architecture', 'methodology', 'strategy', 'security_decision', 'final_verification'}
CATEGORIES = CRITICAL | set('search mechanical git tests_run documentation exploration simple_code '
                            'tests_write complex_code debugging specialist_review'.split())
PROVIDER_RE = re.compile(r'^[a-z0-9][a-z0-9_-]{0,31}$')
AGENT_CLIS = ('claude', 'codex')


def digest(p):
    return hashlib.sha256(json.dumps(p, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def req(d, key, ctx):
    if not isinstance(d, dict) or key not in d:
        raise ValueError(f'{ctx}: campo obbligatorio mancante "{key}"')
    return d[key]


def validate(p):
    providers = req(p, 'providers', 'policy')
    models = req(p, 'models', 'policy')
    routes = req(p, 'routes', 'policy')
    if not isinstance(providers, list) or not providers:
        raise ValueError('providers: lista non vuota richiesta')
    for pr in providers:
        if not isinstance(pr, str) or not PROVIDER_RE.match(pr):
            raise ValueError(f'providers: nome non valido {pr!r}')
    if len(set(providers)) != len(providers):
        raise ValueError('providers: duplicati')
    if req(p, 'git', 'policy') not in ('off', 'readonly', 'checkpoint', 'isolated'):
        raise ValueError('git: off | readonly | checkpoint | isolated')
    for k in ('api_spending', 'cross_provider', 'telemetry'):
        if type(req(p, k, 'policy')) is not bool:
            raise ValueError(f'{k}: booleano richiesto')
    delegation = p.get('delegation', True)
    if type(delegation) is not bool:
        raise ValueError('delegation: booleano richiesto')
    for k in ('max_parallel', 'max_attempts'):
        v = req(p, k, 'policy')
        if type(v) is not int or v < 1:
            raise ValueError(f'{k}: intero >= 1 richiesto')
    if len(providers) > 1 and not p['cross_provider']:
        raise ValueError('piu\' provider richiedono cross_provider: true (autorizzazione al trasferimento di dati)')
    if not isinstance(models, list):
        raise ValueError('models: lista richiesta')
    by = {}
    for i, m in enumerate(models):
        ctx = f'models[{i}]'
        key = req(m, 'key', ctx)
        if key in by:
            raise ValueError(f'{ctx}: chiave duplicata {key!r}')
        if req(m, 'provider', ctx) not in providers:
            raise ValueError(f'{ctx}: provider {m["provider"]!r} non tra providers')
        if req(m, 'verified', ctx) is not True:
            raise ValueError(f'{ctx}: modello non verificato sull\'account')
        for k in ('key', 'id', 'display', 'source', 'checked_at'):
            v = req(m, k, ctx)
            if not isinstance(v, str) or not v.strip():
                raise ValueError(f'{ctx}: "{k}" deve essere una stringa non vuota')
        if not isinstance(req(m, 'efforts', ctx), list):
            raise ValueError(f'{ctx}: efforts deve essere una lista (anche vuota)')
        by[key] = m
    if not isinstance(routes, dict):
        raise ValueError('routes: oggetto richiesto')
    missing, unknown = CATEGORIES - set(routes), set(routes) - CATEGORIES
    if missing or unknown:
        raise ValueError(f'routes: categorie mancanti {sorted(missing)} sconosciute {sorted(unknown)}')
    for c, r in routes.items():
        kind = req(r, 'kind', f'routes.{c}')
        if kind not in ('worker', 'coordinator', 'deterministic'):
            raise ValueError(f'routes.{c}: kind {kind!r} non valido')
        if c in CRITICAL and kind != 'coordinator':
            raise ValueError(f'routes.{c}: categoria critica, deve restare al coordinatore')
        if kind == 'worker':
            if not delegation:
                raise ValueError(f'routes.{c}: worker non ammesso con delegation: false')
            mk = req(r, 'model', f'routes.{c}')
            if mk not in by:
                raise ValueError(f'routes.{c}: modello {mk!r} non definito in models')
            effort = r.get('effort')
            if effort is not None and effort not in by[mk]['efforts']:
                raise ValueError(f'routes.{c}: effort {effort!r} non supportato da {mk} {by[mk]["efforts"]}')
            if r.get('fallback', 'coordinator') not in set(by) | {'coordinator'}:
                raise ValueError(f'routes.{c}: fallback {r.get("fallback")!r} non definito')
    return p


def route(p, c, critical=False):
    validate(p)
    if c not in CATEGORIES:
        raise ValueError(f'categoria sconosciuta {c!r}; valide: {sorted(CATEGORIES)}')
    if critical or c in CRITICAL:
        return {'kind': 'coordinator'}
    if c == 'git' and p['git'] == 'off':
        return {'kind': 'blocked', 'reason': 'Git disabilitato dalla policy'}
    return p['routes'][c]


def doctor():
    out = {'platform': platform.system(), 'python': platform.python_version(), 'tools': {}}
    for name in AGENT_CLIS + ('git', 'rg', 'ruff', 'pytest', 'mypy', 'node', 'docker', 'uv'):
        path = shutil.which(name)
        out['tools'][name] = {'present': bool(path)}
        if path and name in AGENT_CLIS + ('git',):
            try:
                r = subprocess.run([path, '--version'], capture_output=True, text=True, timeout=5)
                out['tools'][name]['version'] = r.stdout.strip()[:200] if r.returncode == 0 else None
            except (OSError, subprocess.TimeoutExpired):
                pass
    if not any(out['tools'][n]['present'] for n in AGENT_CLIS):
        out['suggestion'] = ('nessuna CLI agente trovata: se il runtime non offre subagenti nativi verificati, '
                             'usa delegation: false (solo coordinatore e strumenti deterministici)')
    return out


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def approved(path):
    a = load(path)
    p = validate(req(a, 'policy', 'file approvato'))
    if req(a, 'digest', 'file approvato') != digest(p):
        raise ValueError('digest di approvazione non corrispondente: la policy e\' cambiata dopo l\'approvazione')
    return p


def main():
    a = argparse.ArgumentParser(description='Routing approvato AEGIS')
    s = a.add_subparsers(dest='cmd', required=True)
    s.add_parser('doctor')
    for name in ('digest', 'check', 'approve', 'route'):
        q = s.add_parser(name); q.add_argument('file')
        if name == 'approve':
            q.add_argument('output'); q.add_argument('--confirm', required=True)
        if name == 'route':
            q.add_argument('category'); q.add_argument('--critical', action='store_true')
    n = a.parse_args()
    if n.cmd == 'doctor':
        result = doctor()
    elif n.cmd == 'digest':
        result = digest(validate(load(n.file)))
    elif n.cmd == 'approve':
        p = validate(load(n.file)); d = digest(p)
        if d != n.confirm:
            raise ValueError('il digest confermato non corrisponde alla proposta')
        with open(n.output, 'x', encoding='utf-8') as f:
            json.dump({'digest': d, 'policy': p}, f, indent=2)
        result = {'saved': n.output, 'digest': d}
    elif n.cmd == 'check':
        approved(n.file); result = {'valid': True}
    else:
        result = route(approved(n.file), n.category, n.critical)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:
        main()
    except FileExistsError as e:
        print(f'file gia\' esistente, non sovrascrivo: {e.filename}', file=sys.stderr); sys.exit(2)
    except (ValueError, TypeError, OSError) as e:
        print(str(e), file=sys.stderr); sys.exit(2)
