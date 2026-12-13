# AEGIS v1.1 — Composizione dinamica delle capacità

Il router sceglie insieme, per ogni missione: modello, effort, skill, strumenti, contesto, modalità di esecuzione e livello di assurance. Più skill non significa più qualità: scegli l'insieme minimo utile.

## 1. Procedura

1. **Catalogo.** Consulta `library/catalog.json`. Contiene due liste:
   - `bundled`: 16 skill invocabili dal modello, incluse in `library/skills/`;
   - `human_only_not_bundled`: 24 skill che solo l'utente può invocare, non incluse.

   Scegli il minimo insieme utile e risolvi prerequisiti e dipendenze (`calls_skills`). Le skill con `stability: experimental` restano escluse, salvo una scelta motivata e autorizzata dall'utente.
2. **Caricamento.** Se la skill è installata nel runtime, usa il meccanismo nativo (Skill tool o equivalente). Altrimenti leggi `library/skills/<nome>/SKILL.upstream.md` (è il `SKILL.md` originale, rinominato) e solo le risorse che servono, poi segui le istruzioni come se la skill fosse stata invocata. Questo si può fare solo con le skill in `bundled`, che sono tutte invocabili dal modello. Non dichiarare mai riuscita un'invocazione che non è avvenuta.
3. **Chiamate tra skill.** Quando una skill della libreria dice "call the Skill tool with X":
   - X è installata nel runtime → invocala in modo nativo;
   - X è in `bundled` → leggi `library/skills/X/SKILL.upstream.md` (una skill per volta, come vuole la convenzione upstream);
   - X è in `human_only_not_bundled` o non esiste → non eseguirla. Di' all'utente quale comando lanciare, oppure segui il percorso AEGIS locale descritto nella §3.
4. **Skill riservate all'utente.** Rispetta `disable-model-invocation: true` e `policy.allow_implicit_invocation: false`. Solo l'utente invoca quelle skill. Non aggirare il vincolo ricostruendone la procedura a memoria o passandola a un agente. Anche AEGIS non può invocarle implicitamente. Proponi il comando all'utente.
5. **Prerequisiti di progetto.** Prima di usare una skill, verifica setup, issue tracker, documentazione e dipendenze che richiede. Esempio: `code-review` si aspetta che l'issue tracker sia stato fornito. Se non lo è, chiedilo all'utente; il setup upstream (`setup-matt-pocock-skills`) è riservato all'utente e non è incluso nel pacchetto. Non pubblicare ticket o PR, non avviare installazioni, non modificare configurazioni senza autorità. Se una skill richiede azioni incompatibili con il perimetro, blocca quella parte e scegli un percorso AEGIS locale o chiedi autorizzazione. Esempi: `pr` apre pull request; `git-guardrails-claude-code` e `setup-pre-commit` modificano configurazioni.
6. **Contratto di missione.** Compila `templates/mission.json`: ruolo, missione, skill con revisione, contesto, output, strumenti, scope, criteri, budget, scadenza, tentativi. I worker ricevono solo le risorse pertinenti, non la libreria intera. Gli scope e i permessi li impone il runtime. Con più chat, lo scope coincide con quello del workstream sulla lavagna.
7. **Valutazione.** Valuta le prove. La RSI può confrontare configurazioni diverse con gli stessi stimoli, budget e criteri. Non rendere stabile un routing sulla base di un singolo caso.

## 2. Esempi di routing

| Bisogno | Skill inclusa (modello) | Equivalente riservato all'utente (non incluso) |
|---|---|---|
| Ambiguità nei requisiti | `grilling` | `grill-me`, `grill-with-docs` |
| Modello di dominio, glossario, ADR | `domain-modeling` | — |
| Architettura, moduli, seam | `codebase-design` | — |
| Prototipo esplorativo | `prototype` | — |
| Specifica e ticket | percorso AEGIS locale (§3) | `to-spec`, `to-tickets` |
| Implementazione | `tdd` | `implement`, `implement-spec` |
| Bug | `diagnosing-bugs` | — |
| Revisione del codice | `code-review` (rispetta parallelismo e fallback previsti) | — |
| Ricerca | `research` | — |
| Documenti per agenti, steering file | `writing-for-agents` | — |
| Passaggio di consegne | `templates/evidence.md` + `coord.py handoff` | `handoff` |
| Retrospettiva | esperimento RSI (`templates/experiment.md`) | `retro` |

## 3. Percorsi AEGIS locali (quando la skill giusta è riservata all'utente)

Producono un deliverable nella cartella di lavoro senza pubblicare nulla:

- **Specifica**: obiettivo, perimetro, requisiti numerati, criteri osservabili, invarianti, fuori perimetro, domande aperte.
- **Ticket**: un file per ticket con titolo, contesto, criterio di accettazione e dipendenze. Non li apri nel tracker.
- **Handoff**: ricevuta (`templates/evidence.md`) più una nota di ripresa. Con più chat la nota si salva con `coord.py handoff`.

Proponi comunque all'utente la skill riservata equivalente, se preferisce usarla lui.

## 4. Fonte delle regole d'invocazione

La convenzione upstream è in `library/invocation-upstream.md` (copia invariata). AEGIS la applica così:

- una chiamata al Skill tool porta **una** skill;
- una skill riservata all'utente non si raggiunge da nessun'altra skill;
- chi legge soltanto `GLOSSARY.md` non sta usando `domain-modeling`: è una lettura passiva, non la disciplina attiva.
