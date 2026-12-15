# Importazione di un pacchetto Stage

Puoi richiamare una guida attiva come `<Video 1>` nella richiesta. Per i Video
movimento Stage riconosciuti, l’istruzione tecnica della guida completa viene
inserita dal programma una volta sola all’apertura, anche senza blocchi + Regia.
Non devi inserire segnaposto tecnici o aggiungere un blocco Regia per compilare.
Il modello traduce le azioni; gli altri tipi di guida mantengono la loro fase
dichiarata. Non cambia la priorità del testo attuale rispetto alla base importata.

## Richiesta di base insieme ai media

Nelle nuove compilazioni, una base completa con camera ancora invariata evita
la ripetizione delle istruzioni temporizzate riconosciute nella guida compatta.
La richiesta viene tradotta per intero e la prosa del modello resta intatta.
Istruzioni non equivalenti, dettagli finali e note manuali sono conservati.
[Condizioni e limiti](GUIDE-MAPPING-IT.md).

Quando il pacchetto contiene la descrizione autonoma v1, **Prepara anche la
richiesta di base** permette di aggiungerla durante l’importazione di immagini
e Video. È preselezionata alla prima importazione; nelle reimportazioni resta
spenta per conservare la richiesta. Puoi disattivarla anche al primo import.

Dopo aver scelto guide, associazioni dei Subject e oggetti, premi **Prepara
richiesta di base**. Il Compiler usa composizione, azioni e tempi dichiarati
nel JSON Stage: non analizza il filmato e non chiama un modello. La sezione
camera resta nelle guide e in **+ Regia** per impostazione predefinita. Con
**Includi anche le istruzioni camera nella richiesta**, inizialmente spenta a
ogni caricamento, aggiungi anche le sezioni camera già presenti nel JSON:
movimenti, framing, ottica e relativi tempi. La scelta appare quando prepari la
base e la fonte contiene istruzioni camera. Non cambia ruolo o attivazione del
Video, né aggiunge movimenti non descritti da Stage. La base è in inglese, come la fonte;
puoi arricchirla o correggerla nell’anteprima modificabile prima di applicare.
Solo il preset seduto standard noto, per personaggi umani con guida movimento,
perde le articolazioni incidentali di braccia e ginocchia; pose personalizzate,
contatti, presenze e tempi restano conservati. Le misure standard del proxy non
ridimensionano un mobile dichiarato già presente nello sfondo.

Scegli **Aggiungi in fondo** oppure **Inserisci al cursore**: nessun testo
esistente viene cancellato e non è disponibile la sostituzione dell’intera
richiesta. Il cursore è quello all’apertura della finestra; non può dividere
blocchi Regia/Shot o riferimenti. Il riepilogo **Prima/Dopo** mostra la richiesta
completa. Solo **Applica importazione** salva bozza, guide e aggiunta insieme.
+ Regia, dialoghi, Subject, prompt manuale e versioni restano conservati.

Una modifica ad associazioni, selezione delle guide, natura degli oggetti o inclusione camera
richiede **Rigenera base**: l’anteprima precedente resta visibile fino alla
rigenerazione esplicita, che ne sostituisce il contenuto. Le informazioni
mancanti bloccanti su azioni e composizione richiedono un’integrazione concreta;
quelle della camera vengono incluse solo scegliendo di importare anche quella
sezione. Anche eventuali Subject o oggetti citati soltanto dalla camera vanno
associati esplicitamente. Il riepilogo indica se la camera è inclusa e richiama
la verifica di sovrapposizioni con le altre scelte di regia, senza modificarle.

La casella consente di confrontare guida Video con o senza camera esplicitata
nel testo. Non modifica la politica di priorità richiesta/guida, la forza della
guida o il generatore H3 e non garantisce il risultato visivo. I campi della
modalità **solo descrizione** mantengono la loro scelta camera separata.

Nelle reimportazioni, l’aggiornamento della richiesta richiede la spunta
separata **Sostituisci solo il tratto Stage già importato nella richiesta**.
Si sostituisce soltanto quel tratto, se unico e invariato; il resto del testo
rimane intatto. Se il tratto è stato modificato a mano o non è individuabile,
la sostituzione si blocca: disattiva la richiesta di base per reimportare
soltanto le guide. La provenienza è ricordata anche passando da una modalità
all’altra, evitando l’aggiunta automatica di una seconda copia.

Controlla la coerenza delle istruzioni esplicite nella richiesta e in + Regia.
Le modifiche intenzionali alla traccia Stage hanno priorità sulla traccia importata. Il riepilogo segnala questa verifica: non certifica
semanticamente la coerenza di ogni modifica e non risolve conflitti in silenzio.
Pacchetti privi di descrizione valida mantengono l’importazione media normale,
senza inventare una richiesta dai soli fotogrammi. Nessun nuovo campo Stage
obbligatorio e nessuna modifica alle ricevute o versioni già conservate.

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

La richiesta di base è un punto di partenza modificabile. Se la correggi o la
sostituisci, il testo attuale ha priorità su azioni, stato iniziale, modo di
muoversi e tempi della descrizione importata. Il Compiler non reinserisce la
vecchia sequenza Stage dopo il tuo testo: il Video completa soltanto i dettagli
compatibili lasciati liberi. Restano conservati identità, associazioni dei
Subject, natura degli oggetti e scelte di **+ Regia**. Non serve un nuovo flag.
La compilazione non modifica la richiesta salvata o le versioni precedenti.

## Disposizione dell’immagine ambiente

Nell’anteprima con media, per un oggetto **Già presente nell’ambiente** scegli
la sua immagine di sfondo. **Disposizione dello sfondo** mantiene la foto per
impostazione predefinita oppure permette di **Adattare disposizione alla guida
Stage**, conservando arredi, materiali e luce. La scelta resta modificabile nel
popup **Props e sfondo…** della guida. Con la stessa foto in più guide attive
usa scelte coerenti. Nessuna analisi automatica garantisce l’allineamento:
verifica i contatti e la resa nel generatore. La sola descrizione non applica
questa opzione. [Dettagli e limiti](GUIDE-MAPPING-IT.md).

Implementazione locale dell'11 dicembre 2026, in collaudo; non inclusa nella release pubblica 1.5.0. Contratto del pacchetto: `stage-compiler-package`, versione 1. Nessuna generazione o analisi AI viene avviata dall'importazione.

## Preparazione

Apri il cut di destinazione e aggiungi i Subject che vuoi associare, anche dalla libreria del progetto. I nomi dei manichini Stage sono alias: “Subject 1” scritto in Stage non assegna automaticamente il Subject 1 nel Compiler.

Stage deve esportare un ZIP con manifest e file coerenti. Sono ammessi Video dell'azione completa, immagine iniziale, immagine finale, coppia iniziale/finale e combinazione completa. Le immagini con manichini sono guide di composizione; diventano veri frame anchor solo con ruolo, estremo e workflow espliciti.

## Finestra di importazione

1. Premi **Importa da Stage**, accanto ai comandi della richiesta, e scegli lo ZIP. Puoi caricarlo anche dal PC collegato al Compiler sul Mac: il file viene trasferito dal browser.
2. Controlla video, immagini, tempi, testi originali e pose dichiarate. Scegli le guide da importare, i loro nomi e gli slot. Gli slot occupati nella bozza salvata rimangono riservati anche se hai rimosso localmente un riferimento senza salvarlo.
3. Associa ogni figura a un Subject attivo del cut. Due figure distinte richiedono due Subject distinti. Non vengono creati Subject fittizi o rinumerati quelli esistenti. Un'associazione precedente può essere proposta soltanto per la stessa provenienza e la stessa identità del Subject.
4. Per gli oggetti di scena chiarisci il rapporto con l'ambiente: elemento aggiuntivo, elemento già presente oppure assenza di riferimenti separati dell'ambiente. Nel secondo caso identifica l'elemento in inglese. Le precisazioni su oggetti aggiuntivi o già presenti sono mostrate nel testo finale, accanto al testo originale conservato integralmente.
5. Se importi un Video `full_action`, scegli esplicitamente di adottarne la durata oppure mantieni una durata già coerente. Le sole immagini non impostano la durata del cut. Non vengono applicati loop, tagli o retiming automatici.
6. Premi **Verifica importazione**. Controlla il riepilogo delle aggiunte/sostituzioni e l'eventuale variazione di durata. Puoi espandere i testi Prima/Dopo quando sostituisci una guida.
7. Premi **Applica importazione**. Solo questo comando salva la bozza, includendo i campi locali correnti. Richiesta, dialoghi e regia sono conservati; il testo manuale resta separato. Non è necessario salvare la bozza prima di aprire l'anteprima.

**Annulla** scarta l'anteprima senza salvare il cut. Se la bozza cambia mentre il popup è aperto, l'applicazione viene rifiutata: riapri la finestra sullo stato corrente. Una risposta persa durante Applica può essere ritentata con lo stesso comando, senza duplicare l'importazione.

## Importare solo la descrizione

Se il pacchetto contiene la descrizione autonoma v1, puoi attivare **Importa solo descrizione della scena e dell’azione**. Il flag parte spento a ogni nuovo caricamento. Non vengono aggiunte immagini, Video o slot H3: i Subject e gli oggetti sono risolti nel testo della richiesta. Il Compiler tratta quel testo come istruzioni della scena, senza dipendere dai media Stage. Le guide già presenti non vengono disattivate automaticamente.

Puoi escludere tutte le istruzioni camera Stage per usare la tua + Regia. Si rimuove la sezione completa; azioni e tempi restano nella descrizione. Sono richieste soltanto le associazioni delle figure rimaste. L’anteprima affianca richiesta attuale e proposta modificabile; cambiare associazioni o filtro camera rigenera la proposta. Le precisazioni sugli oggetti già presenti nell’ambiente e le integrazioni delle informazioni mancanti sono incluse nel riepilogo finale.

Scegli esplicitamente **Inserisci al cursore**, **Aggiungi in fondo** o **Sostituisci la richiesta**. L’inserimento usa la posizione del cursore all’apertura della finestra, senza cancellare la selezione. La sostituzione completa richiede una conferma e viene bloccata in presenza di dialoghi o blocchi Regia/Shot. Il prompt manuale di uscita resta separato. L’adozione della durata Stage è facoltativa ed esplicita.

Stage dichiara completezza e limitazioni. Quelle non bloccanti sono mostrate; per quelle bloccanti delle sezioni conservate devi scrivere in inglese l’informazione mancante, che entra nella proposta. Una spunta generica non basta. Il Compiler controlla struttura, limiti e riferimenti, senza certificare il significato delle integrazioni. Le limitazioni della camera esclusa non impediscono di importare il resto.

**Verifica importazione** mostra la richiesta completa Prima/Dopo; solo **Applica importazione** salva. La provenienza conserva fonte, modifiche e associazioni, senza inviarle al modello. La reimportazione dello stesso export richiede la scelta esplicita di sostituire la precedente importazione, senza duplicare il tratto di testo. Passare fra media e descrizione richiede conferma dopo il confronto. La sostituzione del solo tratto precedentemente importato è possibile se è ancora individuabile in modo univoco. Se è stato modificato, occorrono confronto e sostituzione esplicita, senza sovrascrivere altri testi implicitamente.

La descrizione richiede JSON fino a 256 KiB, 512 parti e 10.000 caratteri composti, ricontrollati dopo mapping, modifiche e integrazioni. Formati incompatibili e parti sconosciute disabilitano la modalità testuale con un messaggio; l’importazione media resta disponibile se valida. I pacchetti privi di media non sono ancora supportati.

## Attivazione delle guide

I file importati sono conservati sul computer che ospita il Compiler, ma questo non significa che siano già collegati a H3. Le guide arrivano **inattive**, con descrizione e collegamento da confermare.

In **Immagini** e **Video** controlla descrizioni, associazioni e slot; conferma i collegamenti del workflow effettivo e attiva le guide che vuoi usare. Un avviso vicino alla richiesta ricorda questo passaggio finché restano guide Stage da verificare. Poi compila esplicitamente il prompt.

Una guida Video camera e un movimento di + Regia sono sorgenti alternative: anche “Camera fissa” è una scelta di movimento. Nessuna regia esistente viene cancellata per risolvere un conflitto. I frame anchor con raccordo seamless mantengono la conferma di compatibilità separata.

Se cambi in seguito la durata del cut, una guida Stage attiva `full_action` ancora collegata allo stesso Video deve continuare a coprirla, entro un fotogramma. Il Compiler segnala il conflitto anziché ritimare la guida.

## Nuove esportazioni della stessa ripresa

- Stesso `export_id` e stesso contenuto: la finestra segnala la precedente importazione e permette di reimportare selezionando **Sostituisci le guide precedentemente importate da questa ripresa**. Puoi così ripristinare un Video o un’immagine rimossi dal cut, oppure sovrascrivere le guide selezionate. Quelle non selezionate restano conservate. Una diversa compressione del contenitore ZIP, a manifest e asset identici, segue la stessa procedura.
- Stesso `export_id` con contenuto diverso: pacchetto rifiutato; Stage deve riesportare con un nuovo ID.
- Nuovo `export_id`, stessa provenienza progetto/ripresa: confronto e conferma esplicita della sostituzione delle guide selezionate. Quelle non selezionate restano conservate.

Le modifiche manuali alle guide selezionate richiedono anche **Autorizzo anche
la sostituzione delle modifiche manuali…**. Il riepilogo Prima/Dopo mostra nome,
slot, ruolo, descrizione, associazioni dei Subject, props/sfondo e testo guida.
Il ripristino di un’immagine confronta anche l’eventuale voce ancora presente
nella libreria condivisa: le sue correzioni richiedono la stessa conferma.
Le guide importate tornano inattive e da confermare; richiesta, + Regia, prompt
compilati e versioni storiche non vengono sostituiti dall’importazione dei media.
- Modifiche manuali a testi, mapping, nomi, slot o file delle guide: richiedono una conferma ulteriore dopo il confronto. Modifiche intervenute in altri cut richiedono prima il riallineamento dalla libreria.

Le vecchie versioni automatiche/manuali e i loro snapshot restano invariati. La ricevuta di provenienza, gli hash e le associazioni per identità sono conservati nel nuovo input e negli snapshot successivi; non vengono inviati al modello come narrazione.

## Limiti e verifiche

L'anteprima controlla percorsi, inventario, byte, SHA-256, JSON, ruoli, riferimenti, dimensioni reali, fps, frame e durate. Non esegue il progetto Stage allegato, script, GLB o URL del pacchetto. Gli allegati ausiliari restano nello staging temporaneo e non diventano automaticamente riferimenti H3.

Contenitore: massimo 1 GiB compresso e 1 GiB estratto, 64 file e manifest da 1 MiB. Si applicano anche i limiti correnti dei singoli media e dei campi guida; la verifica Video è limitata a 30 secondi per file, 240 fps e 3.600 frame. Sono disponibili al massimo quattro anteprime contemporanee, valide un'ora. Alla chiusura del servizio le anteprime vengono eliminate. Un cut può conservare fino a 128 ricevute Stage, senza rimozione automatica delle precedenti.

Una Picture priva di TXT dedicato può usare un testo deterministico costruito soltanto dai suoi metadati inglesi dichiarati, visibile nell'anteprima. Non vengono inventate pose né analizzate immagini per completare informazioni mancanti.

Questi controlli non certificano la correttezza semantica dei testi o l'esecuzione di H3. La presenza dichiarata da Stage riguarda la geometria del riferimento e non prova l'assenza di occlusioni. La verifica di un pacchetto concreto non certifica tutti i casi dell'esportatore.

Prove locali: pacchetto reale **1B** su archivio sintetico separato, flusso browser anteprima → associazioni → riepilogo → applicazione e riconoscimento del duplicato; test automatici per concorrenza, rollback, reimportazione, slot, durate e conservazione dei testi. Nessun cut reale, modello o generazione H3 utilizzato nel collaudo.

Per ruoli e limiti: [associazione delle guide](GUIDE-MAPPING-IT.md).

## Guide compatte e props nello sfondo

Nelle nuove compilazioni, le guide Stage riconosciute usano una formulazione compatta: la scena definitiva è già presente all’apertura e le figure ricevono l’aspetto dei Subject dalla loro prima comparsa. Restano inquadratura, posa, note personalizzate e, nei Video, tempi e traiettorie. Il testo originale è conservato; i prompt e gli snapshot già salvati non cambiano. La trasformazione è limitata alle formule standard riconosciute e verificate tramite la ricevuta d’importazione. Un testo sorgente modificato o non riconosciuto conserva il percorso verbatim.

Per le immagini, il testo segue cinque passaggi: Subject e ambiente già presenti all’apertura, mapping della composizione, inquadratura e posa, azione, esclusioni finali nello stesso Shot. Il mapping usa il Subject Ambiente soltanto quando è effettivamente collegato all’immagine scelta; altrimenti mantiene la Picture. Le formule standard della posa vengono rese più brevi conservando angoli, appoggi e posizione delle braccia. Una frase iniziale equivalente sulla posizione seduta può essere unita alla posa della guida, preservando la naturalezza richiesta; azioni temporizzate, dettagli diversi e note libere rimangono integri. I vincoli aggiuntivi possono rendere il risultato più lungo dell’esempio minimo.

La guida di una singola immagine non impone una camera fissa per tutto il cut. Le scelte di **+ Regia** restano esplicite; camera vuota non significa statica. I movimenti e gli arresti dichiarati in una guida Video attiva restano invece istruzioni della guida stessa. I veri frame anchor mantengono il proprio comportamento, senza essere convertiti in previsualizzazioni.

Un prop come divano, tavolo o lampada non richiede un Subject dedicato. Nell’importazione scegli **È già presente nell’ambiente** e la relativa **Immagine di sfondo del prop**, con ruolo Ambiente. Una precisazione inglese è facoltativa quando scegli l’immagine; è necessaria quando usi la sola identificazione testuale. Il Compiler indica l’oggetto già presente, senza aggiungerne un duplicato e senza imporre le misure del blocco Stage al mobile dello sfondo. Un prop dichiarato aggiuntivo conserva invece le misure esplicitamente esportate.

Per una guida già importata, apri **Props e sfondo…** in Immagini o Video. Le scelte si applicano alla bozza solo con **Applica modifiche**, poi **Salva bozza**. Annulla non modifica la guida. Il collegamento usa l’identità dell’immagine: un cambio di slot viene risolto nel nuovo prompt; un’immagine esclusa, assente o senza conferme viene segnalata. Lo sfondo può essere usato direttamente senza creare un Subject per il prop. Le generazioni H3 restano una verifica esterna: i test automatici non certificano la resa visiva.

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
# Gruppi di oggetti Stage — aggiornamento locale successivo alla 1.6.0

Un gruppo nominato esportato con `stage.object_structure` versione 1 viene
importato come un solo prop, con l’ingombro complessivo dichiarato da Stage.
I pezzi del gruppo restano metadati della ricevuta: non diventano Subject,
nuove immagini o props autonomi. ID, misure e trasformazioni dei membri sono
conservati anche nella modalità sola descrizione e nella reimportazione.
L’importazione verifica quantità unitaria, identità non duplicate, dimensioni
positive e convenzioni delle trasformazioni; una struttura non valida blocca
il pacchetto prima di modificare la bozza.

Le formule note «The gray blocks represent a sofa» e «The simple 3D blocks
represent a sofa» sono compatibili con la resa compatta: più blocchi indicano
un solo mobile. La scelta «Già presente nello sfondo» continua a riferirsi al
mobile della Picture Ambiente, senza aggiungerne un duplicato o imporre le
misure del proxy. Guide modificate o senza provenienza conservano il percorso
verbatim. I vecchi pacchetti restano supportati senza nuovi campi obbligatori.

Le copie senza nome e i gruppi anonimi presenti solo nel Video non vengono
inventariati dal Compiler. Non è previsto il conteggio degli oggetti ripetuti.
La struttura del gruppo descrive l’istante dichiarato da Stage, non certifica
animazione o contatti. La mappa semantica è un’integrazione separata.

## Luce Stage come metadato opzionale

L’estensione `stage.light` versione 1 viene verificata e conservata nella
ricevuta dei nuovi import, anche nella modalità sola descrizione e nella
reimportazione. L’assenza del campo non crea una luce predefinita e non modifica
le ricevute precedenti. Angoli, vettore verso la sorgente, convenzioni degli
assi e provenienza devono essere coerenti; le coordinate dei tre punti
dell’ombra devono essere UV normalizzate. Una dichiarazione non valida blocca
il pacchetto prima di modificare la bozza, senza correggere numeri in silenzio.

I metadati luce non vengono inseriti nel contesto del modello o nel prompt:
non cambiano l’illuminazione della Picture Ambiente, la richiesta o + Regia.
La provenienza `photo_shadow` descrive quanto dichiarato da Stage, non una
verifica indipendente dell’immagine. Il Compiler non ricalcola la luce dalla
foto né dai punti dell’ombra. Nessuna inferenza viene eseguita per importarli.

## Gruppi con membri in movimento

Se Stage dichiara `parts_move_during_shot`, le misure e le trasformazioni del
gruppo descrivono soltanto l’apertura. L’avviso non bloccante compare subito
nell’anteprima e nel riepilogo anche importando solo media, senza preparare la
richiesta. Viene conservato nella ricevuta; per i media resta visibile nei
controlli della guida dopo la riapertura. La sola descrizione conserva l’avviso
nella propria ricevuta senza aggiungerlo come un’azione nella richiesta.

La limitazione `group_part_moves` deve corrispondere al gruppo dichiarato e
alla sua sezione di composizione. Se la descrizione opzionale è assente o non
valida, il flag strutturato del gruppo mantiene un avviso di cautela nel
percorso media. Non serve confermare una nuova casella per un limite non
bloccante. Il gruppo resta un solo prop, senza dedurre azioni del personaggio
o animazioni testuali dei suoi pezzi.

Per un prop aggiuntivo, le misure di una guida riconosciuta e verificata sono
esplicitate come riferite al tempo zero. Un mobile già nella Picture Ambiente
mantiene la precedente gestione delle dimensioni. Le note manuali, le guide
modificate e le versioni storiche non vengono riscritte. Le reimportazioni
parziali conservano gli avvisi delle guide non sostituite.

## Mappa semantica opzionale

Un pacchetto può dichiarare `stage.semantic_map` versione 1: il Compiler
verifica hash delle due fonti, identità dei fatti, tempi e selettori contigui
su righe UTF-8 e parti intere della descrizione. La mappa serve soltanto a
evitare ripetizioni nelle nuove compilazioni; non viene inviata al modello.

Per usarla importa **media e richiesta di base insieme**, includendo la camera,
con descrizione `complete` o `approximate` priva di limitazioni bloccanti.
Conserva invariata la base e verifica/attiva la guida
Video pertinente. Il programma può omettere dalla sua copia di lavoro soltanto
righe guida i cui fatti siano tutti coperti dalle frasi conservate nella base.
Le frasi cambiate dalle normali trasformazioni di pose o misure non forniscono
questa copertura. Temi, proprietà e riferimenti spaziali sconosciuti, oltre a
`unmodeled` / `unmodeled_content`, rimangono protetti.

Base modificata o arricchita, camera esclusa, mapping o media cambiati,
provenienza insufficiente e importazione dei soli media non attivano questa
ottimizzazione. Restano la priorità della richiesta corrente e il precedente
comportamento conservativo. Le note manuali aggiunte alla guida sono conservate;
la modifica della fonte originale ne impedisce l’uso. Una mappa assente non è
un errore; una mappa opzionale invalida o di versione sconosciuta produce un
avviso e non impedisce di importare media validi. I checksum errati degli asset
continuano invece a bloccare il pacchetto.

Non occorre modificare gli import precedenti: mantengono le proprie ricevute e
versioni. Per provare la nuova ottimizzazione su un vecchio cut, reimporta
esplicitamente il pacchetto con mappa preparando anche la base con camera,
verifica il piano di sostituzione e genera una nuova compilazione. Nessuna
riscrittura automatica dello storico. La copertura delle fonti non certifica
la fedeltà della traduzione o la precisione di tempi e geometrie in H3.

Le descrizioni `approximate` mantengono la classificazione e tutti gli avvisi
originali di Stage. I segmenti relativi a ingressi dipendenti dalla camera o
rapporti spaziali incerti non offrono copertura; i fatti espliciti indipendenti
possono offrirla. Una limitazione sconosciuta protegge le frasi della sezione
e delle figure/oggetti pertinenti; senza un’identità distinguibile il controllo
resta conservativo. Un solo fatto protetto conserva l’intera riga guida. Le
riprese `incomplete` restano escluse dalla nuova selezione, anche se integrate.

Gli avvisi non bloccanti sono conservati nelle nuove ricevute e nei binding
delle singole guide, mostrati anche nel percorso solo media e dopo la
riapertura dei controlli della guida. Le reimportazioni parziali mantengono
gli avvisi delle guide non sostituite. Gli avvisi non diventano azioni o testo
da tradurre nel prompt. Per i vecchi import `approximate` senza mappa registrata
serve una reimportazione esplicita di media e base con camera; la nuova
compilazione non ricostruisce da sola i metadati mancanti.
