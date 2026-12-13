# AEGIS v1.1 — Toolbox

Python 3.9+, solo libreria standard. Nessuna rete, nessuna installazione, nessuna inferenza. Sono utilità strutturali: non servizi di autorizzazione e non garanzie semantiche. Eseguile dalla radice della skill, oppure con il percorso assoluto.

| Script | Uso | Cosa NON fa |
|---|---|---|
| `scripts/routing.py` | `doctor`; `digest`, `approve --confirm`, `check`, `route` sulla policy (`core/operating-protocol.md` §3–5) | non verifica l'identità reale del modello, i budget o chi ha approvato |
| `scripts/hcaa.py` | `snapshot`, `replay`, `evidence` su un manifest (`core/operating-protocol.md` §8–9) | non esegue agenti, non registra accettazioni, non riesegue nulla |
| `scripts/coord.py` | lavagna multi-chat: `init`, `join`, `sync`, `status`, `add-ws`, `claim`, `check-write`, `submit`, `accept`, `reject`, `release`, `post`, `handoff`, `set-coordinator`, `verify`, `export` (`core/multi-session.md`) | non è un sandbox; il lock non è affidabile su cartelle sincronizzate tra computer; non verifica chi è l'utente |

Exit code: `0` ok; `2` errore o operazione rifiutata; `3` `check-write` negato; `4` `verify` con problemi.

Test: `python -m unittest discover -s toolbox/tests -v` (35 test).
