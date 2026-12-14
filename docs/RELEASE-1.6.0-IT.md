# MiniMax H3 Compiler Lite 1.6.0

14 dicembre 2026 · release stabile.
MIT — Copyright (c) 2026 aledige

## Novità rispetto alla 1.5.0

- **Importa da Stage**: ZIP e checksum verificati, anteprima dei media, associazioni esplicite a Subject e ambiente, applicazione protetta alla bozza e reimportazione con confronto. Guide inizialmente inattive; nessuna analisi o compilazione automatica.
- **Richiesta da Stage**: importazione della sola descrizione oppure preparazione della base insieme ai media. Testo modificabile, inserimento al cursore e sostituzione protetta del precedente passaggio importato. Scelta facoltativa, spenta per default, per includere anche le istruzioni camera.
- **Guide e ambiente**: descrizioni compatte, oggetti già presenti collegabili alla Picture Ambiente e scelta esplicita se adattare la disposizione Stage. Le modifiche alla richiesta prevalgono sulla vecchia base; nessuna deduzione automatica delle azioni umane dalla sola geometria.
- **Timeline**: con base completa e camera importate, invariate e con provenienza verificata, le clausole temporizzate riconosciute già presenti non vengono ripetute nella guida. Dettagli diversi, istruzioni sconosciute e note manuali si conservano.
- **Regia e compilazione**: segmenti narrativi più vincolati, camera formulata con le sole scelte esplicite, token guida coerenti, diagnostica persistente e scelta esplicita sull'uso dei Video.
- **Gestione**: eliminazione definitiva protetta dal cestino della libreria, riavvio controllato dall'interfaccia, correzioni LAN e rotazione facoltativa dei backup con checkpoint e tre copie verificate.

## Uso, compatibilità e limiti

[Guida rapida](GUIDA-1.6.0-IT.md) · [Importazione Stage](IMPORTAZIONE-STAGE-IT.md) · [Aggiornamenti](AGGIORNAMENTI-IT.md).

Windows 11 x64 e Mac Apple Silicon, Python 3.12 nativo con pip; Windows richiede anche il launcher py. Estrarre lo ZIP della propria piattaforma in una nuova cartella locale e avviare Avvia.cmd o Avvia.command. Il primo avvio richiede Internet per le dipendenze. Ollama con modelli installati oppure OpenAI con chiave API sono configurazioni separate; modelli, pesi e chiavi non sono inclusi. Linux escluso.

Dalla 1.5.0 usare Impostazioni → Aggiornamenti oppure seguire la procedura manuale con backup verificato. Nessuna migrazione SQLite: schema 8. Bozze, versioni, prompt manuali, snapshot e identità persistenti conservati; le nuove regole valgono per nuove operazioni.

Verifiche: 728 test Python operativi (727 superati e un test Windows saltato su Mac), 729 nella copia distribuibile (728 superati e uno saltato), 193 JavaScript in entrambe; schema, dipendenze, privacy, manifesti e checksum verificati. I due ZIP di piattaforma sono ricostruibili byte per byte dallo ZIP sorgenti.

Nuove installazioni native complete Windows/Mac della 1.6.0 non ripetute. I collaudi esterni delle guide hanno dato risultati favorevoli, ma tempi, traiettoria camera e framing restano approssimati: non è garantita la ricostruzione esatta della scena. Le guide non sostituiscono le istruzioni esplicite sulle azioni. Nessuna calibrazione automatica foto/Stage, nessun controllo della forza guida nel workflow esterno e nessuna generazione H3 integrata. Bridge ComfyUI e nuova UI Shot/timing rinviati.

SHA256SUMS.txt copre tutti gli allegati tranne se stesso; VERIFICA.json, SOURCE-MANIFEST.json, PACCHETTI.json e UPDATE-MANIFEST.json descrivono verifiche, sorgenti e aggiornamento. Cronologia privata, dati, credenziali e report operativi esclusi. Le release precedenti restano invariate.
