# Registro delle modifiche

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
