# Guide Stage: dinamica umana e composizione dello sfondo

## Timeline della base completa con camera

Se la richiesta coincide con la base Stage completa importata **con camera**,
le nuove compilazioni evitano di ripetere nella guida compatta le istruzioni
temporizzate riconosciute già presenti nella base. Il modello traduce la
richiesta una volta; il programma conserva mapping, relazione con l’ambiente,
ottica, composizione finale, naturalezza e note manuali. Nessun testo del modello
viene tagliato o riscritto per eliminare ripetizioni.

Il confronto usa provenienza e formule finite di Stage: frasi sconosciute,
tempi/versi/appoggi differenti o istruzioni non presenti nella base restano nella
guida. Una base senza camera o priva della ricevuta completa mantiene la resa
precedente; una richiesta modificata mantiene la propria priorità. Non è un
controllo semantico universale né una nuova regolazione della forza guida.
Le versioni salvate restano esatte; ricompila per ottenere la nuova resa.

## Uso e priorità

Puoi richiamare una guida attiva come `<Video 1>` nella richiesta. Per i Video
movimento Stage riconosciuti, l’istruzione tecnica della guida completa viene
inserita dal programma una volta sola all’apertura, anche senza blocchi + Regia.
Non devi inserire segnaposto tecnici o aggiungere un blocco Regia per compilare.
Il modello traduce le azioni; gli altri tipi di guida mantengono la loro fase
dichiarata. Non cambia la priorità del testo attuale rispetto alla base importata.

La richiesta di base è un punto di partenza modificabile. Se la correggi o la
sostituisci, il testo attuale ha priorità su azioni, stato iniziale, modo di
muoversi e tempi della descrizione importata. Il Compiler non reinserisce la
vecchia sequenza Stage dopo il tuo testo: il Video completa soltanto i dettagli
compatibili lasciati liberi. Restano conservati identità, associazioni dei
Subject, natura degli oggetti e scelte di **+ Regia**. Non serve un nuovo flag.
La compilazione non modifica la richiesta salvata o le versioni precedenti.

Quando la base importata è invariata, le nuove compilazioni Video controllano
la compatibilità dei fatti iniziali,
non la presenza di parole come «La scena si apre». Una frase coerente con
Stage può rimanere nelle azioni senza essere riscritta. Il controllo segnala
contrasti riconoscibili su presenza, posa, posizione, appoggio, orientamento o
ambiente dichiarato del prop. Indica il Subject e il dato incompatibile.

L’apertura viene letta separatamente da azioni, uscita e composizione finale:
un personaggio può essere presente all’inizio e fuori campo alla fine. Gli
ingressi differiti della guida restano vincolanti se la richiesta non li modifica. I nuovi import conservano lo stato
iniziale strutturato Stage nella ricevuta; le guide già importate funzionano
senza reimportazione, con i fatti espliciti riconoscibili della guida e della
richiesta di base. La stessa vista dei vincoli serve al modello e al renderer.

Il controllo non risolve pronomi, ogni parafrasi o geometria libera. Un testo
non riconosciuto non viene dichiarato incompatibile solo per la formulazione;
la traduzione fedele e i conflitti semantici essenziali restano responsabilità
della stessa chiamata al modello, con chiarimento quando necessario. Il
programma non riscrive la prosa Video e non aggiunge retry. Tempi, + Regia,
contatti, dettagli e versioni salvate restano conservati.

Le nuove compilazioni separano nella retention il percorso, l’orientamento,
l’ordine delle azioni e i tempi dalla meccanica articolare del manichino.
La camera resta vincolante soltanto nei ruoli che la includono. Per i personaggi,
gli angoli articolari e le transizioni del proxy sono un riferimento debole:
il corpo deve ricostruire equilibrio, coordinazione e trasferimento del peso.
I contatti richiesti, le pose personalizzate e + Regia restano vincoli.
Solo il preset seduto standard riconosciuto del Video viene ridotto a posizione
seduta e piedi a terra, senza imporre braccia laterali o ginocchia ad angolo retto.
Le immagini guida e le pose diverse o personalizzate non ricevono questa riduzione.
Se si richiede naturalezza, la traduzione può descrivere la preparazione fisica
inerente all’azione entro il suo intervallo; non aggiunge una nuova azione o un
appoggio delle mani non richiesto. Non equivale a garantire una resa naturale.

Nel popup **Props e sfondo…**, dopo aver scelto un prop già presente e la sua
immagine Ambiente, **Disposizione dello sfondo** offre:

- **Mantieni disposizione della foto**: comportamento predefinito e precedente.
  Verifica che posizione e prospettiva del mobile siano compatibili con Stage.
- **Adatta disposizione alla guida Stage**: conserva arredi, materiali e luce
  della foto, autorizzando la ricomposizione di posizione e prospettiva secondo
  la guida e i contatti dei personaggi. Non aggiunge un secondo mobile.

La seconda scelta è esplicita, reversibile e disponibile anche nell’anteprima
di importazione con media. Non è selezionata automaticamente. La stessa foto
deve avere la stessa scelta in tutte le guide attive; in caso contrario correggi
le selezioni prima di compilare. Il Compiler non misura automaticamente
l’allineamento tra una foto e il Video. La modalità Adatta richiede ancora
collaudo nel generatore esterno, soprattutto se la composizione differisce molto.

Per una prova con ambiente soltanto testuale, descrivi l’ambiente nella richiesta,
non usare una Picture Ambiente né un Subject ambiente dipendente da quella foto,
e scegli per i props **Scena senza immagine di sfondo**. Rimuovi la foto anche
dagli ingressi effettivi del workflow H3: il testo del prompt non la scollega.
Non vengono esclusi automaticamente riferimenti già presenti nel cut.

La guida Stage resta `reference generation`: i confronti svolti non dimostrano
un vantaggio specifico aggiungendo `video editing` nel summary. Nessuna modifica
retroattiva a file, snapshot, versioni o testi originali Stage.

# Guide Stage e movimento naturale — sviluppo locale, 12 dicembre 2026

Le nuove compilazioni compattano anche il formato Stage con un solo personaggio.
Il video stabilisce tempi, percorso generale, orientamento e camera nel ruolo
selezionato. La postura viene realizzata con equilibrio, trasferimento del peso
e movimenti articolari naturali: l’articolazione del manichino è approssimativa.
Pose, contatti e indicazioni esplicite dell’utente restano vincoli; il programma
non impone un appoggio delle mani o altri gesti aggiuntivi. L’effetto sulla resa
va verificato nel generatore video esterno.

Il testo della richiesta viene tradotto anche quando contiene un’azione già
presente nella guida. Mani, piedi, sguardo e naturalezza devono restare nelle
azioni, non soltanto nel summary. Un tratto di prosa sostituito dalla sola guida
produce un errore visibile, senza tentativi automatici. Questo controllo rileva
l’assenza del contenuto, non certifica la fedeltà semantica di ogni traduzione.
I blocchi + Regia mantengono ordine, tempi, scelte e note tradotte.
Una nota come «fino a quando il soggetto si ferma» conserva il proprio limite
senza introdurre un movimento camera che non sia stato richiesto.
Con più blocchi, il programma inserisce la guida Stage dell’intero cut soltanto nel primo
tratto: i blocchi successivi non la ripetono e non ne spostano l’inizio.
Per richieste brevi senza parlato, il summary riusa le frasi delle azioni tradotte
quando rientrano integralmente nel limite di 700 caratteri: non aggiunge una
seconda interpretazione dei movimenti camera.
Una frase di apertura seduta equivalente alla posa e al mobile Stage già noti
può essere resa come indicazione diretta sul corpo, conservandone i dettagli.
Aperture diverse e ingressi differiti mantengono i controlli precedenti.

La compattazione richiede la provenienza dell’importazione e un formato noto.
Note libere, istruzioni personalizzate, ingressi/uscite e tempi restano conservati;
non viene aggiunta una precauzione generica sugli ingressi a una guida compatta
che non ne descrive. Misure dei blocchi non ridefiniscono mobili già associati
all’immagine ambiente. Sorgenti e prompt storici non vengono riscritti.

# Esclusione della griglia e token guida — locale, 7 dicembre 2026

Nelle nuove compilazioni il summary usa i token H3 esatti delle guide attive
(<Video N>/<Picture N>); eventuali ID tecnici video_N/picture_N riconosciuti
vengono convertiti dal programma usando gli slot. ID sconosciuti sono errori,
non riferimenti da inventare. Input e prompt già salvati non cambiano.
La retention delle guide Video di camera/movimento esclude esplicitamente
anche «floor grid». Questa esclusione riguarda la griglia del video guida,
non l’ambiente finale da Picture/Subject/richiesta. Il testo guida rimane
verbatim una sola volta; il Video di continuità non riceve la nuova esclusione.
È un’istruzione al generatore: verificarne l’effetto nel workflow H3 esterno.
Nessuna nuova inferenza o pubblicazione per questo collaudo.

# Mapping delle guide Video e apertura coerente

Correzioni incluse nella release **1.1.1** del 28 novembre 2026.
ZIP, tag e prompt delle versioni precedenti restano conservati.
[English](GUIDE-MAPPING-EN.md).

Il confronto Stage/H3 di Testing 3d ha mostrato un blocco bianco conservato
accanto all’auto. Nel primo prompt il mapping era presente, ma collegava il
proxy soprattutto al movimento; una frase generata aggiungeva inoltre una
seconda apertura con il personaggio già in scena. La prova dell’utente con un
prompt corretto ha eliminato il blocco. Non è un confronto a seed e impostazioni
controllati e non dimostra precisione geometrica o fedeltà universale di H3.

## Nuove compilazioni

- Le definizioni dei Subject mappati separano le sorgenti: aspetto e identità
  dalle Picture o dal contesto confermato; posizione, orientamento e movimento
  dalla figura dichiarata nel Video. Nessun Subject viene creato per una sagoma.
- Le istruzioni della guida specificano la sostituzione del proxy sul posto,
  dalla sua prima comparsa, con l’aspetto del Subject assegnato. Le sagome non
  sono oggetti aggiuntivi. Non viene analizzato semanticamente il video.
- Il testo inglese incollato nel Prompt guida resta identico ed è inserito una
  sola volta; il modello non lo riscrive. Slot e numeri Subject sono risolti dai
  mapping del cut, senza numeri fissati da Stage.
- Una riga esplicita `Opening:`, `Opening frame:` o `Opening composition:`
  nel testo di una guida movimento Subject/combinata viene fornita al modello
  come apertura autorevole. Non si deducono presenze o secondi con un parser
  della narrazione e non si trasferisce l’aspetto del proxy.
- Il modello non deve inventare una diversa apertura per gli stessi Subject.
  Il summary può riepilogare fedelmente l’apertura e lo sviluppo. L’ambiente
  resta integrabile dalla richiesta e dalle Picture/Subject nei ruoli dichiarati:
  strada, marciapiede e carreggiata non stabiliscono la presenza iniziale di
  un personaggio. Solo con una richiesta di movimento già coperto dalla guida
  il piano può contenere il solo evento guida. Ambienti, azioni aggiuntive,
  dialoghi e shot rimangono eventi espliciti. Conflitti essenziali richiedono
  una domanda, senza una proposta parziale.
- Le aperture coerenti nelle azioni sono ammesse. Il controllo confronta solo
  fatti iniziali espliciti riconoscibili; il fuori campo finale non determina
  la presenza iniziale. I contrasti individuati hanno una diagnostica specifica.
  Non sono riscritti prosa, battute o riferimenti e non vengono eseguiti retry.

Guide sola camera, Picture guida, cut senza guida attiva e Video privi di una
riga d’apertura mantengono il proprio percorso. I mapping movimento ricevono
le istruzioni esplicite sulle sorgenti; il controllo di compatibilità iniziale
si attiva solo quando una guida movimento dichiara la propria apertura.

## Conservazione e prova

Non serve una migrazione SQLite. Il renderer viene usato per le nuove versioni:
lettura, copia ed export dei vecchi prompt restituiscono il testo memorizzato.
Snapshot, versioni manuali, associazioni e file non sono ricalcolati dallo stato
corrente. Nessuna nuova compilazione viene avviata all’apertura del cut.

I test usano dati sintetici, risposte simulate, numeri Subject/slot non consecutivi,
guide disattivate, entrata ritardata, azioni/dialoghi aggiuntivi e conservazione
di vecchi prompt. Il caso salvato Testing 3d è verificato in sola lettura con un
piano simulato composto dal solo evento guida; nessuna versione è stata creata
e nessun modello è stato chiamato. La nuova generazione reale resta da provare.

Regressione dopo la correzione ambienti: 441 test Python (440 superati, uno
saltato), 114 JavaScript superati, schema e dipendenze verificati. Backend Mac
allineato dopo backup verificato, con 24 tabelle e 128 file media invariati.
Anche il cut salvato con l’ambiente testuale è verificato in sola lettura con
un piano simulato; nessuna inferenza reale o nuova versione creata per la prova.

Per ottenere una nuova proposta, aprire il cut e premere **Compila/Ricompila**.
Controllare il risultato prima della prova H3; la versione precedente rimane
disponibile nello storico.

## Scelta obbligatoria per i Video

Per ogni slot Video scegli **Usa nel cut** oppure **Escludi dal cut**. Se manca
la scelta, la compilazione si ferma prima di chiamare il modello e mostra un
avviso rosso. Usa attiva la guida del ruolo scelto e richiede le conferme di
presenza del file, descrizione/mapping e collegamento H3, oltre alla durata.
Per il ruolo Continuazione occorre anche selezionare la sorgente nel raccordo.
Escludi conserva il Video nel cut senza inserirlo nel prompt né richiederne le
conferme. Un Video escluso non può restare sorgente della continuazione o essere
richiamato nel testo come riferimento attivo. I Video già esplicitamente attivati
nelle versioni precedenti mantengono la scelta d’uso; quelli inattivi richiedono
una decisione. Nessuna versione storica o associazione viene riscritta.
