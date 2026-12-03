# Richieste lunghe e spazio di risposta — 1.5.0

La compilazione testuale richiede a Ollama **16.384 token di contesto** anche
senza guide lunghe. Il massimo di risposta resta 1.200 token. Le istruzioni
interne, i riferimenti e la regia possono occupare gran parte del contesto:
una risposta interrotta non dimostra un rifiuto del movimento richiesto.
Richieste e note non vengono troncate. L'opzione vale per la singola chiamata,
non cambia le impostazioni globali o il modello. Nessun download o retry.

Se i conteggi dimostrano l'esaurimento del contesto, la diagnostica distingue
questo caso dal raggiungimento del limite di risposta. Conteggi mancanti non
permettono tale conclusione. Non vengono proposte risposte parziali. La capienza
effettiva dipende comunque dal modello/servizio configurato.

Un movimento continuo dai piedi al viso può stare in un solo blocco Regia:
inquadratura iniziale, percorso lungo il corpo, arrivo e arresto nelle note;
posa e azione nella richiesta. Non serve + Shot. Se le note definiscono il
percorso, lasciare il movimento standard non specificato e non scegliere camera
fissa. Truck destra seguito da truck sinistra richiede un'inversione; la direzione
corretta dipende dalla geometria della ripresa, non solo dall'anatomia.

Le note vengono tradotte nella stessa chiamata e inserite dal programma.
Rivedere la traduzione e verificare la resa nel workflow H3 esterno.

English: [RESPONSE SPACE](CONTESTO-TESTO-EN.md).
