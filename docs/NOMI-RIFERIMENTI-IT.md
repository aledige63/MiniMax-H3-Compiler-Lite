# Nomi obbligatori e univoci per immagini e Subject

Sviluppo locale del 30 novembre 2026, successivo alla 1.1.1 e non pubblicato.

**+ Immagine** e **+ Subject** aprono una piccola finestra per scegliere il nome.
Non si crea nulla fino alla conferma; Annulla conserva anche le modifiche locali
non salvate. Il nome non può essere vuoto o composto soltanto da spazi.
Nel caricamento tramite trascinamento/selezione multipla si propone il nome del
file, da confermare o modificare per ogni immagine. Annulla interrompe il resto
del caricamento, senza creare il riferimento o caricare quel file.

Nel progetto non si possono creare due immagini con lo stesso nome, né due
Subject con lo stesso nome, anche se appartengono a scene differenti. I due
registri restano distinti: un’immagine e un Subject possono chiamarsi entrambi
Alex. Per usare lo stesso riferimento in un altro cut scegliere la libreria;
il riuso mantiene l’UUID e non è una nuova identità omonima.

Il confronto ignora maiuscole, spazi iniziali/finali e spazi ripetuti; normalizza
Unicode equivalente (NFKC/casefold). Il testo del nome salvato resta quello scelto,
senza rinomine automatiche. Anche i riferimenti nel cestino riservano il nome,
così il loro ripristino non crea nuove collisioni. In caso di conflitto, riusare
il riferimento esistente o scegliere un altro nome.

La stessa regola vale quando si modifica il nome nei campi del cut. Il salvataggio
rifiutato conserva i dati precedenti sul server e lascia le modifiche nel browser
per poterle correggere. I nomi obbligatori sono indicati accanto al campo.
Rinomine multiple vengono validate sullo stato finale, consentendo uno scambio
esplicito di due nomi senza collisioni intermedie.

I vecchi duplicati e i vecchi riferimenti senza nome rimangono leggibili,
riutilizzabili e conservabili finché il nome non cambia; non vengono uniti,
rinominati o cancellati automaticamente. Si possono assegnare nuovi nomi univoci
alle identità esistenti senza cambiare UUID, associazioni o versioni storiche.

Il popup verifica il nome tramite GET
`/api/projects/{id}/library/name-check?kind=picture|unit&name=...`.
Il controllo autorevole è nella transazione SQLite dei comandi del cut, inclusi
salvataggio e compilazione: protegge anche da due browser concorrenti e impedisce
scritture parziali. Errori 422 `reference_name_required` e
`reference_name_duplicate`. `AddItemCommand.name` è necessario per le nuove
Picture/Subject; resta omesso nei vecchi comandi e negli altri tipi di aggiunta.
Snapshot, ricevute pregresse, schema SQLite 8 e hash storici restano conservati.
Nessuna inferenza è necessaria per controllare i nomi.

Regressioni: `tests/test_reference_names.py`; test JS di creazione, annullamento
e caricamento. Collaudo browser con archivio temporaneo separato, nomi vuoti e
duplicati, correzione nel popup, rinomine, testo locale preservato, inglese e
schermo stretto. Nessun dato reale modificato durante le prove.
