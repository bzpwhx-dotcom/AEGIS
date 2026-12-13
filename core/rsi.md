# AEGIS v1.1 — RSI: miglioramento verificabile

Usa il risultato di ogni prova per decidere il passo successivo, entro l'obiettivo autorizzato. L'oggetto del miglioramento può essere il prodotto, una strategia offline, il routing, il metodo di verifica o AEGIS stessa (`evals/`). **Il risultato di un esperimento e l'adozione della modifica sono due decisioni distinte.** Registro: `templates/experiment.md`.

## 1. Ciclo

1. **Risultato osservabile.** Fissa comportamento atteso, criterio di accettazione, invarianti da preservare, criterio di arresto. Per un benchmark indica anche il costo da misurare e le condizioni che potrebbero falsarlo.
2. **Baseline.** Registra revisioni o hash degli input, configurazione, versione del verificatore, ambiente e dipendenze pertinenti. Tieni separati i risultati che hai riprodotto tu da quelli riferiti da altri. In un confronto usa gli stessi stimoli, dati e condizioni, seed compreso quando conta.
3. **Isola una variazione.** Lavora su una copia o in un ambiente separato. Tieni un controllo e cambia solo il minimo necessario per discriminare l'ipotesi. Verifica che il controllo produca il comportamento atteso. Se stai qualificando un rilevatore, includi un caso negativo controllato che deve fallire e ripeti il controllo dopo il ripristino.
4. **Analizza.** Leggi log e asserzioni, non solo l'exit code. Distingui regressione di comportamento, problema di fixture, ambiente incompleto e variazione concorrente degli input. Se ripetere in isolamento può chiarire la causa, ripeti. Tieni separati risultati sintetici e risultati su revisioni reali.
5. **Decidi e registra.** Conserva esito, limiti, azione successiva e riferimenti alle evidenze. Prosegui con il passo autorizzato successivo finché arrivi al risultato, a un blocco reale o a una decisione che spetta ad altri.

## 2. Promozione

- Una sola misura o un solo caso sintetico non bastano per cambiare in modo stabile l'ordine dei controlli o promuovere una strategia.
- Per promuovere servono criteri dichiarati, prove pertinenti, piano di rollback e il percorso di adozione del progetto.
- **Proponi, non applicare.** Le modifiche a governance, policy, routing approvato, skill, pianificazioni, pesi, registri altrui o produzione seguono le autorizzazioni e il processo del progetto, con approvazione umana.

## 3. Monitor di regressione (solo su richiesta)

- Confronta per contenuto gli input pertinenti con l'ultima baseline verificata, aggiunte e rimozioni comprese. Escludi cache e derivati che non incidono sulla prova.
- Se input, verificatore e ambiente rilevante coincidono e la ricevuta è valida, riusa l'esito.
- Se qualcosa è cambiato, acquisisci una copia isolata e ricontrolla le sorgenti alla fine della copia. Se sono cambiate durante l'acquisizione, scarta quella copia e ritenta entro un limite ragionevole. Una copia scartata non è una regressione confermata.
- Ricevuta: revisione, modalità di avvio, differenze, perimetro della prova, conteggi, exit code, log. Deduplica le esecuzioni concorrenti su revisioni equivalenti.
- Trigger su modifica ed esecuzioni periodiche richiedono autorizzazione e rispettano le pause. Il controllo periodico serve a riconciliare gli eventi persi e a segnalare le variazioni significative.

## 4. Misure e passaggi tra team o tra chat

- **Prestazioni**: registra separatamente prima esecuzione e ripetizioni quando il riscaldamento incide (cold/warm). Annota le attività concorrenti. Riporta la misura pertinente (es. percentili) con numero di campioni e limiti.
- **Stato persistente o asincrono**: combina un caso positivo reale con un tentativo duplicato o tardivo dopo il ripristino. Confronta identità, provenienza e contatori, non solo il risultato visibile, quando fanno parte del contratto.
- **Più team o più chat**: indica chi possiede la decisione, la prossima dipendenza e il riferimento alla ricevuta. Attribuisci ogni prova alla sua fonte, cioè all'etichetta di sessione e alla ricevuta sulla lavagna. Per la replica indipendente usa una versione identificata e registra il risultato a parte.
- Agente e automatismi restano entro i permessi esistenti.
