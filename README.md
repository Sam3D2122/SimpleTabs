# SimpleTabs

Contenitori per il desktop con schede. I tuoi file non vengono mai spostati né cancellati:
un contenitore tiene solo dei collegamenti.

**Per usarlo** scarica `SimpleTabs_Setup.exe` dalla pagina **Releases** e aprilo.

*SimpleTabs is a light Windows desktop organizer: tabbed containers, folder views, auto-fill rules, search from anywhere,
profiles and animated RGB borders. Available in 7 languages. Download `SimpleTabs_Setup.exe` from Releases.*

## Installare e disinstallare
Apri **SimpleTabs_Setup.exe**. Chiede dove installare SimpleTabs, **se avviarlo all'accensione del PC** e se creare un'icona sul
desktop. Non servono Python né i permessi di amministratore. Per Windows 10 e 11 a 64 bit (finora provato su Windows 11).
- **Aggiornare**: apri il nuovo SimpleTabs_Setup.exe. Chiude SimpleTabs, lo aggiorna e lascia i contenitori come sono.
- **Disinstallare**: Impostazioni di Windows > App > SimpleTabs. I tuoi file non si toccano; scegli tu se togliere anche i contenitori.
- L'installer non ha una firma digitale: su un altro PC Windows può mostrare un avviso.

Per ricrearlo dopo una modifica al codice: `python crea_autonoma.py`, poi `python crea_installer.py`.

## Contenitori e schede
| Cosa vuoi fare | Come |
|---|---|
| Spostare un contenitore | trascina la barra del titolo; con più schede usa i puntini a sinistra |
| Ridimensionare | trascina un bordo o un angolo qualsiasi |
| Unire in schede | trascina un contenitore sulla barra di un altro |
| Staccare una scheda | trascinala fuori dalla barra |
| Riordinare le schede | trascinale lungo la barra |
| Cambiare scheda | click, rotellina sulla barra, Ctrl+Tab |
| Nuova scheda | + oppure Ctrl+T |
| Rinominare | doppio click sul nome oppure F2 (Esc annulla) |
| Arrotolare | freccia a destra nella barra |
| Non agganciare ai bordi | tieni premuto Maiusc mentre sposti |

## Icone
| Cosa vuoi fare | Come |
|---|---|
| Aggiungere | trascina file o cartelle, Ctrl+V, oppure tasto destro > Aggiungi |
| Creare un collegamento | doppio click su uno spazio vuoto, Ctrl+L, oppure tasto destro > Nuovo collegamento |
| Aggiungere app installate | tasto destro > Aggiungi app…, oppure App… nella finestra Nuovo collegamento |
| Cambiare icona | tasto destro sull'icona > Cambia icona…: immagine, icona di un'app, lettere o emoji |
| Salvare un sito | trascina il link dal browser, oppure copialo e premi Ctrl+V |
| Rinominare un collegamento creato qui | tasto destro sull'icona > Rinomina collegamento |
| Riordinare | trascina l'icona: una linea mostra dove finirà |
| Spostare in un altro contenitore | trascinala lì (Ctrl = copia il collegamento) o tasto destro > Sposta in |
| Cercare | inizia a scrivere; Invio apre il primo risultato, Esc chiude |
| Togliere | Canc. I collegamenti creati da SimpleTabs vengono cancellati anche dalla cartella `collegamenti`; i tuoi file no |
| Annullare | Ctrl+Z |

## Ricerca ovunque
Premi **Ctrl+Alt+F** da qualsiasi programma, scrivi qualche lettera e premi Invio. Cerca in tutti i contenitori, anche
degli altri profili, e ignora gli accenti. Ctrl+Invio mostra il file nella sua cartella, Esc chiude.
Per cambiare o disattivare la combinazione: menu dell'icona vicino all'orologio > Scorciatoie….

## Contenitori che si riempiono da soli
Tasto destro su un contenitore > **Riempi da solo…**: scegli da dove (Desktop, Download o un'altra cartella) e quali file, per
tipo o per nome. I file, anche quelli nuovi, compaiono da soli ma **restano dove sono**: sul desktop le loro icone ci sono ancora.
Uno tolto a mano non torna; uno cancellato sparisce anche dal contenitore. Se due regole vogliono lo stesso file, vince quella per nome.

## Nascondere e richiamare i contenitori
- **Doppio click su un punto vuoto del desktop**: li nasconde, un altro doppio click li rimostra. Si disattiva dal menu
  dell'icona vicino all'orologio.
- **Ctrl+Alt+D**: li porta davanti alle altre finestre. Tornano al loro posto con la stessa combinazione, con Esc o usando
  un'altra finestra. Si cambia da Scorciatoie…, nello stesso menu.

## Contenitori collegati a una cartella
Tasto destro > **Contenitore da una cartella…**, oppure tasto destro su una cartella > Mostra come contenitore.
Il contenuto si aggiorna da solo. È in sola lettura: SimpleTabs non sposta, non copia e non cancella i file.

## Profili
Ogni profilo ha i suoi contenitori (per esempio Lavoro e Gioco). Si creano e si cambiano dalla finestra di gestione, dal menu
dell'icona vicino all'orologio, oppure con **Ctrl+Alt+F1…F9**. Per spostare un contenitore: tasto destro > Sposta nel profilo.

## Gestione e aspetto
- Click sull'icona vicino all'orologio: finestra di gestione. Doppio click: mostra o nasconde tutto.
- **Aspetto…** (tasto destro su un contenitore): colore, trasparenza da 0 a 1, dimensione icone.
- **Tema…**: Neon o Classico, colori, bordi RGB, bagliore.
- **Lingua**: italiano, inglese, francese, spagnolo, russo, cinese semplificato, giapponese. Si sceglie nella finestra
  di gestione o nel menu dell'icona vicino all'orologio, e cambia subito. Al primo avvio segue la lingua di Windows.
- I bordi RGB si fermano da soli quando il contenitore è coperto da altre finestre o non tocchi il PC da 3 minuti.
  Per consumare ancora meno: **Tema…** > togli la spunta a "Bordi RGB in movimento".
- Se in Windows gli effetti di animazione sono spenti, i bordi RGB restano fermi.

## Salvataggio
Tutto si salva da solo in `%APPDATA%\SimpleTabs\layout.json` e si ricrea a ogni avvio.
In `backup` ci sono fino a 15 versioni precedenti (menu dell'icona > Ripristina da backup…).
I collegamenti creati da SimpleTabs sono file normali nella cartella `collegamenti`; le icone scelte sono copiate in `icone`.
Gli errori imprevisti finiscono in `simpletabs.log`, nella stessa cartella.

## Per chi sviluppa
- `python test_simpletabs.py` esegue i test su dati temporanei.
- Dopo una modifica, `python crea_autonoma.py` ricrea la cartella `SimpleTabs`. I dati in `%APPDATA%` non vengono toccati.
- Le traduzioni sono in `lingue.py`: una riga per testo, una colonna per lingua. I test segnalano quelle mancanti.
- `python crea_installer.py` crea `SimpleTabs_Setup.exe` con il compilatore C# già presente in Windows.
- Servono Windows 10 o 11 a 64 bit, Python 3.14 e PySide6 (`pip install pyside6`).

## Licenza
SimpleTabs è software libero con licenza [GPL v3](LICENSE), senza alcuna garanzia. L'installer include Python (licenza PSF) e
Qt/PySide6 (LGPL v3). Il codice è scritto da zero; alcuni comportamenti si ispirano ad altri programmi che organizzano il desktop.
