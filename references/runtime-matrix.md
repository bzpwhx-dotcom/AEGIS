# AEGIS v1.1 — Matrice runtime (punto di partenza, non verità)

Usala per preparare la discovery del §3 di `core/operating-protocol.md`. Nessuna voce è **verificata sull'account**: lo diventa solo quando il coordinatore la accerta nel runtime reale. Una voce più vecchia di 30 giorni va riverificata prima di finire in una policy.

Stati possibili: **documentato** (fonte ufficiale Anthropic), **riportato** (fonte terza che cita la pagina ufficiale), **annunciato**, **ignoto**.

Rilevazione: 2026-12-10/13, a cura di AEGIS v1.1 durante la preparazione del pacchetto.

## Modelli Claude

| Modello | ID API | Prezzo input/output per MTok | Effort | Stato | Fonte |
|---|---|---|---|---|---|
| Claude Opus 5.5 | `claude-opus-5-5` | $4 / $20 | low, medium, high, xhigh, max; default **medium** | documentato | platform.claude.com/docs — models/opus-5-5 (overview, migration guide) |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | $2 / $10 | livelli non verificati; una fonte terza indica medium come default nelle app e high nella API | prezzo documentato, effort riportato | platform.claude.com/docs — models/sonnet-5-5; emergent.sh (terza parte) |
| Claude Fable 5.2 | `claude-fable-5-2` | $8 / $40; fast mode $16 / $80 | ignoto | riportato | pagina prezzi citata da sessionwatcher.com e techjacksolutions.com (terze parti) |
| Claude Haiku 5.5 | `claude-haiku-5-5` | da $0,10 / $0,50 | ignoto | documentato (solo prezzo) | tabella comparativa su platform.claude.com/docs — models/opus-5 |
| Claude Opus 5.6 | — | — | — | **non rilasciato** all'8 dicembre 2026; solo voci | leanzero.net, aiprimetech.io (terze parti) |

## Note operative

- **L'effort cambia quanti token vengono prodotti, non il prezzo per token.** Il thinking si fattura come output. Confronta sempre il costo per risultato accettato (`operating-protocol.md` §11).
- **Cache read**: Opus 5.5 e Fable 5.2 costano entrambi $0,20/MTok in lettura (dato riportato). Sui carichi con molto contesto riusato, la differenza di costo tra i due modelli si riduce.
- **Fable 5.2** ha salvaguardie aggiuntive su biologia e cybersecurity. Mythos 5.2 è lo stesso modello, ad accesso riservato. Per lavoro SOC operativo (exploit, TTP offensive, red teaming), prima di assegnargli la route `specialist_review` o `security`, verifica con un campione di prompt reali.
- Su Opus 5.5 il thinking adattivo è sempre attivo: si regola solo con l'effort, non si disattiva.
- In claude.ai il consumo va contro la quota del piano, non a token. Il campo `budget` di una missione resta *ignoto*, salvo uso API autorizzato.

## Delega nel runtime

| Runtime | Delega nativa | Note |
|---|---|---|
| Claude Code | subagenti nativi; CLI `claude` non interattiva | verifica con `claude --help` e la documentazione ufficiale (code.claude.com/docs) |
| Codex | `codex exec` | verifica con `codex exec --help` (developers.openai.com/codex) |
| Chat Claude (app/web) | dipende dalla sessione | se non hai uno strumento di subagente verificato: `delegation: false` |
