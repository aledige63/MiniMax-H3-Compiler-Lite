# Guida rapida — MiniMax H3 Compiler Lite 1.5.0

## Avvio e configurazione

Estrarre lo ZIP Windows in una cartella locale nuova, fuori dalle cartelle
sincronizzate. Installare Python 3.12 x64 con pip e launcher py, poi avviare
Avvia.cmd. Tenere aperta la finestra del server e usare l'indirizzo mostrato.
In Impostazioni configurare Ollama locale/remoto oppure OpenAI con chiave API;
scegliere e salvare modello testo e vision, poi verificare il vision. Il programma
non include modelli, pesi o chiavi. Le chiamate OpenAI possono avere costi.
Per aggiornare e provare una copia dei dati seguire WINDOWS-CHECK-IT.txt.

## Preparare il cut

Aprire progetto, scena e cut. Le immagini sono riferimenti; i Subject sono le
identità della scena, collegate esplicitamente alle sorgenti. Aggiungere una
Picture non crea un Subject. Dare un nome a ogni nuovo riferimento; immagini e
Subject hanno registri distinti e possono condividere il nome. Per riusare lo
stesso riferimento scegliere la libreria, senza crearne un duplicato omonimo.
Controllare ruolo, descrizione, slot e associazioni; riconfermare dopo modifiche.

## Inserire la regia dove serve

Mettere il cursore nella richiesta e premere **+ Regia**. La finestra contiene:

- **Ripresa**: inquadratura, angolo, movimento, Subject e note; ampiezza/velocità
  compaiono solo per movimenti effettivi.
- **Ottica e resa**: grandangolare, normale o tele; carattere dell'ottica e resa.
  Nei controlli avanzati: focale equivalente, diaframma e riferimenti camera/obiettivo.
- **Fuoco**: profondità di campo, mantenimento su un bersaglio, piano fisso o
  cambio di fuoco con partenza/arrivo e durata oppure velocità facoltativa.

Premere Inserisci: appare un blocco blu. Cliccarlo per modificarlo o rimuoverlo.
Il blocco vale da quel punto; un nuovo movimento sostituisce il precedente,
inquadratura e angolo restano finché cambiati. **+ Shot** serve per uno stacco.
Per esempio: blocco camera fissa/mezzo primo piano, azione iniziale, testo
«Dopo due secondi», blocco pedestal up con nota che ne definisce l'arresto,
azione successiva. Il prefisso temporale va immediatamente prima del blocco.
Un limite al movimento della camera non implica un arresto del personaggio.

Il bersaglio del fuoco può essere diverso dal Subject della ripresa. Dopo un
cambio di fuoco resta a fuoco la destinazione; un movimento successivo non lo
ripete. **Non modificare** conserva il campo precedente; **Non specificare da qui**
ne termina l'indicazione senza inventare un valore sostitutivo. Un nuovo cut
non eredita automaticamente ottica e fuoco. Le note libere sono tradotte nella
stessa compilazione e inserite dal programma; controllare la fedeltà della traduzione.

## Arricchire facoltativamente

Aprire **Arricchisci richiesta**, scegliere Basso/Medio/Alto/Massimo e premere
**Genera proposta**. Confrontare con l'originale e modificare le aggiunte. Alto
sviluppa una breve progressione; Massimo propone un'idea più estesa attorno ai
passaggi originali, ispirata anche ai riferimenti. Blocchi e testo originali
restano protetti. Controllare i vincoli e gli avvisi; Applica aggiorna solo
l'editor locale, Scarta conserva la richiesta. Per confrontare i livelli usare
la stessa traccia senza applicare le proposte intermedie. Salvare/compilare dopo.

## Analizzare un capo con più viste

In Immagini caricare l'originale completo, scegliere ruolo **Abito** o **Scarpe**
e tipo **Abbigliamento · più viste**. Oggetto non abilita questa modalità.
Selezionare il livello nelle opzioni e lasciare la vista non specificata per
integrare tutte le superfici. Analizza produce una proposta unica; rivedere
piccoli dettagli, poi Usa questa descrizione e riconfermare, oppure Scarta.

## Compilare e conservare

Salvare la bozza, controllare le conferme e premere Compila. Le indicazioni
interpretative delle battute e le note di regia vengono tradotte nella stessa
chiamata; le parole dei dialoghi restano identiche. Le versioni storiche non
cambiano quando si modifica la bozza. Analisi, arricchimento e compilazione
richiedono comandi espliciti; aprire menu o salvare non avvia inferenze.
Il Compiler prepara il testo: la generazione e la verifica video H3 restano
nel workflow esterno. Atmosfera dedicata non inclusa.

Approfondimenti: [Regia](REGIA-NELLA-RICHIESTA-IT.md), [Ottica/fuoco](OTTICA-FUOCO-IT.md),
[Arricchisci](ARRICCHISCI-RICHIESTA-IT.md), [Multivista](OUTFIT-SHEET-IT.md),
[Nomi](NOMI-RIFERIMENTI-IT.md), [Libreria](LIBRERIA-SLOT-IT.md), [Stage](STAGE-IT.md).

## Aggiornamenti dall'interfaccia

La 1.5.0 aggiunge **Impostazioni → Aggiornamenti**. Ricerca esplicita, novità,
download verificato, backup automatico e prova su copia dei dati prima del
riavvio. Usare lo stesso Avvia della cartella iniziale. Disponibile nei pacchetti
Windows e Mac Apple Silicon avviati con Avvia/start.py; i checkout di sviluppo
non vengono sostituiti. [Procedura breve e recupero](AGGIORNAMENTI-IT.md).
Le release successive devono includere UPDATE-MANIFEST.json, allegato anche alla
release 1.5.0.
