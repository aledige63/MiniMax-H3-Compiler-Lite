# MiniMax H3 Compiler Lite 1.1.1

28 novembre 2026 · release stabile · MIT, copyright (c) 2026 aledige.

## Correzioni rispetto a 1.1.0

- Ambiente e sfondo, descritti nella richiesta o tramite Picture/Subject, possono
  integrare una guida movimento senza falsi rifiuti del summary. Il riepilogo può
  riprendere fedelmente l’apertura della guida. Il controllo strutturale sulle
  seconde aperture si limita alle azioni che nominano direttamente i Subject
  mappati; non è una verifica semantica o geometrica completa.
- Prompt guida fino a **10.000 caratteri per guida** anziché 2.500. È un limite
  interno del Compiler, non attribuito a MiniMax. Contatore live Unicode, avviso
  durante le modifiche e diagnostica IT/EN che identifica campo e limite.
- Con guide attive oltre 2.500 caratteri totali, il client testo richiede a
  Ollama 16.384 token di contesto anziché 8.192. Budget risposta invariato;
  testo guida originale assemblato dal programma, una sola volta.

## Stage dalla v. 0.9.0

Usare manualmente MP4 e **Prompt per MiniMax Compiler** (`_compiler.txt`).
Caricare il Video, scegliere il ruolo, associare ogni figura al Subject finale
con il nome effettivo del proxy (per esempio `blue vehicle blockout`) e incollare
il corpo narrativo nel campo guida. Cambiare il file o il testo non rinomina
automaticamente i mapping: ricontrollarli e confermarli prima di compilare.
L’ambiente può provenire da un Subject Ambiente collegato a una Picture distinta.
Guida: [STAGE-IT](STAGE-IT.md). Nessun importatore congiunto MP4/TXT/JSON o
esecuzione H3 inclusi. La prova esterna con un blockout di veicolo riconoscibile
ha dato un buon risultato; non garantisce fedeltà universale delle traiettorie.

## Conservazione e verifiche

Nessuna migrazione SQLite. Prompt, versioni manuali, snapshot e media già salvati
restano intatti. Le correzioni si applicano a nuove compilazioni. Vecchi tag,
release e ZIP conservati; cronologia privata separata.

Verifiche runtime: 443 test Python (uno saltato su Mac), 116 JavaScript, schema,
dipendenze e integrità dopo riavvio Mac. La copia pubblica aggiunge un controllo
indipendente del confezionamento. Test con risposte simulate, incluse guide da
2.512 e 10.000 caratteri: nessuna inferenza reale avviata per il rilascio.
Una nuova installazione nativa Windows dello ZIP non è stata ripetuta.

## Installazione e aggiornamento

Windows 11 x64, Python **3.12 x64** con pip e launcher `py`: estrarre lo ZIP in
una cartella locale nuova e avviare `Avvia.cmd`. Salvare gli edit, fermare il
vecchio server e creare un backup verificato prima dell’aggiornamento. Conservare
lo stesso archivio dati o percorso `--data-dir`; non sovrascrivere il vecchio
codice. Mac Apple Silicon: sorgenti e Python 3.12, nessun nuovo ZIP Mac.
Occorre Ollama locale/remoto con modelli installati oppure una chiave API OpenAI;
configurare testo e vision. Python, Ollama, modelli e chiavi non sono inclusi.
Linux escluso. Verificare i download con `SHA256SUMS.txt`.
