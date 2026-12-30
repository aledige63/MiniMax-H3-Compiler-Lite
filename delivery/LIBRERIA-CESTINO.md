# Cestino di immagini e Subject della libreria

Implementazione del **16 novembre 2026**, estesa il **4 dicembre 2026** su richiesta
dell’utente. Estensione locale non ancora pubblicata. [English](LIBRERIA-CESTINO-EN.md).

Aprire **Progetto e archivio → Libreria del progetto**, oppure **Immagini →
Dalla libreria del progetto**. Ogni immagine e Subject, anche senza nome,
ha il comando **Sposta nel cestino**. L’elemento scompare da Disponibili.
In **Cestino della libreria** si trovano **Ripristina** e **Elimina definitivamente**. Il contatore e
**Aggiorna elenco** permettono di verificare le modifiche da altri browser.
La gestione della libreria è disponibile anche con scena chiusa; il riuso
nel cut resta disabilitato finché la scena non viene riaperta.

Il cestino riguarda la disponibilità al nuovo riuso. Non rimuove immagini o
Subject dai cut esistenti, non cancella file, non cambia numeri, descrizioni,
conferme, associazioni, snapshot, hash o prompt conservati. Le modifiche nel
cut continuano a funzionare anche se l’elemento è nel cestino della libreria;
salvarle non lo ripristina automaticamente. Anche l’eredità esplicita dei
riferimenti di un cut conserva i suoi dati, indipendentemente dal cestino.

Cestinare un Subject non cestina le sue immagini. Cestinare un’immagine
non cestina i Subject che la usano. Un nuovo riuso dalla libreria di un Subject
con immagini cestinate richiede prima il loro ripristino, comprese le Picture
dei dettagli fisici. Il comando di riuso verifica le dipendenze nella stessa
transazione e non aggiunge elementi parziali al cut.

## Eliminazione definitiva di un’immagine o Subject

Nel Cestino della libreria premere **Elimina definitivamente** accanto all’elemento.
Il cestino è condiviso dall’intero progetto, anche quando si apre da una scena.
L’anteprima mostra il nome, il tipo, i file da rimuovere e quelli protetti.
Per procedere scrivere **ELIMINA**, spuntare la conferma e premere il pulsante
finale. Annulla non cancella nulla e riapre il cestino con l’elenco aggiornato.

La bozza e il testo manuale locali vengono salvati prima dell’anteprima; se il
salvataggio fallisce, l’errore resta visibile e non si invia una cancellazione.
Gli utilizzi in cut (anche cestinati e di altre scene), versioni, job/analisi
conservati, associazioni di altri Subject e confronti dimensionali impediscono
la cancellazione. Vengono controllati UUID e numeri locali alla scena, inclusi
richiesta, dialoghi, note, guide e fuoco. Un vecchio snapshot incompleto rende
esplicita l’impossibilità di verificare tutti gli usi; non autorizza forzature.
L’anteprima indica i dipendenti da risolvere: non cancella cut/versioni a cascata.

Un Subject inutilizzato può essere eliminato con le sole prenotazioni numeriche
obsolete; queste vengono rimosse senza rinumerare gli altri Subject o riscrivere
le bozze. Le sue immagini rimangono nella libreria. La cancellazione definitiva
libera il nome nel catalogo; uno spostamento reversibile nel cestino lo riserva.

Immagini, proxy e relativi file gestiti vengono rimossi solo se nessun contenuto
conservato ne richiede ID o hash. File condivisi, snapshot e ricevute storiche
possono mantenerli protetti. Nessun originale esterno o backup viene eliminato.
Un file bloccato resta nella coda di pulizia persistente: **Riprova pulizia dei file**
non ricrea il riferimento già eliminato. Il comando è idempotente; un piano
superato da modifiche concorrenti richiede di riaprire l’anteprima. Coda occupata
impedisce l’operazione. Le prove usano soltanto archivi temporanei, zero inferenze.

La cancellazione definitiva di progetti/scene/cut conserva il piano verificato
M6 e continua a proteggere anche i riferimenti presenti nel cestino della libreria.
Eliminando definitivamente un progetto si eliminano anche le sue voci di cestino.

## Archivio e API

SQLite **schema 8** aggiunge soltanto `library_trash`: progetto, tipo
`picture|unit`, ID del riferimento e data. Le descrizioni canoniche rimangono
in `project_references` / `project_units`; lo stato del cestino non entra nei DTO
Picture/Subject o negli snapshot. Un Subject cestinato viene trattenuto nella
libreria per consentirne il ripristino.

Prima del passaggio 7 → 8 viene creato un backup SQLite coerente
`data/workspace.before-library-trash.sqlite3`, con permessi privati. Versioni,
cut, riferimenti e media non vengono riscritti. Per il backup completo continuare
a conservare tutta `data/`, compresi file audio/video, non soltanto il database.

- `POST /api/trash/preview` e `POST /api/trash/purge`: selezione
  `scope=library_picture|library_unit`, `project_id` e `resource_id` UUID;
  conferma con piano hash, `confirmed=true`, `confirmation=ELIMINA`. Campo
  project_id assente nelle selezioni storiche; hash/idempotenza conservati.
- `GET /api/projects/{project_id}/library`: aggiunge `revision`,
  `trashed_pictures`, `trashed_units`; gli elenchi `pictures`/`units` contengono
  soltanto riferimenti disponibili.
- `PUT /api/projects/{project_id}/library/{kind}/{reference_id}/trash`:
  `LibraryTrashCommand`, con `command_id`, `expected_revision` del progetto,
  `expected_reference_revision` del riferimento e `trashed` booleano.

Comandi autenticati, idempotenti e transazionali. Modifiche concorrenti del
progetto o del riferimento restituiscono un conflitto senza applicare una
rimozione su dati obsoleti. Tutte le operazioni del cestino fanno zero inferenze.

File: `app/library.py`, `app/repository.py`, `app/archive.py`, `app/api.py`,
`app/contracts.py`, `app/static/project-library.js`, `app/static/app.js`.

## Verifiche

**333 test Python e 62 JavaScript superati**, schema esportato, dipendenze e
diff verificati. Dieci nuovi test API coprono rimozione/ripristino, file e
snapshot conservati, dipendenze, altri cut, scene chiuse, persistenza,
conflitti/retry, separazione fra progetti, backup/migrazione e cancellazione
definitiva di un progetto temporaneo. Quattro test JS coprono i comandi per ID,
le dipendenze, il ripristino, gli elementi senza nome e i pulsanti disabilitati.
Collaudo browser su archivio temporaneo: rimozione di immagine e Subject,
blocco del riuso dipendente, contatore del cestino e ripristino di entrambi.
Nessuna cancellazione di riferimenti reali per i test.
