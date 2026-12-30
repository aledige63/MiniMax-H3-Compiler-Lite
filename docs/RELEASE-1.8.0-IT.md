# MiniMax H3 Compiler Lite 1.8.0

30 dicembre 2026 · release stabile minor.
MIT — Copyright (c) 2026 aledige

## Novità rispetto alla 1.7.0

- **+ Regia** permette di salvare un’inquadratura nel progetto e scegliere la vista laterale o di tre quarti. Il Compiler applica direttamente inquadratura, angolazione, movimento e soggetto selezionati nei blocchi.
- **+ Shot** inserisce uno stacco al cursore. Scegli tempo e inquadratura, poi prosegui nella richiesta principale con azioni, riferimenti e dialoghi.
- **+ Tempo** indica quando comincia un’azione senza stacco. Per esempio, inserisci il marcatore a 3,5 secondi e scrivi subito dopo l’azione. Il Compiler controlla ordine, durata e confini degli Shot.
- La descrizione dettagliata comincia con `[Shot 1] From the first frame,` e la regia effettiva o il primo contenuto della scena. Restano i tempi degli stacchi successivi.
- Ridotte le ripetizioni delle istruzioni di camera e dei parametri vocali. Le indicazioni aggiuntive distinte restano nella descrizione.

## Compatibilità e verifica

[Guida rapida](GUIDA-1.8.0-IT.md) · [Aggiornamenti](AGGIORNAMENTI-IT.md) · [Stage](IMPORTAZIONE-STAGE-IT.md)

Windows 11 x64 e Mac Apple Silicon richiedono Python 3.12 nativo con pip. Su Windows serve anche il launcher py. Estrarre lo ZIP della piattaforma in una nuova cartella locale e avviare Avvia.cmd o Avvia.command. Per le dipendenze serve Internet al primo avvio. Configurare separatamente Ollama con modelli locali o OpenAI con chiave API.

Dalla 1.5.0 usare Impostazioni → Aggiornamenti oppure la procedura manuale con backup verificato. Schema SQLite 8 e protocollo aggiornamenti 1 invariati. Le versioni salvate restano intatte. Ricompilare per usare il nuovo formato.

La generazione H3 è esterna. Tempi e inquadrature nel video possono differire dal prompt. Il filtro conserva le formulazioni che non riconosce con certezza. Installazioni native complete Windows e Mac non ripetute per questa release. Verifiche e impronte degli allegati in VERIFICA.json e SHA256SUMS.txt.
