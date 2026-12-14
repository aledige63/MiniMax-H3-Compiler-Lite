# Registro delle modifiche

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
