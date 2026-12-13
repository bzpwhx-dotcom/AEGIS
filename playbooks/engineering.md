# AEGIS v1.1 — Playbook engineering

| Fase | Output | Skill tipiche (`core/capability-routing.md`) | Gate |
|---|---|---|---|
| 1. Requisiti | obiettivo, criteri osservabili, invarianti, fuori perimetro | `grilling` | ambiguità bloccanti risolte con l'utente |
| 2. Dominio e architettura | glossario/ADR, interfacce, seam | `domain-modeling`, `codebase-design`, `prototype` | decisioni architetturali prese dal coordinatore |
| 3. Specifica | specifica e ticket locali (percorso AEGIS) | — (`to-spec`/`to-tickets` solo su invocazione dell'utente) | criteri di accettazione per ogni ticket |
| 4. Suddivisione | decisione per workstream; manifest HCAA o workstream su lavagna | — | scope disgiunti, prerequisiti di avvio chiari |
| 5. Implementazione test-first | codice + test | `tdd`, `diagnosing-bugs` | test definiti prima del codice |
| 6. Revisione | report standard/spec | `code-review` | revisione indipendente proporzionata al rischio |
| 7. Regressioni | ricevuta con comandi ed exit code | — (deterministico) | nessun test dichiarato senza esecuzione |
| 8. Accettazione | decisione motivata del coordinatore | — | checkpoint umano su scelte irreversibili, nuovi permessi, pubblicazione, cambi di contratto |

Con più chat: fasi 1–4 al coordinatore; 5–7 come workstream; 8 sempre al coordinatore.
