# AEGIS v1.1 — Esempio completo: gara fittizia GX-01 su due chat

Caso fittizio, senza dati reali di clienti. Due chat lavorano sulla stessa cartella in modalità `serial`:

- **A-coord**: coordinatore. Prepara la matrice requisiti, il glossario, accetta o respinge.
- **B-cap34**: worker. Scrive il capitolo 3.4.

File dell'esempio:

| File | Cosa mostra |
|---|---|
| `mission-cap34.json` | contratto di missione compilato per il worker |
| `receipt-cap34.md` | ricevuta con evidenze osservate, calcolate e contestate |
| `routing-policy-chat.json` | policy per una chat senza delega verificata (`delegation: false`) |
| `experiment-effort.md` | esperimento RSI sull'effort, con l'adozione tenuta separata |
| `hcaa-manifest.json` | manifest HCAA a due stage (implementazione → verifica) |

## Trascrizione reale

Comandi eseguiti con `toolbox/scripts/coord.py` durante la validazione del pacchetto. Le uscite JSON sono abbreviate.

```text
$ coord.py init --session A-coord --objective "Risposta tecnica gara fittizia GX-01" --criterion "tutti i requisiti coperti" --criterion "limiti formali rispettati" --invariant "nessuna certificazione o SLA senza fonte"
→ ok (serial, coordinatore A-coord)
$ coord.py join --session B-cap34   → ok
$ coord.py add-ws ... glossario ; add-ws ... cap34 --start-after glossario
$ coord.py claim --session B-cap34 --ws cap34
→ errore: prerequisiti di avvio non accettati: ['glossario']
(A-coord prende, consegna e accetta il glossario)
$ coord.py claim --session B-cap34 --ws cap34   → ok
$ coord.py check-write --session B-cap34 --path offerta/cap34/cap34.md
→ {'allowed': True, 'workstream': 'cap34'}
$ coord.py check-write --session B-cap34 --path offerta/glossario.md
→ {'allowed': False, 'reason': "offerta/glossario.md non e' in nessuno dei tuoi workstream"}
$ coord.py post --session B-cap34 --to A-coord --text "MTTR 4h non è nel fascicolo: confermi o lo tolgo?"
$ coord.py submit --session B-cap34 --ws cap34 --receipt ricevuta.md   → submitted
$ coord.py sync --session A-coord   (estratto)
→ unread: MTTR 4h non è nel fascicolo: confermi o lo tolgo?
→ awaiting_review: ['cap34']
$ coord.py reject --session A-coord --ws cap34 --reason "MTTR non documentato: rimuovere o fornire fonte"
→ stato open tentativi 1 / 2
$ coord.py verify --session A-coord
→ {'ok': True, 'issues': []}

$ coord.py export --session A-coord
# Pacchetto di coordinamento AEGIS v1.1

- Obiettivo: Risposta tecnica gara fittizia GX-01
- Coordinatore: A-coord
- Modalita': serial
- Criteri: tutti i requisiti coperti; limiti formali rispettati
- Invarianti: nessuna certificazione o SLA senza fonte

| Workstream | Stato | Owner | Scope | Avvio dopo |
|---|---|---|---|---|
| cap34 | open | - | offerta/cap34/ | glossario |
| glossario | accepted | A-coord | offerta/glossario.md | - |

Generato da A-coord il <data>. Copia di sola lettura: la lavagna resta la fonte.
```

Cosa mostra la trascrizione:

1. Il worker non può partire prima che il glossario (prerequisito di avvio) sia accettato.
2. `check-write` gli consente di scrivere solo nel proprio scope.
3. La domanda sull'MTTR passa dalla lavagna e il coordinatore la vede al `sync` successivo.
4. Il coordinatore respinge con una motivazione. Il workstream torna `open` con un tentativo usato su due.
5. `verify` conferma che il giornale è integro.

## Routing per una chat senza delega

```text
$ routing.py digest examples/routing-policy-chat.json          → <digest>
$ routing.py approve examples/routing-policy-chat.json APPROVATA.json --confirm <digest>
$ routing.py check APPROVATA.json                               → {"valid": true}
$ routing.py route APPROVATA.json complex_code                  → {"kind": "coordinator"}
$ routing.py route APPROVATA.json git                           → {"kind": "blocked", "reason": "Git disabilitato dalla policy"}
$ routing.py approve ... APPROVATA.json (di nuovo)              → file già esistente, non sovrascrivo (exit 2)
```
