# MiniMax H3 Compiler Lite 1.5.0

3 dicembre 2026 · release stabile.
MIT — Copyright (c) 2026 aledige.

## Novità rispetto alla 1.1.1

- **Regia al cursore**: popup + Regia e blocchi blu cliccabili nella richiesta.
  Le istruzioni continuano lo Shot; + Shot introduce gli stacchi. Tempi espliciti
  assoluti/relativi anche in lettere IT/EN. Note tradotte nella stessa chiamata
  e inserite dal programma; omissioni segnalate.
- **Tre schede nel popup**: Ripresa, Ottica e resa, Fuoco. Controlli condizionali,
  grandangolare/normale/tele, carattere e resa, focale/diaframma facoltativi,
  profondità di campo, bersagli indipendenti e cambio di fuoco. La transizione
  termina sulla destinazione senza ripartire con i movimenti successivi.
- **Arricchisci richiesta**: quattro livelli, Genera proposta e confronto con
  l'originale. Alto sviluppa una breve progressione; Massimo propone un'idea
  creativa più estesa con spunti dalle descrizioni delle immagini. Originali e
  blocchi protetti; aggiunte modificabili, Applica locale e Scarta. Corretto il
  falso blocco delle menzioni del corpo; possibili contrasti e dubbi segnalati.
- **Compilazione**: contesto Ollama richiesto di 16.384 token anche senza guide
  lunghe, risposta massima 1.200, diagnostica distinta per spazio esaurito.
  Indicazioni interpretative riportate accanto alle battute; maggiore precisione
  richiesta per gesti e punti di contatto, senza riscritture automatiche.
- **Libreria**: riuso compatibile con slot modificati ma non ancora salvati,
  conservando i campi locali. Nomi obbligatori e univoci per progetto e tipo,
  inclusi rinomine, cestino e accessi concorrenti; vecchi duplicati conservati.
- **Abbigliamento multivista**: una descrizione del capo dall'intera scheda,
  con anteprima, Usa/Scarta e cache dedicata. Usare ruolo Abito o Scarpe;
  Aspetto richiede categoria esplicita compatibile. Oggetto non abilita la modalità.

## Uso e aggiornamento

[Guida rapida 1.5.0](GUIDA-1.5.0-IT.md) ·
[Regia](REGIA-NELLA-RICHIESTA-IT.md) · [Ottica e fuoco](OTTICA-FUOCO-IT.md) ·
[Arricchisci](ARRICCHISCI-RICHIESTA-IT.md) · [Abbigliamento](OUTFIT-SHEET-IT.md).

Windows 11 x64 e Python 3.12 x64 con pip/launcher py. Estrarre lo ZIP in una
cartella locale nuova e avviare Avvia.cmd. Primo avvio con Internet per le
dipendenze. Prima dell'aggiornamento salvare gli edit, attendere la coda vuota,
fermare il server e creare un backup verificato. Provare su una copia ripristinata
seguendo WINDOWS-CHECK-IT.txt. Conservare il percorso dati o --data-dir originale.
Mac Apple Silicon: pacchetto dedicato con Python 3.12 nativo. Linux escluso.

Per le funzioni AI occorre Ollama locale/remoto con modelli installati oppure
OpenAI con chiave API; configurare testo e vision. Eventuali costi OpenAI sono
separati. Python, modelli e chiavi non sono inclusi né scaricati automaticamente.
Stage dalla 0.9.0 resta utilizzabile manualmente con MP4 e _compiler.txt.

## Verifiche e limiti

Runtime: 557 test Python eseguiti (556 superati, un test Windows saltato su Mac),
146 JavaScript superati, schema e dipendenze verificati. Le prove precedenti su
archivi temporanei coprono popup, editor, applicazione/scarto, mobile/inglese,
compilazioni testuali e analisi. Il controllo del pacchetto e dei sorgenti è
registrato in VERIFICA.json insieme ai checksum SHA256SUMS.txt.
La copia distribuibile ha superato 558 test Python (557 superati, uno saltato)
e 146 JavaScript, incluso il controllo della ricetta autonoma.
Nuove installazioni native complete Windows/Mac della 1.5.0 restano da collaudare.

Le indicazioni ottiche sono descrizioni visive, non una simulazione fisica.
La resa dei video H3 va verificata nel workflow esterno. Arricchimento e analisi
possono omettere dettagli o proporre frasi inesatte: rivedere sempre l'anteprima.
Il controllo della posa usa lo stesso modello generatore, non una verifica
semantica indipendente. Atmosfera dedicata, importatore Stage automatico ed
esecuzione H3 non inclusi.

Nessuna migrazione SQLite: schema 8. Versioni, prompt manuali, snapshot, file e
identità persistenti conservati. Le nuove regole valgono per nuove operazioni.
Vecchi tag e ZIP invariati; cronologia privata esclusa dai sorgenti distribuibili.
Release 1.5.0 pubblicata su GitHub; i pacchetti precedenti restano conservati.

## Aggiornamenti dall'interfaccia

La 1.5.0 aggiunge **Impostazioni → Aggiornamenti**. Ricerca esplicita, novità,
download verificato, backup automatico e prova su copia dei dati prima del
riavvio. Usare lo stesso Avvia della cartella iniziale. Disponibile nei pacchetti
Windows e Mac Apple Silicon avviati con Avvia/start.py; i checkout di sviluppo
non vengono sostituiti. [Procedura breve e recupero](AGGIORNAMENTI-IT.md).
Le release successive devono includere UPDATE-MANIFEST.json, allegato anche alla
release 1.5.0.
