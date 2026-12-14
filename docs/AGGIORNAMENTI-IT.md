# Aggiornamenti assistiti — 1.5.0

## Riavvia Compiler dalle Impostazioni

In **Impostazioni → Accesso**, vicino agli indirizzi LAN, **Riavvia Compiler**
apre una conferma. Funziona anche dal PC collegato al Mac, secondo la stessa
protezione con password dell'applicazione. Il riavvio interrompe temporaneamente
tutti i browser collegati: salvare anche il lavoro negli altri browser.

La pagina corrente salva la bozza e il testo manuale prima di inviare il comando.
Errori di salvataggio o modifiche non salvate a connessioni, modelli e accesso
bloccano l'operazione. Compilazioni, analisi, arricchimenti, ASR, verifiche e
aggiornamenti devono essere terminati; il server ricontrolla la coda e sospende
nuove scritture prima di chiudersi ordinatamente.

La pagina attende una nuova istanza del Compiler e si ricarica al ritorno del
collegamento. Se la risposta al comando va persa, non viene inviato un secondo
riavvio. Dopo circa un minuto compaiono **Riprova collegamento** e **Chiudi**:
non inviano altri riavvii. Il riavvio riguarda il Compiler, conserva archivio e
impostazioni e non scarica versioni o modelli. Non riavvia il computer né Ollama.

Supportato dagli avvii Avvia/start.py e scripts.serve, incluso il servizio Mac
che usa scripts.serve. Con un avvio personalizzato privo della gestione del
riavvio, il pulsante resta disabilitato con una spiegazione. Lasciare aperto Avvia
se usato. Il normale arresto da terminale o del servizio continua ad arrestarlo.

Se l'IP cambia, usare preferibilmente il nome del computer, ad esempio
`http://compiler-host.local:8767/`, oppure l'IP attuale mostrato sul
Mac. Il controllo degli host riconosce anche l'IP effettivo della connessione LAN,
senza accettare host estranei o fidarsi degli header inoltrati. Gli indirizzi
LAN sono riletti quando si consulta lo stato dell'accesso dal browser locale.
Una scheda già aperta sul vecchio IP richiede il nuovo collegamento.


## La procedura ordinaria

1. Aprire il Compiler sul computer che lo ospita, poi **Impostazioni → Aggiornamenti**.
2. Premere **Cerca aggiornamenti**. Se c'è una nuova release stabile, leggere le novità.
3. Premere **Aggiorna alla versione…** e confermare. Salvare prima anche il lavoro
   aperto negli altri browser. La pagina corrente salva bozza e testo manuale;
   se il salvataggio non riesce, l'aggiornamento non parte.
4. Lasciare aperte la pagina e la finestra di Avvia. Il Compiler scarica e verifica
   il pacchetto, prepara le dipendenze, crea e verifica un backup, prova l'avvio
   su una copia dei dati e passa alla nuova versione. La pagina si ricollega.

Continuare a usare **lo stesso Avvia.cmd o Avvia.command della cartella iniziale**.
Quella cartella conserva l'avvio, le versioni e lo stato dell'aggiornamento:
non eliminarla né spostarne singole sottocartelle. I backup sono conservati in
una cartella affiancata, con suffisso `-backups`. Non occorrono copie manuali,
comandi di backup o selezioni dell'archivio a ogni aggiornamento.

## Windows e Mac

Il percorso nell'interfaccia è identico su Windows 11 x64 e Mac Apple Silicon.
Per la prima installazione estrarre il pacchetto corretto in una cartella locale
scrivibile, fuori da cartelle sincronizzate; installare Python 3.12 nativo e
avviare Avvia.cmd (Windows) o Avvia.command (Mac). L'avvio guidato conserva il
percorso dati e l'eventuale porta/LAN scelti. Le dipendenze possono richiedere
Internet; modelli, pesi AI e chiavi non vengono scaricati dall'aggiornatore.

Da un browser collegato via LAN si può vedere lo stato, ma controllo e installazione
si avviano dal browser locale del computer che ospita il servizio. Non occorre
aggiornare ogni PC che usa soltanto il browser.

## Se qualcosa interrompe l'aggiornamento

Un download o una preparazione non riusciti lasciano disponibile il programma
attuale. Se la nuova versione non supera l'avvio, vengono riaperti codice e dati
precedenti. Se si chiude Avvia o manca corrente durante il passaggio, riaprire
lo stesso Avvia: il registro della procedura permette il recupero del passaggio
non completato. Lasciare terminare le operazioni; non rinominare o cancellare
cartelle durante la procedura.

La pagina può perdere il collegamento mentre il server si riavvia: è previsto.
Se resta in attesa, controllare che Avvia sia ancora aperto e usare **Riprova
collegamento**. Questo pulsante cerca il server e non installa una seconda volta.
Dopo un aggiornamento già completato non viene ripristinata automaticamente una
vecchia copia dei dati: il nuovo lavoro deve restare conservato. Codice precedente,
backup e dati della prova fallita vengono mantenuti, senza pulizia automatica.

## Condizioni e limiti

- Compilazioni, analisi, ASR e prove devono essere terminate; se ci sono lavori
  attivi, l'aggiornamento viene rifiutato senza annullarli.
- Dopo la conferma le scritture vengono sospese fino al completamento o al
  recupero. Nessuna inferenza viene eseguita per verificare l'avvio.
- Solo release stabili del repository ufficiale, senza anteprime o downgrade.
  Manifesto e pacchetto devono corrispondere ai digest SHA256 pubblicati da GitHub;
  i singoli file vengono verificati prima di estrarre il programma.
- Questa prima procedura accetta il protocollo aggiornamenti 1 e SQLite schema 8.
  Una futura release che richieda un'altra procedura viene segnalata e non installata.
- Avvii diretti tramite scripts.serve, servizi personalizzati e checkout Git non
  vengono sostituiti dall'interfaccia: per la distribuzione usare Avvia/start.py.
  L'installazione di sviluppo resta separata dai pacchetti degli utenti.

La 1.5.0 introduce l'aggiornatore per le release successive. Il collaudo usa una
release futura simulata; non occorre pubblicarla per provarlo. La nuova release
va pubblicata con UPDATE-MANIFEST.json e ZIP per entrambe le piattaforme.
[Note di rilascio](RELEASE-1.6.0-IT.md). Pacchetti e guide sono disponibili nella release GitHub 1.6.0.

Prima di aggiornare, salvare o annullare eventuali modifiche a connessioni, modelli,
chiave API e accesso: non vengono applicate automaticamente. Il programma
blocca l’aggiornamento finché questi campi restano modificati.

Il supporto ASR opzionale già installato viene predisposto anche nell’ambiente
della nuova versione. L’installazione delle librerie non scarica i pesi del
modello e non avvia trascrizioni; configurazione e percorsi restano conservati.
