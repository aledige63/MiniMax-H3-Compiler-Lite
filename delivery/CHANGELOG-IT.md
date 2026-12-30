# Registro delle modifiche

## 1.8.0 — 30 dicembre 2026

- **+ Regia** permette di salvare un’inquadratura nel progetto e scegliere la vista laterale o di tre quarti. Il Compiler applica direttamente inquadratura, angolazione, movimento e soggetto selezionati nei blocchi.
- **+ Shot** inserisce uno stacco al cursore. Scegli tempo e inquadratura, poi prosegui nella richiesta principale con azioni, riferimenti e dialoghi.
- **+ Tempo** indica quando comincia un’azione senza stacco. Per esempio, inserisci il marcatore a 3,5 secondi e scrivi subito dopo l’azione. Il Compiler controlla ordine, durata e confini degli Shot.
- La descrizione dettagliata comincia con `[Shot 1] From the first frame,` e la regia effettiva o il primo contenuto della scena. Restano i tempi degli stacchi successivi.
- Ridotte le ripetizioni delle istruzioni di camera e dei parametri vocali. Le indicazioni aggiuntive distinte restano nella descrizione.

[Release 1.8.0](docs/RELEASE-1.8.0-IT.md)


## 1.7.0 — 15 dicembre 2026

- **Allineamento a Stage 0.11.0:** importazione dei gruppi nominati come un solo oggetto finale, associazioni esplicite ai props dell’ambiente e gestione delle dichiarazioni plurali. Geometrie anonime e copie non diventano automaticamente nuovi oggetti nominati.
- **Gruppi con membri in movimento:** validazione delle limitazioni e avvisi persistenti. Le misure dei props aggiuntivi interessati si riferiscono all’apertura; il movimento delle parti non diventa un’azione umana dedotta dalla geometria.
- **Luce Stage:** validazione e conservazione dei metadati opzionali di luce con convenzioni esplicite. Questi metadati non aggiungono automaticamente istruzioni di illuminazione al prompt.
- **Mappa dei fatti:** fonti, hash, intervalli UTF-8 e parti della descrizione verificati. Con media e base con camera importati insieme e invariati, il Compiler può omettere righe guida interamente coperte dai fatti della descrizione conservata.
- **Descrizioni approximate:** usati soltanto i segmenti verificati; ingressi e relazioni incerti, contenuti non modellati e fatti non supportati restano protetti. Avvisi Stage conservati nelle ricevute e mostrati anche riaprendo la guida; reimportazioni parziali mantengono gli avvisi di ciascuna guida.
- Fonti originali, note manuali, priorità della richiesta editata e versioni storiche conservate. Nessuna nuova inferenza all’importazione, nessuna migrazione SQLite.

[Release 1.7.0](docs/RELEASE-1.7.0-IT.md)


## 1.6.0 — 14 dicembre 2026

- **Importa da Stage**: ZIP e checksum verificati, anteprima dei media, associazioni esplicite a Subject e ambiente, applicazione protetta alla bozza e reimportazione con confronto. Guide inizialmente inattive; nessuna analisi o compilazione automatica.
- **Richiesta da Stage**: importazione della sola descrizione oppure preparazione della base insieme ai media. Testo modificabile, inserimento al cursore e sostituzione protetta del precedente passaggio importato. Scelta facoltativa, spenta per default, per includere anche le istruzioni camera.
- **Guide e ambiente**: descrizioni compatte, oggetti già presenti collegabili alla Picture Ambiente e scelta esplicita se adattare la disposizione Stage. Le modifiche alla richiesta prevalgono sulla vecchia base; nessuna deduzione automatica delle azioni umane dalla sola geometria.
- **Timeline**: con base completa e camera importate, invariate e con provenienza verificata, le clausole temporizzate riconosciute già presenti non vengono ripetute nella guida. Dettagli diversi, istruzioni sconosciute e note manuali si conservano.
- **Regia e compilazione**: segmenti narrativi più vincolati, camera formulata con le sole scelte esplicite, token guida coerenti, diagnostica persistente e scelta esplicita sull'uso dei Video.
- **Gestione**: eliminazione definitiva protetta dal cestino della libreria, riavvio controllato dall'interfaccia, correzioni LAN e rotazione facoltativa dei backup con checkpoint e tre copie verificate.

[Release 1.6.0](docs/RELEASE-1.6.0-IT.md)


## 1.5.0 — 2 dicembre 2026, preparata e non pubblicata

- Aggiornamenti assistiti da Impostazioni: verifica, backup, prova su copia dati, riavvio e recupero; pacchetto Mac dedicato oltre a Windows.


- Popup + Regia con blocchi blu al cursore, tempi assoluti/relativi e note
  tradotte nella stessa chiamata; omissioni segnalate.
- Schede Ripresa, Ottica e resa, Fuoco con controlli condizionali, profondità
  di campo, bersagli indipendenti e transizione di fuoco una sola volta.
- Arricchisci richiesta con quattro livelli, Alto più sviluppato e Massimo
  creativo integrato; originali protetti, aggiunte modificabili, Applica/Scarta.
  Corretto il falso blocco delle menzioni del corpo; contrasti/dubbi segnalati.
- Più spazio per le risposte testuali lunghe e diagnostica distinta dei limiti.
  Indicazioni interpretative delle battute e precisione dei gesti preservate.
- Riuso libreria compatibile con modifiche non salvate agli slot.
- Nomi obbligatori e univoci per immagini/Subject, anche nelle rinomine;
  duplicati preesistenti conservati.
- Abbigliamento multivista con originale completo, descrizione unica e Usa/Scarta.
- Guide IT/EN, istruzioni di aggiornamento e collaudo Windows aggiornate.

531 test Python eseguiti (530 superati, uno saltato su Mac), 146 JavaScript
superati. Collaudo nativo Windows del nuovo ZIP e resa H3 esterna da verificare.
Nessuna migrazione SQLite; prompt, snapshot, versioni e media preservati.

## 1.1.1 — 28 novembre 2026

- Prompt guida: limite interno aumentato da 2.500 a 10.000 caratteri per usare
  direttamente l’output Stage; contatore live e diagnostica che identificano
  il campo e il limite. Nessun troncamento o modifica automatica del testo.
  Con guide attive complessivamente oltre 2.500 caratteri, il contesto richiesto
  a Ollama passa da 8.192 a 16.384 token; budget di risposta invariato.
- Corretto il falso rifiuto di ambienti e sfondi con una guida movimento attiva.
  Il summary può riassumere fedelmente l’apertura; il controllo strutturale
  delle seconde aperture riguarda solo azioni dirette sui Subject mappati.
- Conservate aggiunte ambientali testuali o da Picture/Subject, guida originale,
  prompt storici e singola chiamata senza retry o riscritture automatiche.

## 1.1.0 — 26 novembre 2026

- Aggiunta l’analisi delle schede con più viste dello stesso oggetto.
- Mapping espliciti di aspetto/movimento e sostituzione sul posto dei proxy Video.
- Apertura dichiarata nella guida autorevole; seconde aperture riconosciute rifiutate.
- Documentato l’uso dell’**output di Stage dalla versione 0.9.0**: MP4 e
  `_compiler.txt`, con mapping e inserimento manuali nel campo guida.
  Non è incluso un importatore automatico MP4/TXT/JSON.
- Prerequisiti Ollama/OpenAI espliciti nelle guide di avvio IT/EN.
- Conservati prompt, manuali, snapshot, media e release precedenti.

Vedere [note di rilascio](docs/RELEASE-1.1.0-IT.md), [uso Stage](docs/STAGE-IT.md)
e [English changelog](CHANGELOG.md).

## 1.0.0 — 22 novembre 2026

Prima release stabile numerata: Scarta persistente, descrizioni character sheet
unificate, un solo Analizza e descrizioni condivise nelle bozze compatibili della scena.
