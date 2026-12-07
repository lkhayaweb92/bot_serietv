# 🐲 Bot SerieTV - Dragon Ball RPG & Web Panel

Un bot Telegram RPG completo basato sull'universo di **Dragon Ball** (Prima Serie, Z, GT, Super e Film) con **Pannello Web interattivo** integrato in Flask!
Combatti nei Dungeon a 3 stanze, affronta i Boss cooperativi nel gruppo Telegram (sincronizzati in tempo reale col Pannello Web), forgia e potenzia l'equipaggiamento di Goku stile Metin2, gestisci il Villaggio della tua Gilda e sblocca decine di guerrieri iconici.

---

## ✨ Novità & Caratteristiche Principali

### 🌐 Pannello Web Dragon Ball (`web_panel/`)
- **Accesso Unico PC & Mobile**: Un solo pulsante diretto dal bot (`/pannel`, `/web`, `/menu`) compatibile sia con browser PC (Chrome) che con smartphone.
- **Profilo & Statistiche Live**: Barre HP, Ki (Aura) ed EXP sincronizzate con il bot Telegram e comprensive di tutti i bonus dell'equipaggiamento.
- **Reset Personaggio (Senza Admin)**: Pulsante **🔄 Resetta PG** nel Profilo per ricominciare dal Lv. 1 (azzera statistiche, equipaggiamento, inventario e cooldown; se sei fondatore di una gilda, la scioglie o resetta distribuendo i Fagioli in banca ai Top 3 giocatori).

### 🏰 Villaggio della Gilda (Edifici Interattivi Lv. 1–5)
- **Villaggio / Piazza Centrale (`Lv. 1–5`)**: Espande la capacità della Gilda (`5 → 10 → 15 → 20 → 25` membri) e sblocca gli edifici avanzati.
- **🏝️ Kame House (`Lv. 1–5`)**: Riposo e rigenerazione automatica HP/Ki (`+2` fino a `+10` al minuto).
- **🌱 Orto Senzu / Giardino di Balzar (`Lv. 1–5`)**: Sblocca fino a 5 slot di coltivazione. Vinci semi dai Boss (`Seme di Balzar`, `Seme Senzu Puro`, `Seme Dorato`) e raccogli Fagioli Zen con timer in tempo reale.
- **⚒️ Armeria / Fucina Z (`Lv. 1–5`)**: Forgia l'equipaggiamento pesante di Goku e dei Guerrieri Z (*Stivali Pesanti di Goku*, *Polsini Pesanti del Genio*, *Maglietta Pesante di Re Kaioh*, *Gi da Combattimento Z*, *Scouter Tattico*). Più alto è il livello, maggiori sono la rarità (*Comune → Divino*) e i bonus.
- **Altri Edifici Attivi**:
  - **🔬 Laboratorio Capsule Corp**: Costruisce Radar Cerca-Sfere.
  - **🥋 Dojo Kame & Sala Gravità 100x**: Allenamento istantaneo per EXP.
  - **🍖 Mensa dei Saiyan**: Recupera `+50%` Vita e Ki.
  - **🐱 Torre di Karin** *(Villaggio Lv. 2)*, **♨️ Sorgenti Termali di Oolong** *(Villaggio Lv. 2)*, **⏳ Palazzo del Supremo / Stanza dello Spirito e del Tempo** *(Villaggio Lv. 3)*, **🔮 Nido di Shenron** *(Villaggio Lv. 4)*.
- **Gestione Gilda completa**: Banca di Gilda, Magazzino, Classifica Gilde, Rinomina, Cambio Stemma, Creazione/Unione e **🚪 Esci dalla Gilda**.

### 🛡️ Equipaggiamento & Potenziamento stile Metin2 (`+0 → +5`)
- **Scheda Visuale**: Layout a due colonne sul pannello web + scheda ASCII **Equipaggiamento** su Telegram (`/equip` o `🎒 Equip`).
- **Potenziamento `+0 → +5`**: Usa materiali droppati dai Dungeon e dai Boss (`Pelle di Saibaman`, `Frammento di Katchin`, `Scaglia di Drago`) + Fagioli Zen per potenziare i tuoi indumenti.
- **Sacrificio Oggetto Doppio (`+25%`)**: Puoi sacrificare una copia doppia dello stesso oggetto per aumentare la probabilità di riuscita fino al `100%`!

### ⚔️ Dungeon Cronologici (3 Stanze + Cooldown 24h + 59s)
- **28 Dungeon in ordine cronologico** da *Saga di Pilaf* fino a *Dragon Ball Super & Broly*:
  - **🐉 Dragon Ball (Prima Serie)**: Pilaf, 21° Tenkaichi, Red Ribbon (*Tao Pai Pai*), 22° Tenkaichi, Grande Mago Piccolo, 23° Tenkaichi.
  - **⚡ Dragon Ball Z**: Radish, I Saibamen, Nappa, Vegeta, Dodoria, Zarbon, Squadra Ginew, Freezer, Garlic Jr., Androidi & Cell, Quattro Galassie, Majin Bu.
  - **🌟 Dragon Ball GT**: Sfere dalle Stelle Nere, Baby, Super 17, Draghi Malvagi.
  - **🔥 Dragon Ball Super & Film**: Battaglia degli Dei (*Beerus*), Resurrezione di 'F', Universo 6 (*Hit*), Goku Black, Torneo del Potere (*Jiren*), Broly.
- **Sblocco Sequenziale & Boss**: Ogni Dungeon ha **3 Stanze** con timer di attacco di **59 secondi**, **cooldown di 24 ore** al completamento, e sblocca il Dungeon successivo + i personaggi della Saga e il Boss esclusivo!
- **Sync Live Gruppo ↔ Pannello**: Quando spawna un Mob o Boss nel gruppo Telegram (`ActiveRaid`), appare in tempo reale anche nell'Arena del Pannello Web (`📢 DAL GRUPPO TELEGRAM`) con card PNG generate automaticamente (`mob_images.py`) e HP sincronizzati in entrambe le direzioni.

### 🔥 Trasformazioni, Fusioni & Sfere del Drago
- **Crescita Bambino → Adulto (Lv. 20)**: Le forme Saiyan (`Kaioken`, `SSJ`, `SSJ2`, `SSJ3`, `SSJ Blue`) e le fusioni adulte richiedono lo **Stadio Adulto (Lv. 20+)**; `Ozaru` e `Gotenks` sono utilizzabili anche da Bambino.
- **Altare delle Fusioni**: Danza Metamoru (`Gotenks`, `Gogeta`) e Orecchini Potara (`Vegeth`).
- **Sfere del Drago & Desideri**: Raccolta 7 sfere **Shenron** (1 desiderio a scelta) e **Porunga** (tutti e 3 i desideri interattivi dal Pannello Web), più **Admin Tool** riservato agli admin nella tabella `Admin`.
- **Stagione (Saga Pass), Mercato Capsule & Classifica**: Pass Stagionale con riscatto premi Free/Premium dal pannello, compravendita oggetti tra giocatori (`MarketListing`), elenco Achievement e Classifica Top 10 Guerrieri.

---

## 🛠 Installazione

### Prerequisiti
* Python 3.8+
* Un Bot Token di Telegram (ottenibile da [@BotFather](https://t.me/BotFather))

### Setup
1. **Clona il repository**:
   ```bash
   git clone https://github.com/lkhayaweb92/bot_serietv.git
   cd bot_serietv
   ```

2. **Configura l'ambiente**:
   Copia `settings.py.example` in `settings.py`:
   ```bash
   # Windows
   copy settings.py.example settings.py
   # Linux / Termux / Mac
   cp settings.py.example settings.py
   ```
   Inserisci in `settings.py` il tuo **BOT_TOKEN**, gli ID dei gruppi Telegram e `WEB_BASE_URL` (es. il tuo dominio ngrok/Cloudflare HTTPS per il Pannello Web).

3. **Installa le dipendenze**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Avvia il Bot + Web Panel**:
   ```bash
   python main.py
   ```

---

## 🎮 Comandi Utili

### Giocatore
| Comando | Descrizione |
| :--- | :--- |
| `/start` | Avvia il bot, registra l'utente e mostra la tastiera principale |
| `/profilo` | Mostra statistiche, Vita/Ki, EXP, equipaggiamento e Kame House |
| `/equip` | Mostra la scheda grafica ASCII dell'equipaggiamento indossato e bonus |
| `/pannel` (o `/panel`) | Genera il link personale per aprire il Pannello Web |
| `/web` (o `/menu`) | Menu rapido inline con accesso al Pannello Web e azioni veloci |
| `/inventario` | Mostra gli oggetti posseduti e permette di usare pozioni/elisir |
| `/daily` | Riscatta la ricompensa giornaliera |
| `/pass` | Mostra stato e ricompense del Saga Pass attivo |

### Admin
| Comando | Descrizione |
| :--- | :--- |
| `/season_list` | Mostra tutte le saghe disponibili e le date di scadenza |
| `/season_set [ID] [Giorni]` | Attiva una specifica saga |
| `/spawn_boss` | Forza l'apparizione immediata di un Boss nel gruppo |
| `/set_lv [User] [Lv]` | Imposta manualmente il livello di un utente |

---

## 🛡 Struttura del Progetto
* `main.py`: Logica principale del bot Telegram, comandi, callback e job periodici (`kamehouse_regen_job`).
* `model.py`: Modelli SQLAlchemy (`Utente`, `Fazione`, `GardenSlot`, `ForgeSlot`, `UserEquipment`, `Season`, `ActiveRaid`, ecc.) con migrazioni automatiche e seed cronologico delle 22 Saghe.
* `mob_images.py`: Generatore automatico di card PNG per Mob e Boss (funziona sia su Telegram che sul Web Panel).
* `web_panel/server.py`: Server Flask con tutte le API REST del pannello web, Arena, Dungeon a 3 stanze, Armeria, Orto e sync live con il gruppo.
* `web_panel/templates/panel.html`: Interfaccia completa responsive del Pannello Web Dragon Ball.
* `saga_pass/saga_pass.py`: Gestione Saga Pass e riscatto ricompense.
* `settings.py`: (Non versionato) Token, gruppi e URL pubblico HTTPS.

---

## 🤝 Contribuire
Sentiti libero di aprire **Issues** per segnalare bug o **Pull Requests** per proporre nuove funzionalità!

## 📜 Licenza
Questo progetto è distribuito "così com'è". Divertiti!
