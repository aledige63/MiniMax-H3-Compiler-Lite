# Usare l’export di Stage con il Compiler

**Novità locale, 11 dicembre 2026:** il pulsante **Importa da Stage** legge i pacchetti ZIP v1 con anteprima, associazione dei Subject e riepilogo prima del salvataggio. Vedere [Importazione Stage](IMPORTAZIONE-STAGE-IT.md). Funzione in collaudo, non inclusa nella release pubblica 1.5.0; il flusso manuale sotto rimane disponibile.

Disponibile da Compiler **1.1.0** con l’output di **Stage 0.9.0** e successive
versioni che mantengono questo formato. [English](STAGE-EN.md).
Stage: https://github.com/aledige63/Stage/releases/tag/v0.9.0.

Dalla release 1.1.1: il campo guida accetta fino a
**10.000 caratteri**. È un limite interno del Compiler, non un requisito
MiniMax; schema e contatore leggono il valore dalle opzioni condivise.
La release 1.1.0 resta invariata con il precedente limite.

1. In Stage esportare l’MP4 e **Prompt per MiniMax Compiler** (`_compiler.txt`).
2. Nel Compiler definire i Subject finali e le relative Picture. Per una scheda
   multivista dell’auto scegliere il tipo **Scheda oggetto · più viste**.
3. In Video caricare l’MP4, scegliere **Guida camera + Subject** se contiene
   entrambi i movimenti e attivare **Usa questa guida nel cut**. Usare **Guida sola
   camera** quando non si devono trasferire posizioni o movimenti dei Subject.
4. Associare separatamente le figure: per esempio `the red mannequin` al
   personaggio e `the white box` all’auto. I numeri Subject e Video sono quelli
   del cut; non devono necessariamente essere 1 e 2.
5. Incollare soltanto il corpo narrativo di `_compiler.txt` in **Prompt guida ·
   inglese**, entro 10.000 caratteri dalla versione 1.1.1. Non incollare le
   sezioni dell’esempio Ref2VA.
6. Confermare descrizione, ruolo, durata, mapping e collegamento H3. Impostare
   la durata del cut coerente con la guida. Un Video guida attivo deve durare
   2–15 s; tutti i Video attivi insieme non possono superare 15 s.
7. Lasciare il movimento del menu Regia non specificato quando è guidato dal
   Video. Scrivere la richiesta narrativa e compilare. Controllare la proposta.
8. Collegare Picture e MP4 agli stessi slot nel workflow MiniMax H3 esterno e
   usare il prompt finale a sei sezioni prodotto dal Compiler.

Aspetto e identità provengono dalle Picture del Subject. Posizione, orientamento,
traiettoria e tempi provengono dal proxy dichiarato nella guida; la sagoma viene
sostituita dal Subject e non aggiunta come un oggetto separato. Le figure devono
essere distinguibili per descrizione, colore o forma.
L’ambiente può essere un Subject **Ambiente** associato a una terza Picture:
non richiede un mapping nel Video se la guida non contiene una figura dedicata.

Il testo guida rimane identico e compare una volta. Un’apertura esplicita della
guida governa presenza, posizione e tempi dei Subject mappati; il summary può
riepilogarla fedelmente e l’ambiente resta integrabile. Il controllo delle
seconde aperture riguarda le azioni dirette sui Subject mappati, senza riparazioni
o tentativi automatici. Il modello può chiedere una
scelta se la richiesta contraddice la guida. La fedeltà visiva e le traiettorie
H3 restano da controllare: il prompt non è un vincolo geometrico certificato.

Il Compiler archivia l’MP4 per la consultazione ma non lo invia al modello chat,
non avvia H3. Il pulsante Importa da Stage consente di importare il pacchetto ZIP con anteprima e associazioni esplicite, oppure la sola descrizione quando presente.
Caricare o cambiare menu non avvia inferenze. Le versioni già salvate restano
intatte; una nuova proposta richiede Compila/Ricompila.

Per guide attive che sommano oltre 2.500 caratteri il Compiler richiede a
Ollama 16.384 token di contesto invece di 8.192, senza aumentare il budget di
risposta: il testo guida viene assemblato dal programma, non rigenerato.
Capienza del modello selezionato ed eventuali limiti del workflow H3 restano
distinti dal limite di questo campo; non viene promesso un prompt illimitato.
La [guida ufficiale Ref2VA](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md)
descrive il contenuto e l’organizzazione del prompt, senza il vincolo di 2.500
caratteri adottato in precedenza dal Compiler.

Dopo aver sostituito il Video, ricontrollare il nome di ogni figura nel mapping.
Il prompt guida non rinomina automaticamente le etichette del mapping. Usare
nomi coerenti, per esempio `blue vehicle blockout`, senza cambiare il Subject finale.
