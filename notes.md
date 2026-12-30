## Italiano

## Novità rispetto alla 1.7.0

- **+ Regia** permette di salvare un’inquadratura nel progetto e scegliere la vista laterale o di tre quarti. Il Compiler applica direttamente inquadratura, angolazione, movimento e soggetto selezionati nei blocchi.
- **+ Shot** inserisce uno stacco al cursore. Scegli tempo e inquadratura, poi prosegui nella richiesta principale con azioni, riferimenti e dialoghi.
- **+ Tempo** indica quando comincia un’azione senza stacco. Per esempio, inserisci il marcatore a 3,5 secondi e scrivi subito dopo l’azione. Il Compiler controlla ordine, durata e confini degli Shot.
- La descrizione dettagliata comincia con `[Shot 1] From the first frame,` e la regia effettiva o il primo contenuto della scena. Restano i tempi degli stacchi successivi.
- Ridotte le ripetizioni delle istruzioni di camera e dei parametri vocali. Le indicazioni aggiuntive distinte restano nella descrizione.

## Compatibilità e verifica

[Guida rapida](https://github.com/aledige63/MiniMax-H3-Compiler-Lite/blob/v1.8.0/docs/GUIDA-1.8.0-IT.md) · [Aggiornamenti](https://github.com/aledige63/MiniMax-H3-Compiler-Lite/blob/v1.8.0/docs/AGGIORNAMENTI-IT.md) · [Stage](https://github.com/aledige63/MiniMax-H3-Compiler-Lite/blob/v1.8.0/docs/IMPORTAZIONE-STAGE-IT.md)

Windows 11 x64 e Mac Apple Silicon richiedono Python 3.12 nativo con pip. Su Windows serve anche il launcher py. Estrarre lo ZIP della piattaforma in una nuova cartella locale e avviare Avvia.cmd o Avvia.command. Per le dipendenze serve Internet al primo avvio. Configurare separatamente Ollama con modelli locali o OpenAI con chiave API.

Dalla 1.5.0 usare Impostazioni → Aggiornamenti oppure la procedura manuale con backup verificato. Schema SQLite 8 e protocollo aggiornamenti 1 invariati. Le versioni salvate restano intatte. Ricompilare per usare il nuovo formato.

La generazione H3 è esterna. Tempi e inquadrature nel video possono differire dal prompt. Il filtro conserva le formulazioni che non riconosce con certezza. Installazioni native complete Windows e Mac non ripetute per questa release. Verifiche e impronte degli allegati in VERIFICA.json e SHA256SUMS.txt.

## English

## Changes since 1.7.0

- **+ Direction** lets you save a shot in the project and choose a side or three-quarter view. The renderer applies the framing, angle, movement and subject selected in direction blocks directly.
- **+ Shot** inserts a cut at the cursor. Choose its time and framing, then continue writing actions, references and dialogue in the main request.
- **+ Time** marks the start of an action within a shot. For example, insert a marker at 3.5 seconds and write the action immediately after it. The compiler checks order, duration and shot boundaries.
- The detailed description starts with `[Shot 1] From the first frame,` followed by the actual camera direction or the opening content. Later cuts keep their timestamps.
- Reduced repeated camera instructions and voice settings while preserving distinct additional directions.

## Compatibility and verification

[Quick guide](https://github.com/aledige63/MiniMax-H3-Compiler-Lite/blob/v1.8.0/docs/GUIDA-1.8.0-EN.md) · [Updates](https://github.com/aledige63/MiniMax-H3-Compiler-Lite/blob/v1.8.0/docs/AGGIORNAMENTI-EN.md) · [Stage](https://github.com/aledige63/MiniMax-H3-Compiler-Lite/blob/v1.8.0/docs/IMPORTAZIONE-STAGE-EN.md)

Windows 11 x64 and Apple Silicon Macs require native Python 3.12 with pip. Windows also needs the py launcher. Extract the platform ZIP to a new local folder and run Avvia.cmd or Avvia.command. The first launch needs Internet access for dependencies. Configure Ollama with local models or OpenAI with an API key separately.

From 1.5.0 onward use Settings → Updates or the manual procedure with a verified backup. SQLite schema 8 and update protocol 1 are unchanged. Saved versions remain intact. Recompile to use the new format.

H3 generation is external. Video timing and framing may differ from the prompt. The filter keeps wording it cannot reliably identify as redundant. Full fresh native Windows and Mac installs were not repeated for this release. See VERIFICA.json and SHA256SUMS.txt for checks and digests.
