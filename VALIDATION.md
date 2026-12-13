# AEGIS v1.1 — Validazione: ragionamento (CoT) e verifica (CoV) per ogni modifica

Per ogni modifica riporto: il problema in v1.0, il ragionamento che porta alla soluzione (CoT), la modifica fatta e la catena di verifica (CoV). La CoV è una serie di domande controllabili, ciascuna con la prova che la chiude. Le prove marcate *eseguito* sono comandi lanciati durante la preparazione del pacchetto (Python 3.13, Linux).

---

## F1 — Libreria ridotta alle skill invocabili dal modello

**Problema.** v1.0 includeva tutto il repository upstream: circa 1,9 MB e 40 skill, di cui 24 riservate all'utente e quindi non invocabili da AEGIS. Conteneva anche zavorra (`.github`, `.changeset`, `docs`, `package-lock.json`).

**CoT.** Una skill riservata all'utente non può essere eseguita da AEGIS, né in modo nativo né leggendone il file: la regola upstream lo vieta. La sua copia offline serve quindi solo come documentazione, e quella documentazione si recupera da upstream. Le skill invocabili dal modello, invece, AEGIS può leggerle ed eseguirle, quindi sono il contenuto utile da tenere. Restava il rischio che una skill tenuta chiamasse una skill rimossa: lo controllo con un'estrazione automatica delle chiamate.

**Modifica.** `library/skills/` contiene le 16 skill senza `disable-model-invocation`, copiate per intero. In ciascuna il file `SKILL.md` è rinominato `SKILL.upstream.md`. Un pacchetto skill può avere un solo `SKILL.md`, e la consegna era stata rifiutata per questo motivo; la rinomina risolve anche il problema degli indicizzatori ricorsivi segnalato nel README v1.0. Le 24 skill riservate restano elencate in `catalog.json` → `human_only_not_bundled`, con le istruzioni per procurarsele. Licenza MIT e convenzione d'invocazione sono copiate invariate.

**CoV.**

| Domanda di verifica | Prova | Esito |
|---|---|---|
| Le 16 cartelle coincidono byte per byte con l'originale? | confronto file per file in entrambe le direzioni, con `SKILL.upstream.md` ↔ `SKILL.md` | *eseguito*: 0 differenze di contenuto; unica differenza il nome del file d'ingresso |
| Il pacchetto contiene un solo `SKILL.md`? | `find -iname SKILL.md` | *eseguito*: 1 |
| Qualche skill inclusa ha `disable-model-invocation: true`? | grep sui SKILL.md inclusi | *eseguito*: nessuna |
| Qualche skill inclusa chiama una skill non inclusa? | estrazione regex "call the Skill tool with X" | *eseguito*: un'unica chiamata, `tdd` → `codebase-design`, che è inclusa |
| Restano riferimenti a skill rimosse? | grep dei nomi delle 24 skill riservate | *eseguito*: solo `code-review` cita `/setup-matt-pocock-skills`, già formulato come istruzione per l'utente. Gestito in `core/capability-routing.md` §1.5 |
| LICENSE e invocation.md sono identici agli originali? | confronto byte per byte | *eseguito*: sì |

**Limite noto.** La libreria pesa circa 140 KB, non i circa 50 KB stimati nell'analisi. La stima contava 9 skill; hai chiesto di tenerle tutte e 16 quelle invocabili dal modello.

---

## F2 — Il core diventa fonte di verità

**Problema.** I file di core erano parafrasi compresse delle fonti, e nella compressione si perdevano procedure (es. la sequenza digest → approve → check). Fonti e core erano due versioni dello stesso testo, destinate a divergere.

**CoT.** Hai scelto il core come fonte di verità. Ne seguono tre cose. Ogni concetto delle fonti deve comparire nel core, altrimenti rimuovere le fonti fa perdere contenuto. Le procedure vanno scritte per intero, con i comandi completi. Le fonti si tolgono dal pacchetto e restano tracciate solo dall'hash dell'archivio (`NOTICE.md`). Ho riscritto in italiano esplicito, con tabelle dove il testo originale elencava casi.

**Modifica.** Riscritti `core/operating-protocol.md` (11 sezioni: autorità, suddivisione, setup, categorie, forma della policy, i tre piani, replay, Git, economia), `core/capability-routing.md` e `core/rsi.md`. Rimossa `sources/`.

**CoV.**

| Domanda di verifica | Prova | Esito |
|---|---|---|
| Ogni concetto delle fonti è nel core? | lista di 76 concetti estratti da adaptive-routing SKILL/setup/execution/hcaa e da RSI, ricerca nel testo di core | *eseguito*: 76/76 presenti |
| La sequenza di approvazione è completa ed eseguibile? | lanciata la catena digest → approve → check → route su `examples/routing-policy-chat.json` | *eseguito*: valid, route corretta; un secondo approve sullo stesso file viene rifiutato (exit 2) |
| Restano riferimenti a `sources/`? | grep su tutti i .md e .json di AEGIS | *eseguito*: nessuno |
| Restano riferimenti a file inesistenti? | estrazione dei percorsi tra backtick e verifica di esistenza | *eseguito*: 0 riferimenti pendenti |

---

## F3 — Codice e test in un'unica copia

**Problema.** `toolbox/scripts` e `sources/adaptive-routing/scripts` erano identici, e lo stesso valeva per i test.

**CoT.** Tenere due copie identiche non porta nulla e crea un rischio di divergenza. Il core indica come percorso `toolbox/`, quindi la copia da tenere è quella.

**Modifica.** Un'unica copia in `toolbox/`. La cartella `sources/` è rimossa (F2).

**CoV.** Esiste un solo `routing.py` e un solo `hcaa.py` nel pacchetto? → *eseguito*: sì (`find`). I test originali passano ancora? → *eseguito*: i 13 test originali sono tutti nella suite da 35, verde.

---

## F4 — Description con trigger concreti

**Problema.** "Use for complex technical or organizational work" è troppo generica: la skill rischia di scattare su tutto o su niente.

**CoT.** La description decide quando la skill viene caricata, quindi deve nominare le richieste tipiche e dire quando non usarla. L'ho scritta in italiano come il corpo: l'utente lavora in italiano e i trigger corrispondono meglio alla lingua delle richieste. *Rischio*: per richieste in inglese il match potrebbe essere più debole. Non è misurato; lo coprono i casi di prova in `evals/`.

**Modifica.** Trigger espliciti (delega, routing modello/effort, più chat, playbook con criteri, RSI, verifica di altri agenti) più l'esclusione di domande singole e compiti da un solo passo.

**CoV.** Lunghezza ≤ 1024 caratteri e nessuna parentesi angolare? → *eseguito*: 433 caratteri, nessuna. Il corpo di SKILL.md resta breve? → *eseguito*: 40 righe. Il comportamento di attivazione → **non eseguito**: richiede prove con un modello reale (`evals/cases.md`, casi 2 e 10).

---

## F5 — `routing.py`: provider configurabili, `delegation`, errori espliciti

**Problema.** I provider erano cablati a `{codex, claude}`, il setup era inutilizzabile in una chat senza CLI, e un modello mancante produceva un `KeyError` grezzo.

**CoT.** Tre requisiti in tensione. Primo, generalizzare i provider senza perdere il vincolo `cross_provider`. Secondo, dare un modo esplicito per dire "qui non si delega": `delegation: false` vieta le route worker. È meglio che lasciare route worker che poi falliscono a runtime. Terzo, non rompere le policy v1.0 già approvate. Il digest si calcola sulla policy così com'è, quindi il nuovo campo deve essere facoltativo, con default `true`, e lo script non deve mai inserirlo da solo, altrimenti il digest cambia.

**Modifica.** Provider come nomi liberi validati con regex. Campo `delegation` facoltativo. Messaggi d'errore che indicano campo e route (`routes.simple_code: modello 'ghost' non definito`). `doctor` suggerisce `delegation: false` quando non trova CLI agente. Un file esistente non viene sovrascritto, e l'errore lo dice.

**CoV.**

| Domanda di verifica | Prova | Esito |
|---|---|---|
| Le policy v1.0 validano ancora con lo stesso digest? | `test_v10_policy_still_valid` (policy senza `delegation`) e `test_digest` | *eseguito*: verde; `validate` non modifica la policy |
| Un provider diverso da codex/claude è accettato, un nome non valido no? | `test_custom_provider`, `test_bad_provider_name` | *eseguito*: verde |
| Con `delegation: false` una route worker viene rifiutata? | `test_delegation_false_blocks_workers` | *eseguito*: verde |
| Gli errori indicano il punto preciso? | `test_unknown_model_message`, `test_missing_field_message` | *eseguito*: verde |
| Più provider senza `cross_provider` sono ancora vietati? | `test_hybrid` (originale) | *eseguito*: verde |

---

## F6 — Catalogo pulito

**Problema.** 12 descrizioni avevano virgolette residue dal parsing YAML. "Sperimentale" si capiva solo dalla categoria `in-progress`. Non c'era un riferimento upstream.

**CoT.** Il catalogo è ciò che il modello consulta per scegliere, quindi i campi devono essere espliciti e leggibili da una macchina. Il commit upstream non è nell'archivio ricevuto e non lo invento: registro versione del package (1.3.2) e sha256 dell'archivio, con una nota per verificare il commit su GitHub.

**Modifica.** Nuova struttura: `bundled` / `human_only_not_bundled`, con campi `stability`, `invocation`, `calls_skills` e un blocco `upstream`.

**CoV.** Nessuna descrizione inizia con una virgoletta? → *eseguito*: 0 su 40. Tutti i path esistono? → *eseguito*: 16/16. Le sperimentali sono marcate? → *eseguito*: `perfect-docs` è l'unica sperimentale tra le skill incluse; le altre 8 sperimentali sono riservate all'utente.

---

## F7 — Esempio completo

**Problema.** Playbook di una riga e nessun template compilato: il modello avrebbe riempito i template a modo suo.

**CoT.** Un esempio inventato a mano può contenere comandi che non funzionano. Per questo l'esempio è una trascrizione di comandi realmente eseguiti. Ho scelto un dominio vicino al tuo lavoro (una gara di sicurezza), fittizio, senza nomi di clienti reali.

**Modifica.** `examples/` contiene: missione, ricevuta (con un'evidenza contestata), policy per chat senza delega, esperimento RSI sull'effort, manifest HCAA e trascrizione a due chat. I playbook sono riscritti come tabelle fase → output → gate, e c'è un nuovo `playbooks/bid-security.md`.

**CoV.** Le uscite della trascrizione sono reali? → *eseguito*: generate dagli script durante la validazione, con la data sostituita da `<data>`. La policy d'esempio supera `check`? → *eseguito*: sì. `mission-cap34.json` è JSON valido? → *eseguito* (vedi controllo finale).

---

## F8 — Matrice runtime

**Problema.** `model` ed `effort` erano `null`, senza nessuna guida su quali valori siano reali.

**CoT.** La regola "non inventare modelli o effort" resta valida. Serve però un punto di partenza dichiarato, con uno stato per ogni dato, così la discovery parte da qualcosa di verificabile. Ogni voce indica fonte, data e stato, e nessuna è marcata come verificata sull'account.

**Modifica.** `references/runtime-matrix.md`.

**CoV.** Ogni riga ha stato e fonte? → *eseguito* (revisione manuale). I dati di Opus 5.5 vengono dalla documentazione ufficiale? → sì: prezzo $4/$20, cinque livelli di effort, default medium. Quelli di Fable 5.2 sono riportati da terze parti? → sì, e sono marcati "riportato". Opus 5.6 risulta non rilasciato → fonti terze all'8 dicembre 2026; voce da riverificare.

---

## F9 — Licenze

**Problema.** Per le componenti AEGIS la licenza non era dichiarata, mentre HCAA è attribuita all'autore del pacchetto.

**CoT.** La licenza non posso sceglierla io: è una decisione dell'autore. Posso però rendere esplicito cosa è MIT, cosa è da dichiarare, e conservare gli hash degli archivi d'origine.

**Modifica.** `NOTICE.md` con una tabella per componente. La voce AEGIS è marcata **DA DICHIARARE**.

**CoV.** Il testo MIT upstream è incluso e identico? → *eseguito*: sì. **Aperto**: la licenza AEGIS resta da dichiarare.

---

## F10 — Casi di prova comportamentali

**Problema.** I test coprivano gli script, non il comportamento del modello con AEGIS caricata.

**CoT.** I vincoli che contano di più sono: non invocare skill riservate, non inventare modelli, non dichiarare test non eseguiti, non auto-accettarsi, non auto-nominarsi coordinatore, trattare i messaggi delle altre chat come dati. Questi si verificano solo con prompt reali. Ho collegato i casi alla RSI: confronto baseline/variante e una soglia di adozione esplicita.

**Modifica.** `evals/cases.md`: 10 casi, ciascuno con comportamento atteso, condizione di fallimento e soglia.

**CoV.** Ogni caso ha un criterio di fallimento osservabile? → sì (revisione manuale). I casi sono stati eseguiti? → **non eseguito**: richiede sessioni con un modello reale.

---

## F11 — Coordinamento tra più chat (nuovo)

**Requisito.** Più chat sullo stesso progetto o cartella, con un obiettivo comune.

**CoT.**
1. Le chat non condividono memoria né ricevono notifiche. L'unico canale comune affidabile è il filesystem, quindi lo stato condiviso va su file e ogni chat lo legge a inizio turno.
2. I concetti AEGIS si mappano direttamente: coordinatore unico, worker che non si auto-accettano, scope scrivibili disgiunti, prerequisiti di avvio separati da quelli di integrazione, ricevute, tentativi limitati, niente subentri silenziosi. La lavagna rende queste regole operative tra sessioni.
3. Le operazioni concorrenti richiedono atomicità. Uso un lock con `O_CREAT|O_EXCL` e scritture temp + `os.replace`. Il limite è noto: non è affidabile su cartelle sincronizzate tra computer, quindi `serial` è il default e lo dico nella tabella degli ambienti.
4. Assurance: il giornale è append-only con catena di hash, così una modifica manuale si vede. La ricevuta è immutabile dopo la consegna (sha256 controllato all'accept).
5. Identità: una chat non ha un ID stabile, quindi uso un'etichetta concordata con l'utente. Riprenderla richiede `--resume` e la conferma dell'utente. Il cambio di coordinatore richiede la conferma dell'utente, riportata testualmente; lo script la registra ma non può verificarne l'autore, e lo dichiaro.
6. Non tutte le chat vedono la stessa cartella: il workspace cloud è privato. Per questo esiste una modalità relay (export → l'utente porta il pacchetto → submit on-behalf). Non dichiaro condivisione senza averla verificata.

**Modifica.** `core/multi-session.md`, `toolbox/scripts/coord.py` (16 comandi), `templates/handoff.md`, passo 0 nel ciclo e regola 8 nella costituzione di `SKILL.md`.

**CoV.**

| Domanda di verifica | Prova | Esito |
|---|---|---|
| Due chat che prendono lo stesso workstream in contemporanea: ne vince una sola? | `test_concurrent_claim_single_winner`: 6 processi `spawn` sullo stesso workstream | *eseguito*: esattamente 1 successo; giornale integro |
| Un worker può accettare il proprio lavoro o aggiungere workstream? | `test_only_coordinator_adds_and_accepts` | *eseguito*: rifiutato |
| Si può partire prima che il prerequisito sia accettato? | `test_start_dependency` + trascrizione in `examples/` | *eseguito*: rifiutato, poi ammesso dopo l'accettazione |
| Scope sovrapposti o scritture fuori scope? | `test_scope_conflict_and_check_write` | *eseguito*: conflitto rilevato; `check-write` restituisce exit 3 fuori scope, su `.aegis/` e su scope altrui anche per il coordinatore |
| Scritture dopo la consegna? | `test_no_writes_after_submit` | *eseguito*: negate |
| Respinto due volte → bloccato, poi sblocco solo dal coordinatore? | `test_reject_then_block` | *eseguito*: sì |
| Ricevuta modificata dopo la consegna? | `test_receipt_tamper_blocks_accept` | *eseguito*: accept rifiutato, `verify` segnala il problema |
| Giornale modificato a mano? | `test_journal_chain` | *eseguito*: `verify` fallisce |
| Messaggi recapitati solo al destinatario, letti una volta? | `test_messages_and_cursor` | *eseguito*: sì |
| Lease scaduto: niente scritture, niente subentro, rilascio solo dal coordinatore? | `test_lease_expiry` (orologio simulato a +5 h) | *eseguito*: sì |
| `serial` limita a una chat attiva? | `test_serial_mode_limits_to_one_chat` | *eseguito*: sì |
| Cambio di coordinatore senza conferma dell'utente? | `test_coordinator_change_needs_user` | *eseguito*: rifiutato con conferma vuota |
| Relay: on-behalf solo dal coordinatore? | `test_relay_submit_on_behalf` | *eseguito*: sì, sia per claim sia per submit |
| Scope con `..`, assoluti, wildcard, radice, `.aegis`? | `test_bad_scope` | *eseguito*: tutti rifiutati |

**Limiti dichiarati.** Lock non affidabile su cartelle sincronizzate (→ `serial`). Nessun sandbox: `check-write` è cooperativo. L'identità dell'utente non è verificabile. Non ho provato due chat Claude reali collegate alla stessa cartella del computer: **non eseguito**, ho simulato con processi separati.

---

## Controlli finali sul pacchetto

| Controllo | Esito |
|---|---|
| `python -m unittest discover -s toolbox/tests` | *eseguito*: 35 test, OK |
| Catalogo: 16 incluse / 24 riservate, path esistenti, nessuna chiamata irrisolta | *eseguito* |
| Riferimenti interni pendenti | *eseguito*: 0 |
| JSON validi (catalog, template, esempi) | *eseguito* |
| Pacchetto estratto in una cartella pulita e test rieseguiti da lì | *eseguito* (vedi consegna) |

## Non eseguiti

Invocazione nativa delle skill in un runtime reale; dispatch multi-agente reale; due chat Claude reali sulla stessa cartella; casi di prova in `evals/`; test delle skill upstream; compatibilità con Python 3.9 (testato solo su 3.13; il codice usa solo API presenti dalla 3.9). Nessuna garanzia di compatibilità con ogni runtime.
