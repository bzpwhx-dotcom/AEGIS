# AEGIS v1.1

**Autore e contatto** · Alessandro Piana · [Alessandro.Piana@DXC.com](mailto:Alessandro.Piana@DXC.com) · [Profilo LinkedIn](https://www.linkedin.com/in/alessandro-piana-1a22496a/)

**Adaptive Engineering, Governance & Intelligence System** è una skill per coordinare il lavoro di un assistente AI quando un incarico richiede più passaggi, strumenti o chat. Aiuta a rispondere a tre domande concrete. Chi ha preso una decisione? Quali strumenti erano disponibili? Quale prova permette di considerare concluso il lavoro?

L’utente stabilisce obiettivo e permessi. Un agente coordinatore divide il lavoro, sceglie gli strumenti di cui ha verificato la disponibilità e decide se accettare i risultati. In una revisione software, per esempio, una chat può proporre una correzione e un’altra controllarla. Prima di accettarla, il coordinatore distingue i test effettivamente eseguiti dalle verifiche ancora da fare e registra le prove disponibili.

La versione 1.1 include un protocollo per coordinare più chat sullo stesso obiettivo, 16 skill di consultazione e strumenti per scegliere a chi affidare un compito. Per vedere come funziona in pratica, esplora [l’esempio su due chat](examples/README.md).

[Scarica il white paper di Alessandro Piana (Word, in inglese)](./AEGIS-v1.1-White-Paper.docx) · [Apri le istruzioni della skill](./SKILL.md)

## Tabella delle versioni

| Versione | Data | Pacchetto | Modifiche |
|---|---|---|---|
| 1.0 | — | `AEGIS-v1.0.zip` | Prima integrazione di Adaptive Routing 2.1 HCAA, RSI e della libreria Matt Pocock completa |
| 1.1 | 2026-12-13 | `AEGIS-v1.1.skill` | Il core diventa fonte di verità (fonti originali assorbite e rimosse); libreria ridotta alle 16 skill invocabili dal modello; catalogo pulito con stabilità e provenienza; regole per le chiamate tra skill; `routing.py` con provider configurabili, `delegation` ed errori espliciti; `coord.py` e `core/multi-session.md` per il coordinamento tra chat; matrice runtime; playbook estesi più `bid-security`; esempio completo; casi di prova comportamentali; NOTICE delle licenze. Dettaglio e verifiche in `VALIDATION.md` |

Ogni documento del pacchetto riporta "AEGIS v1.1" nel titolo.

## Installazione

Un solo ingresso: `SKILL.md`. Rendi disponibile la cartella `AEGIS/` come skill con il meccanismo del tuo runtime. Le 16 skill in `library/skills/` sono materiale di consultazione che AEGIS legge su richiesta. Il loro `SKILL.md` è rinominato `SKILL.upstream.md`, con contenuto identico: così il pacchetto ha un solo ingresso e nessun runtime le registra come skill separate. Per installarne una in modo nativo, copia la sua cartella e rinomina il file in `SKILL.md`.

Le 24 skill riservate all'utente non sono incluse. Se ti servono, installale da upstream con il meccanismo nativo; AEGIS non installa plugin, hook o dipendenze. L'elenco è in `library/catalog.json` → `human_only_not_bundled`.

## Struttura

```
AEGIS/
├── SKILL.md                 ingresso, costituzione, ciclo
├── core/                    fonte di verità (protocollo, routing, RSI, multi-sessione)
├── references/              matrice runtime con stato e data
├── playbooks/               engineering, research, business, bid-security
├── templates/               mission, evidence, experiment, handoff
├── examples/                caso completo su due chat
├── evals/                   casi di prova comportamentali
├── toolbox/                 routing.py, hcaa.py, coord.py + 35 test
├── library/                 16 skill Matt Pocock (MIT) + catalogo
├── NOTICE.md                licenze e provenienza
└── VALIDATION.md            ragionamento e verifica di ogni modifica
```

## Limiti

AEGIS non è un orchestratore autonomo né un confine di sicurezza. Non ha verificato l'accesso a un runtime multi-agente reale, a modelli o account: la matrice runtime è un punto di partenza da verificare. La licenza delle componenti AEGIS è ancora da dichiarare (`NOTICE.md`).
