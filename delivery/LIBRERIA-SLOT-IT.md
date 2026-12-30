# Riuso dalla libreria e modifiche locali agli slot

Correzione locale successiva alla 1.1.1, non pubblicata.

Il riuso viene eseguito sul server prima di fondere il risultato con i campi
locali non salvati. Se un'immagine viene rimossa soltanto nella bozza del
browser, il server conserva ancora il suo slot: proporlo per un'altra immagine
causava il rifiuto «Assegna esplicitamente uno slot libero da 1 a 9…».

La pianificazione ora considera entrambe le disposizioni, locale e salvata.
I nuovi riferimenti usano slot liberi in entrambe. Una Picture già registrata
ma rimossa localmente viene ripristinata nel proprio slot salvato, purché non
entri in conflitto con un'altra immagine della bozza. Una scelta esplicita viene
ricontrollata contro lo stato aggiornato prima del comando, senza spostarla
automaticamente in un altro slot.

Se non c'è spazio perché gli slot sono ancora occupati sul server, la finestra
chiede di salvare le rimozioni o rivedere la disposizione. Non forza il
salvataggio e continua a permettere i ricaricamenti utili a risolvere conflitti.
Testo, rimozioni/spostamenti locali e manuale restano conservati; il riuso di
una sola Picture non crea Subject. UUID e versioni storiche non cambiano.

Verifiche: nove nuove regressioni, 132 test JavaScript complessivi superati.
Browser su archivio temporaneo: vecchio rifiuto riprodotto con slot occupato,
poi riuso riuscito sia del Subject sia della Picture con slot corretto. Testo
e rimozione pendenti conservati fino al salvataggio esplicito, zero inferenze.
Controllo sul caso reale in sola lettura: tutte le richieste di modifica bloccate
prima dell'invio; lo slot proposto passa da quello occupato a uno realmente
libero quando si simula una rimozione non salvata. Nessun elemento aggiunto
al progetto reale durante la verifica. Nessuna pubblicazione.
