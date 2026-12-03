# Ottica, resa e fuoco in + Regia — 1.5.0

Atmosfera ancora rinviata.

## Uso

**+ Regia** conserva un solo popup e un solo blocco blu nella richiesta.
Le tre schede sono **Ripresa**, **Ottica e resa**, **Fuoco**; il popup ricorda
l'ultima scheda usata nella pagina. Un clic sul blocco riapre le scelte salvate.
Annulla non modifica la bozza. I controlli condizionali compaiono solo quando
servono; note e opzioni avanzate rimangono richiudibili.

- Ripresa conserva inquadratura, angolazione, movimento e Subject. Ampiezza e
  velocità compaiono per i movimenti, non per la camera fissa.
- Ottica offre grandangolare, normale e teleobiettivo; carattere neutro,
  vintage morbido o anamorfico; resa digitale pulita, cinematografica morbida
  o pellicola con grana fine. Le opzioni avanzate aggiungono focale iniziale
  equivalente 35 mm, diaframma facoltativo e nome camera/obiettivo di riferimento.
- Fuoco offre profondità di campo ampia, media, ridotta o molto ridotta.
  Può mantenere un soggetto a fuoco, bloccare un piano alla profondità iniziale
  di un bersaglio oppure eseguire un cambio di fuoco.

Il bersaglio del fuoco è indipendente dal soggetto dell'inquadratura. Volto e
occhi si selezionano soltanto per i Personaggi; per oggetti e ambienti si usa
l'intero Subject o il dettaglio descritto nelle note/richiesta. Le note libere
continuano a essere tradotte nella stessa chiamata e inserite dal programma.

Il cambio di fuoco richiede partenza e arrivo distinti (anche due dettagli
diversi dello stesso Subject). Si può specificare durata oppure velocità,
oppure lasciare la transizione come nella richiesta. Al termine mantiene a
fuoco la destinazione. Un successivo pedestal, pan o altro movimento non
riavvia il cambio di fuoco. La camera può restare fissa durante la transizione.
Soltanto **+ Shot** introduce uno stacco.

**Non modificare** conserva l'indicazione precedente. **Non specificare da qui**
termina soltanto la precedente indicazione di quel campo, senza scegliere un
nuovo valore automatico. Le scelte persistono nel cut finché non vengono
cambiate; un nuovo cut conserva i default esistenti, senza eredità automatica
di ottica o fuoco. La focale è iniziale: uno zoom esplicito può poi cambiarla.

## Controlli e compatibilità

`CameraDirection.optics` e `.focus` sono campi additivi. Oggetti vuoti/default
sono omessi dalla serializzazione per non cambiare gli hash storici. Nessuna
migrazione SQLite. Le nuove versioni conservano le scelte nei propri snapshot;
le modifiche successive della bozza non riscrivono le versioni conservate.

Le scelte standard sono inserite in inglese dal renderer nel punto del blocco,
senza parafrasi del modello né chiamate aggiuntive. I prefissi temporali prima
dei blocchi mantengono il percorso già collaudato. Le istruzioni specificano
persistenza e termine del cambio di fuoco senza ripeterlo nei blocchi successivi.

Bersagli rimossi/esclusi, volto/occhi su Subject non Personaggio, transizioni
incomplete/identiche, durata e velocità simultanee, focale incompatibile con la
categoria e nomi con tag/sezioni vengono segnalati. I limiti numerici interni
sono focale equivalente 8–600 mm, diaframma f/0.7–f/64 e transizione >0–15 s;
il menu propone un sottoinsieme. Sono limiti del Compiler, non parametri H3
certificati. Un termine sicuramente oltre la durata dichiarata viene rifiutato
prima dell'inferenza; se supera la stima del modello, la proposta viene conservata
ma non è confermabile. Non si deduce la durata delle azioni per calcolare tempi.

La rinumerazione della scena aggiorna i bersagli della bozza; il clipboard
blocca il trasferimento di bersagli fra scene con identità differenti.
I preset condivisi possono conservare ottica e profondità di campo, ma i
bersagli di fuoco locali si scelgono nel blocco del cut. Le vecchie regie
generali e i vecchi preset restano leggibili e utilizzabili.

La resa numerica o di un modello di camera/obiettivo è una descrizione visiva,
non una simulazione fisica. La corrispondenza del video H3 va verificata nel
workflow esterno. Non sono implementati generazione H3, atmosfera o analisi
semantica dei video. Nessun salvataggio, cambio scheda o riapertura chiama modelli.
