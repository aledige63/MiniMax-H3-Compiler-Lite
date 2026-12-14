# Regia nella richiesta — 1.5.0

Popup + Regia con blocchi blu al cursore e tre schede: Ripresa, Ottica e resa,
Fuoco. [Ottica e fuoco](OTTICA-FUOCO-IT.md). Atmosfera ancora rinviata.

## Formulazione della regia — modifica locale del 10 dicembre 2026

Le nuove compilazioni collegano inquadratura, angolazione e movimento in una
frase naturale, composta dal programma con le sole scelte esplicite del popup.
Per esempio: `The camera holds a static, eye-level medium shot.`
Con un movimento: `In a low-angle close-up of <Subject 1>, the camera pushes in
with small amplitude at slow speed.` Ampiezza, velocità e Subject compaiono solo
se scelti. Il piano americano conserva esplicitamente il taglio dalle ginocchia
in su; quadro inclinato e movimento di roll restano distinti.

La stessa formulazione vale per i preset degli Shot: i cambi mantengono lo
stacco e il loro tempo. I blocchi + Regia continuano invece lo Shot corrente.
Restano invariati tempi assoluti/relativi, durata, note tradotte nella singola
chiamata, ottica, fuoco e relativi reset. Nessuna scelta implicita di camera fissa,
inquadratura o soggetto; nessuna riscrittura libera affidata al modello.

Le bozze, le impostazioni del popup e gli input hash non cambiano. Le versioni
compilate e i testi manuali già salvati conservano il testo originale: soltanto
una nuova compilazione produce la nuova formulazione. Il collaudo usa esempi e
archivi temporanei, senza ricompilare i cut reali né generare video H3. Il diverso
stile della frase non garantisce di per sé maggiore fedeltà del generatore.


## Uso

Mettere il cursore nella richiesta e premere **+ Regia**, accanto a **+ Shot**.
La finestra offre inquadratura, angolazione, movimento, Subject e note in
italiano. Ampiezza e velocità compaiono soltanto per un movimento effettivo.
L’estratto della richiesta mostra il punto d’inserimento. La scelta di un menu
e Annulla non modificano la bozza; Inserisci applica il blocco blu.

Un clic sul blocco riapre la finestra con le impostazioni già selezionate:
Applica modifiche conserva la posizione, Rimuovi elimina il solo blocco.
Il testo circostante resta identico. Sono disponibili copia/taglia/incolla
dei blocchi nell’editor e annulla/ripeti. Il clipboard dell’app conserva le
impostazioni e assegna un nuovo ID alle copie; un richiamo incollato come solo
testo da un programma esterno, senza impostazioni, viene segnalato e impedisce
la compilazione. Non ricostruire scelte mancanti dal nome del blocco.
Il clipboard non trasferisce associazioni Subject fra scene differenti né
richiami Picture/Video/Audio fra cut: in questi casi richiede di scegliere
esplicitamente i riferimenti nel nuovo contesto, senza equiparare numeri locali.

I blocchi continuano lo Shot corrente. **+ Shot** rimane il comando per gli
stacchi, con tempi assoluti espliciti. Inquadratura e angolazione rimangono
valide fino alla modifica successiva; un nuovo movimento sostituisce il
precedente. Inizio, durata e arresto del movimento vengono dalla richiesta:
il programma non inventa zoom, arresti o nuovi shot. Ad esempio: camera fissa
e mezzo primo piano; a 2 secondi pedestal up mentre il personaggio si alza;
quando è in piedi un nuovo blocco camera fissa.

Tempi espliciti immediatamente prima di un blocco sono letti dal programma,
anche con numeri semplici scritti in lettere in italiano o inglese (zero–venti,
sempre entro la durata del cut):
`A 2 secondi,` / `At 00:02.500,` indicano un tempo assoluto nel cut;
`Dopo 2 secondi` / `After 2 seconds,` restano intervalli relativi.
Sono equivalenti anche `dopo due secondi` / `After two seconds,` e
`a due secondi` / `At two seconds,`. I numeri nel resto della prosa non
diventano tempi: servono il prefisso temporale e l’unità esplicita.
Vengono inseriti in inglese insieme alla regia, una sola volta, senza chiedere
al modello di tradurre un frammento isolato. Non sono nuovi Shot. Le altre
forme temporali nel testo restano parte della traduzione narrativa. Un tempo
oltre la durata dichiarata è rifiutato prima dell’inferenza; oltre la durata
stimata impedisce la conferma, conservando la proposta da rivedere.

Le vecchie bozze con regia generale restano utilizzabili con le loro fasi.
Il popup avvisa esplicitamente quando Inserisci sostituirà la regia generale
con un blocco al cursore; Annulla la conserva. Le inquadrature della libreria
possono fornire le scelte del popup, copiate nel blocco del cut. Non trasformare
automaticamente le regie delle bozze o delle versioni salvate.

## Contratto

`CompileInput.camera_blocks` contiene ID locali cN e `CameraDirection` con fase
`as_requested`, senza battuta associata. La richiesta conserva marcatori
`[[regia:cN]]`, mostrati come blocchi nell’editor. Default vuoto omesso dagli
hash storici; nessuna migrazione SQLite. Gli snapshot delle nuove versioni
conservano testo e impostazioni esatti.

Quando sono presenti blocchi, il programma divide la richiesta ai confini
dei blocchi e degli Shot già riconosciuti. La singola chiamata riceve
`request_segments` in ordine. Nella correzione locale del 4 dicembre 2026
(non ancora pubblicata), `narrative_parts` restituisce un campo obbligatorio per
ogni tratto (`r1`, `r2`, …), ciascuno con il proprio array di azioni/eventi.
Un tratto sorgente non vuoto richiede contenuto; il programma assembla i confini
`segment_id` e l’ordine dalla richiesta, senza delegarli al modello. Il formato
piatto precedente resta leggibile per lo storico; senza blocchi resta invariato.
Nessun testo omesso viene riempito o spostato automaticamente.
Confini adiacenti Shot/Regia sono raccolti negli `events` dello stesso tratto,
conservando ogni istruzione in ordine: non creano tratti vuoti artificiali.
Il renderer verifica numero, identità e ordine dei segmenti e l’assenza di
segmenti sorgente non vuoti lasciati senza contenuto. Inserisce le scelte camera
standard e gli Shot dai dati sorgente, senza farli riscrivere dal modello.
Le note sono tradotte nella stessa chiamata, nel campo distinto `camera_notes_en`:
una traduzione obbligatoria per ogni blocco con note (cN), regia generale
(main) o richiamo Shot con preset dotato di note (sN). Il renderer inserisce
ogni traduzione accanto alla propria regia; le azioni narrative non devono
ripeterla. Anche un blocco composto soltanto da note può restare senza azioni.
Una traduzione mancante/vuota, una nota aggiunta o marcatori/riferimenti non
validi bloccano la proposta con un errore esplicito. Nessun retry o seconda
inferenza. I vecchi piani senza il campo restano leggibili; una nuova
compilazione con note richiede tutte le traduzioni. Nessuna riscrittura delle
versioni conservate.

Questa protezione certifica i confini, le scelte standard e la presenza delle
traduzioni obbligatorie delle note: la fedeltà semantica
della prosa tradotta resta da rivedere. Le istruzioni di camera scritte come
solo testo continuano a dipendere dall’interpretazione del modello.

ID mancanti o duplicati, Subject esclusi/rimossi, riferimenti mancanti nelle
note e movimenti incompatibili con una guida Video camera sono errori espliciti.
La rinumerazione della scena aggiorna Subject e note dei blocchi della bozza,
senza toccare versioni e snapshot storici. L’editor si blocca con scene chiuse
o navigazione; una risposta del popup non può modificare un altro cut o una
richiesta cambiata nel frattempo. Salvataggi e interazioni non chiamano modelli.
