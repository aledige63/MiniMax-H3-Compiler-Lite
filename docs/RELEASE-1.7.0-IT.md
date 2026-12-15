# MiniMax H3 Compiler Lite 1.7.0

15 dicembre 2026 · release stabile minor.
MIT — Copyright (c) 2026 aledige

## Novità rispetto alla 1.6.0

- **Allineamento a Stage 0.11.0:** importazione dei gruppi nominati come un solo oggetto finale, associazioni esplicite ai props dell’ambiente e gestione delle dichiarazioni plurali. Geometrie anonime e copie non diventano automaticamente nuovi oggetti nominati.
- **Gruppi con membri in movimento:** validazione delle limitazioni e avvisi persistenti. Le misure dei props aggiuntivi interessati si riferiscono all’apertura; il movimento delle parti non diventa un’azione umana dedotta dalla geometria.
- **Luce Stage:** validazione e conservazione dei metadati opzionali di luce con convenzioni esplicite. Questi metadati non aggiungono automaticamente istruzioni di illuminazione al prompt.
- **Mappa dei fatti:** fonti, hash, intervalli UTF-8 e parti della descrizione verificati. Con media e base con camera importati insieme e invariati, il Compiler può omettere righe guida interamente coperte dai fatti della descrizione conservata.
- **Descrizioni approximate:** usati soltanto i segmenti verificati; ingressi e relazioni incerti, contenuti non modellati e fatti non supportati restano protetti. Avvisi Stage conservati nelle ricevute e mostrati anche riaprendo la guida; reimportazioni parziali mantengono gli avvisi di ciascuna guida.
- Fonti originali, note manuali, priorità della richiesta editata e versioni storiche conservate. Nessuna nuova inferenza all’importazione, nessuna migrazione SQLite.

## Uso, compatibilità e limiti

[Guida rapida](GUIDA-1.7.0-IT.md) · [Importazione Stage](IMPORTAZIONE-STAGE-IT.md) · [Aggiornamenti](AGGIORNAMENTI-IT.md) · [Stage 0.11.0](https://github.com/aledige63/Stage/releases/tag/v0.11.0).

Release minor compatibile con la 1.6.0: SQLite schema 8 e protocollo aggiornamenti 1 invariati. Windows 11 x64 e Mac Apple Silicon richiedono Python 3.12 nativo con pip; Windows richiede anche il launcher py. Estrarre il pacchetto della piattaforma in una nuova cartella locale e avviare Avvia.cmd o Avvia.command. Il primo avvio richiede Internet per le dipendenze. Ollama con modelli installati oppure OpenAI con chiave API sono configurazioni separate; modelli, pesi e chiavi non sono inclusi. Linux escluso.

Dalla 1.5.0 usare Impostazioni → Aggiornamenti oppure seguire la procedura manuale con backup verificato. Bozze, media, prompt manuali, versioni e snapshot restano conservati. I vecchi import senza mappa registrata richiedono reimportazione esplicita di media e base con camera per usare la nuova selezione; nessuna ricostruzione silenziosa della provenienza.

Gruppi, luce e mappa sono estensioni opzionali del pacchetto. Mappa assente o non supportata: comportamento conservativo; mappa opzionale invalida: avviso senza bloccare media validi. Checksum errati degli asset continuano a rifiutare il pacchetto. Descrizioni incomplete restano escluse dalla nuova selezione anche se integrate. La classificazione approximate e le limitazioni di Stage non vengono cancellate o promosse a complete.

Verifiche automatiche: 767 Python operativi (766 passati, un caso Windows saltato su Mac), 768 nella copia distribuibile (767 passati, uno saltato) e 204 JavaScript. Schema, dipendenze, privacy, manifesti e ricostruzione degli ZIP verificati; i percorsi importazione dei pacchetti di prova sono stati esercitati su archivi temporanei. Un test reale esterno ha confermato l’applicazione della mappa anche con descrizione approximate, con risultato complessivamente positivo.

Nuove installazioni native complete Windows/Mac non ripetute per questa release. Tempi, framing e traiettorie H3 restano approssimati: la copertura dei fatti non certifica la traduzione LLM o la riproduzione geometrica esatta. La nuova selezione non garantisce un prompt sempre più corto. Photo match e modellazione appartengono a Stage; nessuna calibrazione fotografica automatica nel Compiler, regolazione numerica della forza guida o generazione H3 integrata.

SHA256SUMS.txt copre tutti gli allegati tranne se stesso; VERIFICA.json, SOURCE-MANIFEST.json, PACCHETTI.json e UPDATE-MANIFEST.json registrano verifiche e metadati. Dati, credenziali, modelli, cronologia privata e report operativi esclusi. Le release precedenti restano invariate.
