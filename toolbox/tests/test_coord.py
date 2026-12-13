import io, json, multiprocessing, sys, tempfile, unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import coord


def run(root, *args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = coord.main(['--root', str(root), *args])
    text = out.getvalue()
    try:
        data = json.loads(text) if text.strip().startswith(('{', '[')) else text
    except json.JSONDecodeError:
        data = text
    return code, data, err.getvalue()


def _claim_worker(args):
    root, label = args
    return run(root, 'claim', '--session', label, '--ws', 'shared')[0]


class Coord(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.ok('init', '--session', 'A', '--objective', 'Risposta tecnica gara', '--criterion', 'copre tutti i requisiti',
                '--mode', 'concurrent', '--max-parallel', '2')
        self.ok('join', '--session', 'B')
        self.ok('join', '--session', 'C')

    def ok(self, *args):
        code, data, err = run(self.root, *args)
        self.assertEqual(code, 0, err)
        return data

    def fail(self, *args, code=2):
        c, data, err = run(self.root, *args)
        self.assertEqual(c, code, (data, err))
        return err or data

    def add(self, wid, scope, *extra):
        return self.ok('add-ws', '--session', 'A', '--id', wid, '--title', wid, '--scope', scope,
                       '--acceptance', 'test', *extra)

    def receipt(self, text='ricevuta'):
        f = self.root / 'r.md'; f.write_text(text); return str(f)

    def test_init_twice_and_duplicate_label(self):
        self.fail('init', '--session', 'Z', '--objective', 'x', '--criterion', 'y')
        self.assertIn('gia\' in uso', self.fail('join', '--session', 'B'))
        self.ok('join', '--session', 'B', '--resume')

    def test_only_coordinator_adds_and_accepts(self):
        self.fail('add-ws', '--session', 'B', '--id', 'w', '--title', 'w', '--scope', 'a/', '--acceptance', 't')
        self.add('w', 'a/')
        self.ok('claim', '--session', 'B', '--ws', 'w')
        self.ok('submit', '--session', 'B', '--ws', 'w', '--receipt', self.receipt())
        self.fail('accept', '--session', 'B', '--ws', 'w', '--reason', 'mi accetto da solo')
        self.assertEqual(self.ok('accept', '--session', 'A', '--ws', 'w', '--reason', 'verificato')['status'], 'accepted')

    def test_start_dependency(self):
        self.add('spec', 'spec/'); self.add('impl', 'src/', '--start-after', 'spec')
        self.assertIn('prerequisiti', self.fail('claim', '--session', 'B', '--ws', 'impl'))
        self.ok('claim', '--session', 'B', '--ws', 'spec')
        self.ok('submit', '--session', 'B', '--ws', 'spec', '--receipt', self.receipt())
        self.ok('accept', '--session', 'A', '--ws', 'spec', '--reason', 'ok')
        self.ok('claim', '--session', 'C', '--ws', 'impl')

    def test_scope_conflict_and_check_write(self):
        self.add('w1', 'docs/'); self.add('w2', 'docs/cap3.md')
        self.ok('claim', '--session', 'B', '--ws', 'w1')
        self.assertIn('conflitto', self.fail('claim', '--session', 'C', '--ws', 'w2'))
        self.assertTrue(self.ok('check-write', '--session', 'B', '--path', 'docs/cap3.md')['allowed'])
        self.fail('check-write', '--session', 'C', '--path', 'docs/cap3.md', code=3)
        self.fail('check-write', '--session', 'B', '--path', 'altro/file.md', code=3)
        self.fail('check-write', '--session', 'B', '--path', '.aegis/project.json', code=3)
        self.ok('check-write', '--session', 'A', '--path', 'README.md')  # integrazione coordinatore
        self.fail('check-write', '--session', 'A', '--path', 'docs/x.md', code=3)

    def test_no_writes_after_submit(self):
        self.add('w', 'a/'); self.ok('claim', '--session', 'B', '--ws', 'w')
        self.ok('submit', '--session', 'B', '--ws', 'w', '--receipt', self.receipt())
        self.fail('check-write', '--session', 'B', '--path', 'a/x', code=3)

    def test_reject_then_block(self):
        self.add('w', 'a/')
        for i in range(2):
            self.ok('claim', '--session', 'B', '--ws', 'w')
            self.ok('submit', '--session', 'B', '--ws', 'w', '--receipt', self.receipt(f'r{i}'))
            st = self.ok('reject', '--session', 'A', '--ws', 'w', '--reason', 'criterio mancante')['status']
        self.assertEqual(st, 'blocked')
        self.fail('release', '--session', 'B', '--ws', 'w')
        self.ok('release', '--session', 'A', '--ws', 'w', '--force', '--reset-attempts', '--reason', 'nuovo piano')
        self.ok('claim', '--session', 'C', '--ws', 'w')

    def test_receipt_tamper_blocks_accept(self):
        self.add('w', 'a/'); self.ok('claim', '--session', 'B', '--ws', 'w')
        w = self.ok('submit', '--session', 'B', '--ws', 'w', '--receipt', self.receipt())
        (self.root / w['receipts'][0]['path']).write_text('modificata')
        self.assertIn('cambiata', self.fail('accept', '--session', 'A', '--ws', 'w', '--reason', 'ok'))
        self.assertFalse(self.ok_verify())

    def ok_verify(self):
        return run(self.root, 'verify', '--session', 'A')[1]['ok']

    def test_journal_chain(self):
        self.ok('post', '--session', 'B', '--to', 'A', '--text', 'domanda')
        self.assertTrue(self.ok_verify())
        j = self.root / '.aegis' / 'journal.jsonl'
        lines = j.read_text().splitlines(); e = json.loads(lines[1]); e['session'] = 'X'; lines[1] = json.dumps(e)
        j.write_text('\n'.join(lines) + '\n')
        self.assertFalse(self.ok_verify())

    def test_messages_and_cursor(self):
        self.ok('post', '--session', 'B', '--to', 'A', '--text', 'serve il requisito 3.4?')
        self.ok('post', '--session', 'C', '--to', 'B', '--text', 'non per A')
        v = self.ok('sync', '--session', 'A')
        self.assertEqual([m['text'] for m in v['unread_messages']], ['serve il requisito 3.4?'])
        self.assertEqual(self.ok('sync', '--session', 'A')['unread_messages'], [])

    def test_lease_expiry(self):
        self.add('w', 'a/'); self.ok('claim', '--session', 'B', '--ws', 'w')
        real = coord.now
        coord.now = lambda: real() + coord.timedelta(hours=5)
        try:
            self.assertEqual(self.ok('status', '--session', 'A')['stale_claims'][0]['id'], 'w')
            self.fail('check-write', '--session', 'B', '--path', 'a/x', code=3)
            self.fail('claim', '--session', 'C', '--ws', 'w')
            self.ok('release', '--session', 'A', '--ws', 'w', '--force', '--reason', 'chat B inattiva')
            self.ok('claim', '--session', 'C', '--ws', 'w')
        finally:
            coord.now = real

    def test_serial_mode_limits_to_one_chat(self):
        root2 = self.root / 'serial'; root2.mkdir()
        run(root2, 'init', '--session', 'A', '--objective', 'o', '--criterion', 'c')
        run(root2, 'join', '--session', 'B')
        for w in ('x', 'y'):
            run(root2, 'add-ws', '--session', 'A', '--id', w, '--title', w, '--scope', f'{w}/', '--acceptance', 't')
        self.assertEqual(run(root2, 'claim', '--session', 'A', '--ws', 'x')[0], 0)
        self.assertEqual(run(root2, 'claim', '--session', 'B', '--ws', 'y')[0], 2)

    def test_coordinator_change_needs_user(self):
        self.assertEqual(run(self.root, 'set-coordinator', '--session', 'B', '--new', 'B', '--user-confirmed', ' ')[0], 2)
        self.ok('set-coordinator', '--session', 'B', '--new', 'B', '--user-confirmed', 'Alex: B coordina da ora')
        self.add_as('B')

    def add_as(self, label):
        self.ok('add-ws', '--session', label, '--id', 'n', '--title', 'n', '--scope', 'n/', '--acceptance', 't')

    def test_relay_submit_on_behalf(self):
        self.add('w', 'a/')
        self.fail('claim', '--session', 'C', '--ws', 'w', '--on-behalf', 'B')
        self.assertEqual(self.ok('claim', '--session', 'A', '--ws', 'w', '--on-behalf', 'B')['owner'], 'B')
        self.fail('submit', '--session', 'C', '--ws', 'w', '--receipt', self.receipt(), '--on-behalf', 'B')
        self.ok('submit', '--session', 'A', '--ws', 'w', '--receipt', self.receipt(), '--on-behalf', 'B')

    def test_bad_scope(self):
        for bad in ('../x', '/etc/passwd', 'src/*.py', '.', '.aegis/x'):
            self.fail('add-ws', '--session', 'A', '--id', 'w', '--title', 'w', '--scope', bad, '--acceptance', 't')

    def test_export(self):
        self.add('w', 'a/')
        text = self.ok('export', '--session', 'A')
        self.assertIn('| w | open |', text)

    def test_concurrent_claim_single_winner(self):
        self.add('shared', 'shared/')
        labels = [f'P{i}' for i in range(6)]
        for l in labels:
            self.ok('join', '--session', l)
        with multiprocessing.get_context('spawn').Pool(6) as pool:
            codes = pool.map(_claim_worker, [(str(self.root), l) for l in labels])
        self.assertEqual(codes.count(0), 1, codes)
        self.assertTrue(self.ok_verify())


if __name__ == '__main__':
    unittest.main()
