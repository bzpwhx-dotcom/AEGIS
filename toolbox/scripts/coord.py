"""AEGIS v1.1 - coordinamento tra piu' chat sullo stesso progetto/cartella.

Lavagna su file in <root>/.aegis: progetto, sessioni, workstream, giornale
append-only con catena di hash, ricevute e note di passaggio. Solo libreria
standard Python 3.9+. Nessuna rete, nessuna inferenza, nessuna azione esterna.

Non e' un confine di sicurezza: rende visibili e serializza le decisioni tra
chat che cooperano. I permessi reali restano quelli del runtime.
"""
import argparse, contextlib, hashlib, json, os, re, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath

SCHEMA = 'aegis.project/1'
VERSION = '1.1'
NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$')
STATUSES = ('open', 'claimed', 'submitted', 'accepted', 'blocked')
ACTIVE = ('claimed', 'submitted')
LOCK_STALE_SECONDS = 120
LOCK_WAIT_SECONDS = 10


class CoordError(Exception):
    pass


def now():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.strftime('%Y-%m-%dT%H:%M:%SZ')


def parse(ts):
    return datetime.strptime(ts, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def check_name(kind, value):
    if not isinstance(value, str) or not NAME_RE.match(value):
        raise CoordError(f'{kind} non valido: {value!r} (lettere, cifre, - e _, max 32)')
    return value


def norm_scope(value):
    """Percorso relativo POSIX. Una cartella termina con '/'."""
    if not isinstance(value, str) or not value.strip():
        raise CoordError('scope vuoto')
    raw = value.strip().replace('\\', '/')
    is_dir = raw.endswith('/')
    p = PurePosixPath(raw)
    if p.is_absolute() or '..' in p.parts or any(ch in raw for ch in '*?['):
        raise CoordError(f'scope non ammesso: {value!r} (relativo, senza .. e senza wildcard)')
    s = str(p)
    if s in ('.', ''):
        raise CoordError('scope uguale alla radice: dichiara cartelle o file specifici')
    if s == '.aegis' or s.startswith('.aegis/'):
        raise CoordError('.aegis e\' gestita solo da coord.py')
    return s + '/' if is_dir else s


def overlap(a, b):
    return a == b or (a.endswith('/') and b.startswith(a)) or (b.endswith('/') and a.startswith(b))


def inside(path, scope):
    return path == scope or (scope.endswith('/') and path.startswith(scope))


class Board:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.dir = self.root / '.aegis'

    # ---------- file helpers ----------
    def p(self, *parts):
        return self.dir.joinpath(*parts)

    def read(self, path):
        return json.loads(path.read_text(encoding='utf-8'))

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + f'.tmp{os.getpid()}')
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, path)

    def exists(self):
        return self.p('project.json').is_file()

    def project(self):
        if not self.exists():
            raise CoordError(f'nessun progetto AEGIS in {self.root} (esegui init)')
        return self.read(self.p('project.json'))

    def session(self, label):
        check_name('sessione', label)
        f = self.p('sessions', f'{label}.json')
        if not f.is_file():
            raise CoordError(f'sessione {label} sconosciuta (esegui join)')
        return self.read(f)

    def sessions(self):
        d = self.p('sessions')
        return {f.stem: self.read(f) for f in sorted(d.glob('*.json'))} if d.is_dir() else {}

    def ws(self, wid):
        check_name('workstream', wid)
        f = self.p('workstreams', f'{wid}.json')
        if not f.is_file():
            raise CoordError(f'workstream {wid} sconosciuto')
        return self.read(f)

    def all_ws(self):
        d = self.p('workstreams')
        return {f.stem: self.read(f) for f in sorted(d.glob('*.json'))} if d.is_dir() else {}

    def save_ws(self, w):
        self.write(self.p('workstreams', f"{w['id']}.json"), w)

    # ---------- lock ----------
    @contextlib.contextmanager
    def lock(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        lf = self.p('.lock')
        start = time.monotonic()
        broken = None
        while True:
            try:
                fd = os.open(lf, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f'{os.getpid()} {iso(now())}'.encode())
                os.close(fd)
                break
            except FileExistsError:
                try:
                    age = time.time() - lf.stat().st_mtime
                except FileNotFoundError:
                    continue
                if age > LOCK_STALE_SECONDS:
                    with contextlib.suppress(FileNotFoundError):
                        lf.unlink()
                    broken = round(age)
                    continue
                if time.monotonic() - start > LOCK_WAIT_SECONDS:
                    raise CoordError('lavagna occupata da un\'altra chat: riprova tra poco')
                time.sleep(0.1)
        try:
            if broken is not None and self.exists():
                self.log('system', 'lock_broken', None, {'age_seconds': broken})
            yield
        finally:
            with contextlib.suppress(FileNotFoundError):
                lf.unlink()

    # ---------- journal ----------
    def journal(self):
        f = self.p('journal.jsonl')
        if not f.is_file():
            return []
        return [json.loads(line) for line in f.read_text(encoding='utf-8').splitlines() if line.strip()]

    @staticmethod
    def event_hash(e):
        body = {k: v for k, v in e.items() if k != 'hash'}
        return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()

    def log(self, session, etype, ref, data=None):
        entries = self.journal()
        prev = entries[-1]['hash'] if entries else None
        e = {'seq': len(entries) + 1, 'ts': iso(now()), 'session': session, 'type': etype,
             'ref': ref, 'data': data or {}, 'prev': prev}
        e['hash'] = self.event_hash(e)
        with self.p('journal.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps(e, ensure_ascii=False) + '\n')
        return e

    # ---------- role helpers ----------
    def require_coordinator(self, label):
        proj = self.project()
        self.session(label)
        if proj['coordinator'] != label:
            raise CoordError(f'solo il coordinatore ({proj["coordinator"]}) puo\' farlo')
        return proj

    def lease(self, proj):
        return timedelta(minutes=proj['lease_minutes'])

    def expired(self, w):
        return w['status'] == 'claimed' and w.get('lease_expires') and parse(w['lease_expires']) < now()

    def touch(self, label):
        s = self.session(label)
        s['last_seen'] = iso(now())
        self.write(self.p('sessions', f'{label}.json'), s)
        return s


# ---------- commands ----------
def cmd_init(b, a):
    check_name('sessione', a.session)
    if not a.objective or not a.objective.strip():
        raise CoordError('obiettivo obbligatorio')
    if not a.criteria:
        raise CoordError('almeno un criterio di accettazione osservabile (--criterion)')
    if a.lease_minutes < 5 or a.max_parallel < 1:
        raise CoordError('lease_minutes >= 5 e max_parallel >= 1')
    with b.lock():
        if b.exists():
            raise CoordError('progetto gia\' inizializzato: usa join o sync')
        t = iso(now())
        proj = {'schema': SCHEMA, 'aegis_version': VERSION, 'objective': a.objective.strip(),
                'criteria': a.criteria, 'invariants': a.invariant or [], 'stop': a.stop or [],
                'mode': a.mode, 'max_parallel': 1 if a.mode == 'serial' else a.max_parallel,
                'lease_minutes': a.lease_minutes, 'coordinator': a.session, 'created': t}
        b.write(b.p('project.json'), proj)
        b.write(b.p('sessions', f'{a.session}.json'),
                {'label': a.session, 'role': 'coordinator', 'joined': t, 'last_seen': t, 'cursor': 0})
        b.log(a.session, 'init', None, {'objective': proj['objective'], 'mode': proj['mode']})
        return {'initialized': str(b.dir), 'coordinator': a.session, 'project': proj}


def cmd_join(b, a):
    check_name('sessione', a.session)
    with b.lock():
        proj = b.project()
        f = b.p('sessions', f'{a.session}.json')
        if f.is_file():
            if not a.resume:
                raise CoordError(f'etichetta {a.session} gia\' in uso: scegline un\'altra o usa --resume se sei la stessa chat')
            s = b.touch(a.session)
            b.log(a.session, 'resume', None)
        else:
            t = iso(now())
            s = {'label': a.session, 'role': 'worker', 'joined': t, 'last_seen': t, 'cursor': 0}
            b.write(f, s)
            b.log(a.session, 'join', None)
        note = b.p('handoff', f'{a.session}.md')
        return {'session': s, 'coordinator': proj['coordinator'], 'objective': proj['objective'],
                'handoff_note': note.read_text(encoding='utf-8') if note.is_file() else None}


def _available(b, proj, ws_all, label):
    accepted = {k for k, w in ws_all.items() if w['status'] == 'accepted'}
    taken = [(w['owner'], sc) for w in ws_all.values() if w['status'] in ACTIVE for sc in w['scope']]
    out = []
    for k, w in ws_all.items():
        if w['status'] != 'open':
            continue
        missing = [d for d in w['start_after'] if d not in accepted]
        clash = [o for o, sc in taken if o != label and any(overlap(sc, mine) for mine in w['scope'])]
        out.append({'id': k, 'title': w['title'], 'ready': not missing and not clash,
                    'waiting_for': missing, 'scope_held_by': sorted(set(clash))})
    return out


def _view(b, label, mark_read):
    proj = b.project()
    me = b.session(label)
    ws_all = b.all_ws()
    entries = b.journal()
    new = entries[me.get('cursor', 0):]
    messages = [e for e in new if e['type'] == 'message' and e['session'] != label
                and e['data'].get('to') in (label, 'all')]
    others = [e for e in new if e['session'] != label and e['type'] != 'message']
    mine = [w for w in ws_all.values() if w.get('owner') == label and w['status'] in ACTIVE + ('blocked',)]
    accepted = {k for k, w in ws_all.items() if w['status'] == 'accepted'}
    view = {
        'project': {k: proj[k] for k in ('objective', 'criteria', 'invariants', 'stop', 'mode', 'coordinator')},
        'me': {'label': label, 'role': 'coordinator' if proj['coordinator'] == label else 'worker'},
        'my_workstreams': [{'id': w['id'], 'status': w['status'], 'scope': w['scope'],
                            'lease_expires': w.get('lease_expires'), 'acceptance': w['acceptance'],
                            'integration_waiting_for': [d for d in w['integrate_after'] if d not in accepted]}
                           for w in mine],
        'available': _available(b, proj, ws_all, label),
        'stale_claims': [{'id': w['id'], 'owner': w['owner'], 'lease_expires': w['lease_expires']}
                         for w in ws_all.values() if b.expired(w)],
        'unread_messages': [{'from': e['session'], 'ts': e['ts'], 'text': e['data'].get('text')} for e in messages],
        'events_since_last_sync': [{'seq': e['seq'], 'session': e['session'], 'type': e['type'], 'ref': e['ref']}
                                   for e in others][-20:],
        'sessions': {k: {'role': s['role'], 'last_seen': s['last_seen']} for k, s in b.sessions().items()},
    }
    if proj['coordinator'] == label:
        view['awaiting_review'] = [{'id': w['id'], 'owner': w['owner'], 'receipt': w['receipts'][-1]['path']}
                                   for w in ws_all.values() if w['status'] == 'submitted']
    if mark_read:
        me['cursor'] = len(entries)
        me['last_seen'] = iso(now())
        b.write(b.p('sessions', f'{label}.json'), me)
        for w in mine:
            if w['status'] == 'claimed' and not b.expired(w):
                w['lease_expires'] = iso(now() + b.lease(proj))
                b.save_ws(w)
    return view


def cmd_sync(b, a):
    with b.lock():
        return _view(b, a.session, True)


def cmd_status(b, a):
    return _view(b, a.session, False)


def cmd_add_ws(b, a):
    with b.lock():
        b.require_coordinator(a.session)
        wid = check_name('workstream', a.id)
        if b.p('workstreams', f'{wid}.json').is_file():
            raise CoordError(f'workstream {wid} esiste gia\'')
        scope = [norm_scope(s) for s in a.scope]
        if not a.acceptance:
            raise CoordError('almeno un criterio di accettazione (--acceptance)')
        existing = b.all_ws()
        deps = (a.start_after or []) + (a.integrate_after or [])
        for d in deps:
            check_name('workstream', d)
            if d not in existing:
                raise CoordError(f'dipendenza sconosciuta: {d}')
        w = {'id': wid, 'title': a.title, 'objective': a.objective or a.title, 'scope': scope,
             'start_after': a.start_after or [], 'integrate_after': a.integrate_after or [],
             'acceptance': a.acceptance, 'status': 'open', 'owner': None, 'lease_expires': None,
             'attempts': 0, 'max_attempts': a.max_attempts, 'receipts': [], 'decisions': []}
        b.save_ws(w)
        b.log(a.session, 'add_ws', wid, {'scope': scope, 'start_after': w['start_after']})
        return w


def cmd_claim(b, a):
    with b.lock():
        proj = b.project()
        b.session(a.session)
        if a.on_behalf:
            b.require_coordinator(a.session)
            b.session(a.on_behalf)
        who = a.on_behalf or a.session
        w = b.ws(a.ws)
        ws_all = b.all_ws()
        if w['status'] == 'claimed' and b.expired(w):
            raise CoordError(f'{a.ws} ha un lease scaduto di {w["owner"]}: il coordinatore deve rilasciarlo (release --force)')
        if w['status'] != 'open':
            raise CoordError(f'{a.ws} non e\' disponibile (stato {w["status"]}, owner {w["owner"]})')
        if w['attempts'] >= w['max_attempts']:
            raise CoordError(f'{a.ws}: tentativi esauriti ({w["attempts"]}/{w["max_attempts"]}): decide il coordinatore')
        entry = next(x for x in _available(b, proj, ws_all, who) if x['id'] == a.ws)
        if entry['waiting_for']:
            raise CoordError(f'prerequisiti di avvio non accettati: {entry["waiting_for"]}')
        if entry['scope_held_by']:
            raise CoordError(f'scope in conflitto con: {entry["scope_held_by"]}')
        holders = {x['owner'] for x in ws_all.values() if x['status'] in ACTIVE and x['owner'] != who}
        if len(holders | {who}) > proj['max_parallel']:
            raise CoordError(f'limite di concorrenza ({proj["max_parallel"]}) raggiunto: attive {sorted(holders)}')
        w.update(status='claimed', owner=who, lease_expires=iso(now() + b.lease(proj)))
        w['attempts'] += 1
        b.save_ws(w)
        b.log(a.session, 'claim', a.ws, {'attempt': w['attempts'], 'on_behalf': a.on_behalf})
        return w


def cmd_check_write(b, a):
    proj = b.project()
    b.session(a.session)
    try:
        path = norm_scope(a.path).rstrip('/')
    except CoordError as e:
        return {'allowed': False, 'reason': str(e)}
    ws_all = b.all_ws()
    for w in ws_all.values():
        if w['status'] in ACTIVE and w['owner'] != a.session and any(inside(path, s) for s in w['scope']):
            return {'allowed': False, 'reason': f'{path} e\' nello scope di {w["id"]} ({w["owner"]}, {w["status"]})'}
    for w in ws_all.values():
        if w['owner'] == a.session and any(inside(path, s) for s in w['scope']):
            if w['status'] != 'claimed':
                return {'allowed': False, 'reason': f'{w["id"]} e\' {w["status"]}: niente scritture fino alla decisione'}
            if b.expired(w):
                return {'allowed': False, 'reason': f'lease di {w["id"]} scaduto: esegui sync o chiedi al coordinatore'}
            return {'allowed': True, 'workstream': w['id']}
    if proj['coordinator'] == a.session:
        return {'allowed': True, 'workstream': None, 'note': 'scrittura di integrazione del coordinatore'}
    return {'allowed': False, 'reason': f'{path} non e\' in nessuno dei tuoi workstream'}


def cmd_submit(b, a):
    with b.lock():
        proj = b.project()
        owner = a.on_behalf or a.session
        if a.on_behalf:
            b.require_coordinator(a.session)
        w = b.ws(a.ws)
        if w['owner'] != owner or w['status'] != 'claimed':
            raise CoordError(f'{a.ws}: consegna ammessa solo dall\'owner con stato claimed (ora {w["status"]}, {w["owner"]})')
        src = Path(a.receipt)
        if not src.is_file():
            raise CoordError(f'ricevuta non trovata: {a.receipt}')
        data = src.read_bytes()
        rel = Path('.aegis', 'receipts', a.ws, f'attempt-{w["attempts"]}.md')
        dest = b.root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            raise CoordError(f'ricevuta gia\' presente per il tentativo {w["attempts"]}: non si sovrascrive')
        dest.write_bytes(data)
        sha = hashlib.sha256(data).hexdigest()
        w['receipts'].append({'attempt': w['attempts'], 'path': rel.as_posix(), 'sha256': sha, 'ts': iso(now()),
                              'by': a.session})
        w.update(status='submitted', lease_expires=None)
        b.save_ws(w)
        b.log(a.session, 'submit', a.ws, {'sha256': sha, 'on_behalf': a.on_behalf})
        return w


def cmd_decide(b, a, verdict):
    with b.lock():
        b.require_coordinator(a.session)
        w = b.ws(a.ws)
        if w['status'] != 'submitted':
            raise CoordError(f'{a.ws} non e\' in revisione (stato {w["status"]})')
        last = w['receipts'][-1]
        actual = hashlib.sha256((b.root / last['path']).read_bytes()).hexdigest()
        if actual != last['sha256']:
            raise CoordError('la ricevuta e\' cambiata dopo la consegna: richiedi una nuova consegna')
        if not a.reason or not a.reason.strip():
            raise CoordError('motivazione obbligatoria')
        w['decisions'].append({'verdict': verdict, 'reason': a.reason, 'ts': iso(now()), 'attempt': w['attempts']})
        if verdict == 'accepted':
            w['status'] = 'accepted'
        elif w['attempts'] >= w['max_attempts']:
            w.update(status='blocked')
        else:
            w.update(status='open', owner=None)
        b.save_ws(w)
        b.log(a.session, verdict, a.ws, {'reason': a.reason, 'receipt_sha256': last['sha256']})
        return w


def cmd_release(b, a):
    with b.lock():
        proj = b.project()
        w = b.ws(a.ws)
        if a.force or a.reset_attempts:
            b.require_coordinator(a.session)
            if not a.reason:
                raise CoordError('--force e --reset-attempts richiedono --reason')
        elif w['owner'] != a.session:
            raise CoordError(f'{a.ws} appartiene a {w["owner"]}')
        allowed = ('claimed', 'submitted', 'blocked') if a.force else ('claimed',)
        if w['status'] not in allowed:
            raise CoordError(f'{a.ws} non rilasciabile in stato {w["status"]}' + ('' if a.force else ' senza --force del coordinatore'))
        prev = w['owner']
        w.update(status='open', owner=None, lease_expires=None)
        if a.reset_attempts:
            w['attempts'] = 0
        b.save_ws(w)
        b.log(a.session, 'release', a.ws, {'previous_owner': prev, 'reason': a.reason, 'forced': a.force})
        return w


def cmd_post(b, a):
    with b.lock():
        b.session(a.session)
        if a.to != 'all':
            b.session(a.to)
        e = b.log(a.session, 'message', None, {'to': a.to, 'text': a.text})
        return {'posted': e['seq']}


def cmd_handoff(b, a):
    with b.lock():
        b.session(a.session)
        text = Path(a.file).read_text(encoding='utf-8')
        dest = b.p('handoff', f'{a.session}.md')
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding='utf-8')
        b.log(a.session, 'handoff', None, {'sha256': hashlib.sha256(text.encode()).hexdigest()})
        return {'saved': str(dest)}


def cmd_set_coordinator(b, a):
    with b.lock():
        proj = b.project()
        b.session(a.session)
        b.session(a.new)
        if not a.user_confirmed or not a.user_confirmed.strip():
            raise CoordError('serve la conferma esplicita dell\'utente (--user-confirmed "testo")')
        old = proj['coordinator']
        proj['coordinator'] = a.new
        b.write(b.p('project.json'), proj)
        for label, s in b.sessions().items():
            s['role'] = 'coordinator' if label == a.new else 'worker'
            b.write(b.p('sessions', f'{label}.json'), s)
        b.log(a.session, 'coordinator_change', None,
              {'from': old, 'to': a.new, 'user_confirmed': a.user_confirmed})
        return {'coordinator': a.new, 'previous': old}


def cmd_verify(b, a):
    proj = b.project()
    issues = []
    prev = None
    for i, e in enumerate(b.journal(), 1):
        if e.get('seq') != i:
            issues.append(f'seq {e.get("seq")} attesa {i}')
        if e.get('prev') != prev:
            issues.append(f'catena interrotta a seq {i}')
        if Board.event_hash(e) != e.get('hash'):
            issues.append(f'hash non valido a seq {i}')
        prev = e.get('hash')
    sessions = b.sessions()
    if proj['coordinator'] not in sessions:
        issues.append('coordinatore senza sessione')
    for k, w in b.all_ws().items():
        if w['status'] not in STATUSES:
            issues.append(f'{k}: stato {w["status"]} non valido')
        if w['status'] in ACTIVE and w['owner'] not in sessions:
            issues.append(f'{k}: owner {w["owner"]} sconosciuto')
        for r in w['receipts']:
            f = b.root / r['path']
            if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != r['sha256']:
                issues.append(f'{k}: ricevuta {r["path"]} mancante o modificata')
    return {'ok': not issues, 'issues': issues}


def cmd_export(b, a):
    v = _view(b, a.session, False)
    p = v['project']
    ws_all = b.all_ws()
    lines = [f'# Pacchetto di coordinamento AEGIS v{VERSION}', '',
             f'- Obiettivo: {p["objective"]}', f'- Coordinatore: {p["coordinator"]}', f'- Modalita\': {p["mode"]}',
             '- Criteri: ' + '; '.join(p['criteria'])]
    if p['invariants']:
        lines.append('- Invarianti: ' + '; '.join(p['invariants']))
    lines += ['', '| Workstream | Stato | Owner | Scope | Avvio dopo |', '|---|---|---|---|---|']
    for w in ws_all.values():
        lines.append(f'| {w["id"]} | {w["status"]} | {w["owner"] or "-"} | {", ".join(w["scope"])} | '
                     f'{", ".join(w["start_after"]) or "-"} |')
    lines += ['', f'Generato da {a.session} il {iso(now())}. Copia di sola lettura: la lavagna resta la fonte.']
    return '\n'.join(lines)


def build_parser():
    ap = argparse.ArgumentParser(description='Coordinamento AEGIS tra chat sulla stessa cartella')
    ap.add_argument('--root', default='.', help='cartella del progetto (default: corrente)')
    sp = ap.add_subparsers(dest='cmd', required=True)

    def sub(name, session=True):
        q = sp.add_parser(name)
        if session:
            q.add_argument('--session', required=True, help='etichetta di questa chat')
        return q

    q = sub('init')
    q.add_argument('--objective', required=True)
    q.add_argument('--criterion', dest='criteria', action='append')
    q.add_argument('--invariant', action='append')
    q.add_argument('--stop', action='append')
    q.add_argument('--mode', choices=['concurrent', 'serial'], default='serial')
    q.add_argument('--max-parallel', type=int, default=1)
    q.add_argument('--lease-minutes', type=int, default=240)
    q = sub('join'); q.add_argument('--resume', action='store_true')
    sub('sync'); sub('status'); sub('verify'); sub('export')
    q = sub('add-ws')
    q.add_argument('--id', required=True); q.add_argument('--title', required=True)
    q.add_argument('--objective'); q.add_argument('--scope', action='append', required=True)
    q.add_argument('--start-after', action='append'); q.add_argument('--integrate-after', action='append')
    q.add_argument('--acceptance', action='append'); q.add_argument('--max-attempts', type=int, default=2)
    q = sub('claim'); q.add_argument('--ws', required=True); q.add_argument('--on-behalf')
    q = sub('check-write'); q.add_argument('--path', required=True)
    q = sub('submit'); q.add_argument('--ws', required=True); q.add_argument('--receipt', required=True)
    q.add_argument('--on-behalf')
    for name in ('accept', 'reject'):
        q = sub(name); q.add_argument('--ws', required=True); q.add_argument('--reason', required=True)
    q = sub('release'); q.add_argument('--ws', required=True); q.add_argument('--force', action='store_true')
    q.add_argument('--reason'); q.add_argument('--reset-attempts', action='store_true')
    q = sub('post'); q.add_argument('--to', required=True); q.add_argument('--text', required=True)
    q = sub('handoff'); q.add_argument('--file', required=True)
    q = sub('set-coordinator'); q.add_argument('--new', required=True); q.add_argument('--user-confirmed', required=True)
    return ap


COMMANDS = {'init': cmd_init, 'join': cmd_join, 'sync': cmd_sync, 'status': cmd_status, 'add-ws': cmd_add_ws,
            'claim': cmd_claim, 'check-write': cmd_check_write, 'submit': cmd_submit,
            'accept': lambda b, a: cmd_decide(b, a, 'accepted'), 'reject': lambda b, a: cmd_decide(b, a, 'rejected'),
            'release': cmd_release, 'post': cmd_post, 'handoff': cmd_handoff,
            'set-coordinator': cmd_set_coordinator, 'verify': cmd_verify, 'export': cmd_export}


def run(argv):
    a = build_parser().parse_args(argv)
    return a, COMMANDS[a.cmd](Board(a.root), a)


def main(argv=None):
    try:
        a, result = run(sys.argv[1:] if argv is None else argv)
    except (CoordError, OSError, KeyError, ValueError) as e:
        print(f'errore: {e}', file=sys.stderr)
        return 2
    if isinstance(result, str):
        print(result)
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    if a.cmd == 'check-write' and not result['allowed']:
        return 3
    if a.cmd == 'verify' and not result['ok']:
        return 4
    return 0


if __name__ == '__main__':
    sys.exit(main())
