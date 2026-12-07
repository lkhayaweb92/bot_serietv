from telebot import types
from settings import *
from sqlalchemy         import create_engine
from model import Livello, Utente, Database, Collezionabili, Fazione, UserEquipment, use_dragon_balls_logic, Season, SeasonTier, UserSeasonProgress, BossTemplate, ActiveRaid, RaidParticipant, Dungeon, ActiveDungeon, DungeonParticipant, spawn_random_seasonal_boss, boss_auto_attack_job, check_raid_start_job, DailyShop, AchievementCategory, Achievement, UserAchievement, UserCharacter, MarketListing, Transformation, UserTransformation
from saga_pass.saga_pass import SagaPassHandler
from channel_downloader.channel_downloader import ChannelDownloader
import Points
from telebot import util
from web_panel import start_web_server_thread, generate_panel_token
import settings
import schedule,time,threading
import datetime
import random
import re

@bot.message_handler(content_types=['left_chat_member'])
def esciDalGruppo(message):
    chatid = message.left_chat_member.id
    try:
        username = message.left_chat_member.username
        name = message.left_chat_member.first_name
        label = f"@{username}" if username else name
        
        Database().delete_user_complete(chatid)
        bot.send_message(CANALE_LOG, f"L'utente {label} ({chatid}) è uscito dal gruppo. Tutti i suoi dati (punti, premium, inventario) sono stati eliminati definitivamente.")
    except Exception as e:
        print('Errore ',str(e))

def compact_db_job():
    # 1. Season Lifecycle Check (Daily)
    try:
        check_season_expiry()
    except Exception as e:
        print(f"Season Cycle Error: {e}")

    # 2. Database Compaction (Monthly - 1st day)
    if datetime.date.today().day != 1:
        return

    try:
        count = Database().compact_user_ids()
        bot.send_message(CANALE_LOG, f"AUTO-CLEAN: Database compattato con successo. {count} utenti ri-indicizzati.")
    except Exception as e:
        try: bot.send_message(CANALE_LOG, f"AUTO-CLEAN ERROR: {str(e)}")
        except: pass

@bot.message_handler(content_types=['new_chat_members'])
def newmember(message):
    punti = Points.Points()
    punti.welcome(message)

@bot.message_handler(commands=['start'])
def start(message):
    punti_check = Points.Points().checkBeforeAll(message)
    if punti_check[0] is None:
        return
    
    Points.Points().welcome(message)
    # The start menu will be shown by handle_all_commands
    # but we can explicitly show it for start too
    bot.reply_to(message, "Cosa vuoi fare?", reply_markup=Database().startMarkup(punti_check[0]))
    handle_all_messages(message)

class BotCommands:
    def __init__(self, message, bot, user_id=None):
        self.bot = bot
        self.message = message
        # ... comandi mappings cut for brevity in thought but should be included in actual replacement ...
        # (I will include the full dicts to avoid breaking things)
        self.comandi_privati = {
            "👾 Scegli il personaggio": self.handle_choose_character_v2,
            "🏆 Obiettivi Saga": self.handle_saga,
            "📖 Saga Pass": self.handle_pass,
            "👤 Profilo PG": self.handle_info,
            "🎒 Inventario": self.handle_inventario,
            "🛒 Negozio": self.handle_negozio_pozioni,
            "🧪 Pozione Rigenerante": self.handle_buy_potion,
            "🧪 Pozione Aura": self.handle_buy_potion,
            "📟 Radar Cercasfere": self.handle_buy_radar,
            "🔋 Cariche Radar": self.handle_buy_radar,
            "📊 ALLOCAZIONE STATISTICHE": self.handle_stats_menu,
            "🐢 Kame House": self.handle_kamehouse,
            "Indietro": self.handle_back,
            "🏪 Mercato": self.handle_mercato,
            "🧪 Generatore di Onde Blutz": self.handle_buy_blutz,
        }

        self.comandi_admin = {
            "addLivello": self.handle_add_livello,
            "+": self.handle_plus_minus,
            "-": self.handle_plus_minus,
            "restore": self.handle_restore,
            "backup": self.handle_backup,
            "extra": self.handle_backup_all,
            "checkPremium":self.handle_checkScadenzaPremiumToAll,
            "broadcast": self.handle_broadcast,
            "compatta": self.handle_compatta,
            "spawn_boss": self.handle_spawn_boss,
            "season_start": self.handle_season_start,
            "season_addtier": self.handle_season_addtier,
            "set_boss_img": self.handle_set_boss_img,
            "add_boss": self.handle_add_boss,
            "add_saga_boss": self.handle_add_saga_boss,
            "add_mob": self.handle_add_mob,
            "add_mob_adv": self.handle_add_mob_adv,
            "edit_boss": self.handle_edit_boss,
            "set_boss_flag": self.handle_set_boss_flag,
            "set_lv": self.handle_set_lv,
            "season_list": self.handle_season_list,
            "season_set": self.handle_season_set,
            "spawn_random": self.handle_spawn_random,
            "boss_list": self.handle_boss_list,
            "kill_raid": self.handle_kill_raid,
            "set_boss_img": self.handle_set_boss_img,
            "set_dungeon_img": self.handle_set_dungeon_img,
            "set_adult_img": self.handle_set_adult_img,
            "set_img": self.handle_set_img,
            "set_image": self.handle_set_img,
            "set_pg_img": self.handle_set_pg_img,
            "end_faction_season": self.handle_end_faction_season,
        }
        self.comandi_generici = {
            "/profilo": self.handle_info,
            "!profilo": self.handle_info,
            "!dona": self.handle_dona,
            "/dona": self.handle_dona,
            "/me": self.handle_me,
            "!status": self.handle_status,
            "!stats": self.handle_status,
            "!livell": self.handle_livell,
            "!inventario": self.handle_inventario,
            "/inventario": self.handle_inventario,
            "!equip": self.handle_equip,
            "/equip": self.handle_equip,
            "!negozio_pozioni": self.handle_negozio_pozioni,
            "/negozio_pozioni": self.handle_negozio_pozioni,
            "!pass": self.handle_pass,
            "/pass": self.handle_pass,
            "!saga": self.handle_saga,
            "/saga": self.handle_saga,
            "/cresci": self.handle_cresci,
            "/evoca": self.handle_evoca,
            "/scambia_sfera": self.handle_scambia_sfera,
            "/mercato": self.handle_mercato,
            "!mercato": self.handle_mercato,
            "/dungeon": self.handle_dungeon,
            "!dungeon": self.handle_dungeon,
            "🏰 dungeon": self.handle_dungeon,
            "/spawn_dungeon": self.handle_spawn_dungeon,
            "/kill_dungeon": self.handle_kill_dungeon,
            "/crea_luna": self.handle_crea_luna,
            "!crea_luna": self.handle_crea_luna,
            "/distruggi_luna": self.handle_distruggi_luna,
            "!distruggi_luna": self.handle_distruggi_luna,
            "/daily": self.handle_daily,
            "!daily": self.handle_daily,
            "🎁 premio giornaliero": self.handle_daily,
            "/fazioni": self.handle_fazioni,
            "!fazioni": self.handle_fazioni,
            "/fazione": self.handle_fazione,
            "!fazione": self.handle_fazione,
            "🚩 Fazione": self.handle_fazione,
            "/classifica_fazioni": self.handle_classifica_fazioni,
            "!classifica_fazioni": self.handle_classifica_fazioni,
            "/crea_fazione": self.handle_crea_fazione,
            "/abbandona_fazione": self.handle_abbandona_fazione,
            "/kick_fazione": self.handle_kick_fazione,
            "/set_img_fazione": self.handle_set_img_fazione,
            "/desc_fazione": self.handle_desc_fazione,
            "/impostazioni_fazione": self.handle_impostazioni_fazione,
            "/set_fazione_livello": self.handle_set_fazione_livello,
            "/pannel": self.handle_web_panel_notice,
            "!pannel": self.handle_web_panel_notice,
            "/panel": self.handle_web_panel_notice,
            "!panel": self.handle_web_panel_notice,
            "/web": self.handle_web_menu,
            "!web": self.handle_web_menu,
            "🌐 pannello web": self.handle_web_panel_notice,
        }
        
        self.target_id = message.chat.id
        
        if user_id:
            self.chatid = user_id
        else:
            try:
                self.chatid = message.from_user.id
            except Exception as e:
                self.chatid = message.chat.id
    
    def handle_private_command(self):
        msg_text = (self.message.text or self.message.caption or "").lower()
        for command, handler in self.comandi_privati.items():
            if msg_text.startswith(command.lower()):
                handler()
                break

    def handle_admin_command(self):
        msg_text = (self.message.text or self.message.caption or "").lower()
        for command, handler in self.comandi_admin.items():
            cmd_lower = command.lower()
            if msg_text.startswith(cmd_lower) or msg_text.startswith("/" + cmd_lower) or msg_text.startswith("!" + cmd_lower):
                handler()
                break

    def handle_generic_command(self):
        msg_text = (self.message.text or self.message.caption or "").lower()
        for command, handler in self.comandi_generici.items():
            cmd_lower = command.lower()
            if msg_text.startswith(cmd_lower) or msg_text.startswith("/" + cmd_lower) or msg_text.startswith("!" + cmd_lower):
                handler()
                break

    def _get_potion_price(self, size, level):
        """Calculates scaling price: Price = Base + (Level * Factor)"""
        scaling = {
            "Piccola": {"base": 30, "factor": 5},
            "Media":   {"base": 60, "factor": 10},
            "Grande":  {"base": 150, "factor": 25},
            "Enorme":  {"base": 300, "factor": 50},
        }
        config = scaling.get(size, {"base": 100, "factor": 10}) # Fallback
        return config["base"] + (level * config["factor"])

    def handle_negozio_pozioni(self):
        utente = Utente().getUtente(self.chatid)
        lv = utente.livello if utente else 1

        pozioni = [
            {"nome": "Pozione Rigenerante Piccola", "prezzo": self._get_potion_price("Piccola", lv), "effetto": "Rigenera il 25% della Vita"},
            {"nome": "Pozione Rigenerante Media", "prezzo": self._get_potion_price("Media", lv), "effetto": "Rigenera il 50% della Vita"},
            {"nome": "Pozione Rigenerante Grande", "prezzo": self._get_potion_price("Grande", lv), "effetto": "Rigenera il 75% della Vita"},
            {"nome": "Pozione Rigenerante Enorme", "prezzo": self._get_potion_price("Enorme", lv), "effetto": "Rigenera il 100% della Vita"},
            {"nome": "Pozione Aura Piccola", "prezzo": self._get_potion_price("Piccola", lv), "effetto": "Rigenera il 25% dell'Aura"},
            {"nome": "Pozione Aura Grande", "prezzo": self._get_potion_price("Grande", lv), "effetto": "Rigenera il 75% dell'Aura"},
            {"nome": "Pozione Aura Enorme", "prezzo": self._get_potion_price("Enorme", lv), "effetto": "Rigenera il 100% dell'Aura"},
        ]

        # Dynamic Radar Text
        radar = Collezionabili().getItemByUser(self.chatid, "Radar Cercasfere")
        
        # Check for Radar cooldown and stock for consistency with keyboard
        session = Database().Session()
        show_radar = True
        if utente and utente.last_radar_purchase:
            diff = datetime.datetime.now() - utente.last_radar_purchase
            if diff.total_seconds() < 24 * 3600:
                show_radar = False
                
        r_type = "Cariche Radar" if radar else "Radar Cercasfere"
        # Stock Check
        latest_r = session.query(DailyShop).filter_by(id_utente=0, tipo_pozione=r_type).order_by(DailyShop.data.desc()).first()
        if latest_r and (datetime.date.today() - latest_r.data).days < 2 and latest_r.pozioni_rimanenti <= 0:
            show_radar = False # Exhausted
            
        if show_radar:
            if radar:
                pozioni.append({"nome": "Cariche Radar", "prezzo": 1000, "effetto": "+10 Cariche (Personal 24h, Global 48h Stock)"})
            else:
                pozioni.append({"nome": "Radar Cercasfere", "prezzo": 1500, "effetto": "Ottieni il Radar (Personal 24h, Global 48h Stock)"})

        # Blutz stock check for consistency
        blutz_stock = session.query(DailyShop).filter_by(id_utente=0, data=datetime.date.today(), tipo_pozione="Generatore di Onde Blutz").first()
        if not blutz_stock or blutz_stock.pozioni_rimanenti > 0:
             pozioni.append({"nome": "Generatore di Onde Blutz", "prezzo": 1500, "effetto": "Crea una Luna Artificiale (1 ora - Global Stock)"})

        session.close()

        if not pozioni:
            msg = "🛒 **Negozio (Lv. Account " + str(lv) + ")** 🛒\n\n_Le scorte speciali sono esaurite, riprova più tardi!_"
        else:
            msg = f"🛒 **Negozio (Lv. Account {lv})** 🛒\n\n"
            for p in pozioni:
                msg += (
                    f"🧪 {p['nome']}\n"
                    f"💰 Prezzo: {p['prezzo']} fagioli\n"
                    f"✨ Effetto: {p['effetto']}\n\n"
                )

        keyboard = Database().negozioPozioniMarkup(self.chatid)

        self.bot.send_message(
            self.target_id,
            msg,
            reply_markup=keyboard,
            parse_mode='Markdown'
        )

    def handle_spawn_boss(self):
        # Format: spawn_boss [boss_id]
        args = self.message.text.split()
        boss_id = 1
        if len(args) > 1 and args[1].isdigit():
            boss_id = int(args[1])
        
        session = Database().Session()
        try:
            # Check active raid
            active_raid = session.query(ActiveRaid).filter_by(active=True, chat_id=Tecnologia_GRUPPO).first()
            if active_raid:
                session.close()
                self.bot.reply_to(self.message, "C'è già un Raid attivo!")
                return

            # Fetch Boss Template
            boss = session.get(BossTemplate, boss_id)
            if not boss:
                session.close()
                self.bot.reply_to(self.message, "Boss non trovato.")
                return

            # Create Raid
            raid = ActiveRaid(
                boss_id=boss.id,
                hp_current=boss.hp_max,
                hp_max=boss.hp_max,
                chat_id=Tecnologia_GRUPPO,
                active=True,
                last_log="🐉 Il Boss sta osservando i nemici..."
            )
            session.add(raid)
            session.flush() # Get ID

            # Prepare Message
            msg_text = f"⚠️ **BOSS RAID: {boss.nome}** ⚠️\n"
            msg_text += f"❤️ Vita: {boss.hp_max}/{boss.hp_max}\n"
            msg_text += f"⚔️ Attacco: {boss.atk}\n\n"
            msg_text += f"📜 **Ultima Azione**:\n{raid.last_log}\n\n"
            msg_text += "Preparatevi alla battaglia!"
            
            markup = types.InlineKeyboardMarkup()
            markup.row(
                types.InlineKeyboardButton("⚔️ Attacca", callback_data=f"raid_atk_{raid.id}"),
                types.InlineKeyboardButton("✨ Attacco Speciale (60 Aura)", callback_data=f"raid_spc_{raid.id}")
            )

            # Send Message (Image or Generated PNG fallback)
            sent_msg = None
            if boss.image_url:
                try:
                    sent_msg = self.bot.send_photo(Tecnologia_GRUPPO, boss.image_url, caption=msg_text, parse_mode='Markdown', reply_markup=markup)
                except Exception:
                    sent_msg = None
            if sent_msg is None:
                try:
                    import io
                    from mob_images import generate_mob_png_bytes
                    buf = io.BytesIO(generate_mob_png_bytes(boss.nome, boss.nome))
                    buf.name = "boss.png"
                    sent_msg = self.bot.send_photo(Tecnologia_GRUPPO, buf, caption=msg_text, parse_mode='Markdown', reply_markup=markup)
                except Exception:
                    sent_msg = self.bot.send_message(Tecnologia_GRUPPO, msg_text, parse_mode='Markdown', reply_markup=markup)

            # Save Message ID
            raid.message_id = sent_msg.message_id
            session.commit()
            bot.reply_to(self.message, f"✅ Boss {boss.nome} spawnato con successo nel gruppo!")

        except Exception as e:
            print(f"Error spawning boss: {e}")
            bot.reply_to(self.message, f"❌ Errore durante lo spawn: {e}")
        finally:
            session.close()

    def handle_spawn_random(self):
        # !spawn_random
        try:
            # Check active raid
            session = Database().Session()
            active_raid = session.query(ActiveRaid).filter_by(active=True, chat_id=Tecnologia_GRUPPO).first()
            session.close()

            if active_raid:
                self.bot.reply_to(self.message, "⚠️ C'è già un Raid attivo nel gruppo!")
                return

            spawn_random_seasonal_boss(only_boss=False) # Spawns a Mob
            self.bot.reply_to(self.message, "✅ Spawn casuale stagionale attivato!")
        except Exception as e:
            self.bot.reply_to(self.message, f"❌ Errore durante lo spawn casuale: {e}")

    def handle_season_start(self):
        # !season_start [numero] "[nome]" [giorni]
        # Example: !season_start 1 "Saga di Pilaf" 30
        try:
            cmd = "!season_start" if "!" in self.message.text else "/season_start"
            raw_text = self.message.text.replace(f"{cmd} ", "")
            
            # Using regex to properly catch quoted names
            import re
            match = re.search(r'(\d+)\s+"([^"]+)"(?:\s+(\d+))?', raw_text)
            
            if not match:
                bot.reply_to(self.message, f"Usa: `{cmd} [numero] \"[nome]\" [giorni_durata]`\nEsempio: `!season_start 1 \"Saga di Pilaf\" 30`", parse_mode='Markdown')
                return

            num = int(match.group(1))
            nome = match.group(2)
            days = int(match.group(3)) if match.group(3) else None

            session = Database().Session()
            # Deactivate others
            session.query(Season).update({Season.active: False})
            
            new_season = Season(
                numero=num, 
                nome=nome, 
                active=True, 
                data_inizio=datetime.date.today()
            )
            if days:
                new_season.data_fine = datetime.date.today() + datetime.timedelta(days=days)
            
            session.add(new_season)
            session.commit()
            
            msg = f"✅ **STAGIONE ATTIVATA** ✅\n\n📌 **{nome}** (Stagione {num})\n🆔 Database ID: `{new_season.id}`"
            if days:
                msg += f"\n📅 Scadenza: {new_season.data_fine} ({days} giorni)"
            
            msg += f"\n\n💡 I boss con `season_id={new_season.id}` verranno spawnati prioritariamente. Se vuoi usare i boss attuali (ID 1), assicurati di creare la Stagione con ID 1 o aggiorna i boss nel DB."
            
            bot.reply_to(self.message, msg, parse_mode='Markdown')
            session.close()
        except Exception as e:
            bot.reply_to(self.message, f"❌ Errore durante l'avvio: {e}")

    def handle_season_addtier(self):
        # /season_addtier [season_id] [lvl] [xp] [free_rew] [prem_rew]
        # Example: /season_addtier 1 1 1000 100_fagioli 1_capsula
        args = self.message.text.split()
        if len(args) < 6:
             bot.reply_to(self.message, "Usa: /season_addtier [s_id] [lvl] [xp] [free] [prem]")
             return
        
        try:
            s_id = int(args[1])
            lvl = int(args[2])
            xp = int(args[3])
            free = args[4]
            prem = args[5]

            session = Database().Session()
            tier = SeasonTier(
                season_id=s_id,
                livello=lvl,
                exp_richiesta=xp,
                ricompensa_free_tipo="GENERIC", # Simplified for now
                ricompensa_free_valore=free,
                ricompensa_premium_tipo="GENERIC",
                ricompensa_premium_valore=prem
            )
            session.add(tier)
            session.commit()
            bot.reply_to(self.message, f"✅ Livello {lvl} aggiunto alla Stagione {s_id}.")
            session.close()
        except Exception as e:
             bot.reply_to(self.message, f"❌ Errore: {e}")

    def handle_season_list(self):
        session = Database().Session()
        try:
            seasons = session.query(Season).all()
            if not seasons:
                self.bot.reply_to(self.message, "📭 Nessuna stagione configurata.")
                return

            msg = "🏆 **LISTA STAGIONI** 🏆\n\n"
            for s in seasons:
                status = "✅ ATTIVA" if s.active else "❌ Inattiva"
                msg += f"🆔 `{s.id}` | {status}\n📌 **{s.nome}** (Stagione {s.numero})\n"
                msg += f"📅 Inizio: {s.data_inizio}\n"
                if s.data_fine:
                     msg += f"🏁 Fine: {s.data_fine}\n"
                msg += "\n"

            msg += "Usa `!season_set [ID]` per attivarne una."
            self.bot.reply_to(self.message, msg, parse_mode='Markdown')
        except Exception as e:
            self.bot.reply_to(self.message, f"❌ Errore: {e}")
        finally:
            session.close()

    def handle_season_set(self):
        # !season_set [id] [days]
        try:
            parts = self.message.text.split()
            if len(parts) < 2:
                self.bot.reply_to(self.message, "Usa: `!season_set [ID] [giorni_durata]`")
                return

            target_id = int(parts[1])
            days = int(parts[2]) if len(parts) > 2 else None
            
            session = Database().Session()
            
            # 1. Deactivate all
            session.query(Season).update({Season.active: False})
            
            # 2. Activate target
            target = session.query(Season).filter_by(id=target_id).first()
            if not target:
                self.bot.reply_to(self.message, f"❌ Stagione ID {target_id} non trovata.")
                session.close()
                return

            target.active = True
            target.data_inizio = datetime.date.today()
            if days:
                target.data_fine = datetime.date.today() + datetime.timedelta(days=days)
            else:
                target.data_fine = None

            session.commit()
            
            msg = f"✅ Stagione **{target.nome}** (ID: {target_id}) attivata correttamente!"
            if days:
                msg += f"\n📅 Durata: {days} giorni (Termina il {target.data_fine})"
            
            self.bot.reply_to(self.message, msg, parse_mode='Markdown')
            session.close()
        except Exception as e:
            self.bot.reply_to(self.message, f"❌ Errore: {e}")

    def handle_set_boss_img(self):
        # Usage: Reply to an image with /set_boss_img [boss_id]
        if not self.message.reply_to_message or not self.message.reply_to_message.photo:
            bot.reply_to(self.message, "⚠️ Devi rispondere a un'immagine!")
            return

        boss_id = 1
        args = self.message.text.split()
        if len(args) > 1 and args[1].isdigit():
            boss_id = int(args[1])
            
        file_id = self.message.reply_to_message.photo[-1].file_id
        
        session = Database().Session()
        try:
            boss = session.get(BossTemplate, boss_id)
            if boss:
                boss.image_url = file_id
                session.commit()
                bot.reply_to(self.message, f"✅ Immagine del Boss {boss.nome} (ID {boss_id}) aggiornata!")
            else:
                bot.reply_to(self.message, "❌ Boss non trovato.")
        except Exception as e:
            bot.reply_to(self.message, f"❌ Errore: {e}")
        finally:
            session.close()

    def handle_set_dungeon_img(self):
        # Usage: Reply to an image with /set_dungeon_img [dungeon_id]
        if not self.message.reply_to_message or not self.message.reply_to_message.photo:
            bot.reply_to(self.message, "⚠️ Devi rispondere a un'immagine!")
            return

        dungeon_id = 1
        args = self.message.text.split()
        if len(args) > 1 and args[1].isdigit():
            dungeon_id = int(args[1])
            
        file_id = self.message.reply_to_message.photo[-1].file_id
        
        session = Database().Session()
        try:
            dungeon = session.get(Dungeon, dungeon_id)
            if dungeon:
                dungeon.image_url = file_id
                session.commit()
                bot.reply_to(self.message, f"✅ Immagine del Dungeon {dungeon.nome} (ID {dungeon_id}) aggiornata!")
            else:
                bot.reply_to(self.message, "❌ Dungeon non trovato.")
        except Exception as e:
            bot.reply_to(self.message, f"❌ Errore: {e}")
        finally:
            session.close()

    def handle_boss_list(self):
        # !boss_list
        session = Database().Session()
        try:
            active_season = session.query(Season).filter_by(active=True).first()
            if not active_season:
                self.bot.reply_to(self.message, "📭 Nessuna stagione attiva. Usa `!season_list` per attivarne una.")
                return

            # Filter by matching saga name
            bosses = session.query(BossTemplate).filter(BossTemplate.saga == active_season.nome).all()
            
            # Fallback to season_id
            if not bosses:
                bosses = session.query(BossTemplate).filter_by(season_id=active_season.id).all()
            if not bosses:
                self.bot.reply_to(self.message, f"🎴 Nessun boss trovato per la stagione {active_season.nome}.")
                return

            msg = f"👾 **BOSS DELLA STAGIONE: {active_season.nome}** 👾\n\n"
            for b in bosses:
                status_img = "🖼️" if b.image_url else "📝 (No Img)"
                msg += f"🆔 `{b.id}` | {status_img} **{b.nome}**\n"
            
            msg += "\n💡 Per impostare un'immagine, rispondi a una foto con `/set_boss_img [ID]`"
            self.bot.reply_to(self.message, msg, parse_mode='Markdown')
        except Exception as e:
            self.bot.reply_to(self.message, f"❌ Errore: {e}")
        finally:
            session.close()

    def handle_kill_raid(self):
        # !kill_raid
        session = Database().Session()
        try:
            raid = session.query(ActiveRaid).filter_by(active=True, chat_id=Tecnologia_GRUPPO).first()
            if not raid:
                self.bot.reply_to(self.message, "❌ Non c'è nessun Raid attivo nel gruppo.")
                return

            boss = session.get(BossTemplate, raid.boss_id)
            
            # 1. Kill the Boss
            raid.active = False
            raid.hp_current = 0
            
            # 2. Loot Distribution
            participants = session.query(RaidParticipant).filter_by(raid_id=raid.id).all()
            total_raid_dmg = sum(p.dmg_total for p in participants)
            
            loot_msg = f"💀 **{boss.nome} è stato ELIMINATO dall'Admin!** 💀\n\n💰 Ricompense (proporzionali ai danni fatti):\n"
            
            if total_raid_dmg > 0:
                for p in participants:
                    share = p.dmg_total / total_raid_dmg
                    xp_gain = int(boss.xp_reward_total * share)
                    pts_gain = int(boss.points_reward_total * share)
                    
                    p_user = session.query(Utente).filter_by(id_telegram=p.user_id).first()
                    if p_user:
                        p_user.exp += xp_gain
                        p_user.points += pts_gain
                        loot_msg += f"👤 {p_user.nome}: {p.dmg_total} dmg -> {xp_gain} XP, {pts_gain} {PointsName}\n"
                        
                        # Add Season EXP
                        active_season = session.query(Season).filter_by(active=True).first()
                        if active_season:
                            prog = session.query(UserSeasonProgress).filter_by(user_id=p.user_id, season_id=active_season.id).first()
                            if not prog:
                                prog = UserSeasonProgress(user_id=p.user_id, season_id=active_season.id, season_exp=0, season_level=1)
                                session.add(prog)
                                session.flush()
                            prog.season_exp += xp_gain
                
                # Loot message will be sent after the visual UI update below
                pass
            else:
                bot.send_message(raid.chat_id, f"💀 Il Boss {boss.nome} è stato rimosso dall'Admin. Nessun premio assegnato (0 danni totali).")

            # 3. Update Group UI (Delete Old, Send Brand New Final Message)
            try:
                bot.delete_message(raid.chat_id, raid.message_id)
            except: pass

            blocks = 10
            bar = "⬜️" * blocks
            msg_text = f"⚠️ **BOSS RAID: {boss.nome}** ⚠️\n"
            msg_text += f"❤️ Vita: [{bar}] 0/{raid.hp_max}\n"
            msg_text += f"\n❌ **SCONFITTO (Intervento Admin)**"
            
            try:
                if boss.image_url:
                    try:
                        bot.send_photo(raid.chat_id, boss.image_url, caption=msg_text, parse_mode='Markdown')
                    except:
                        bot.send_message(raid.chat_id, msg_text, parse_mode='Markdown')
                else:
                    bot.send_message(raid.chat_id, msg_text, parse_mode='Markdown')
            except: pass

            # 4. Send Loot Message LAST (if any)
            if total_raid_dmg > 0 and 'loot_msg' in locals():
                bot.send_message(raid.chat_id, loot_msg)

            session.commit()
            bot.reply_to(self.message, "✅ Raid terminato con successo!")

        except Exception as e:
            print(f"Error killing raid: {e}")
            self.bot.reply_to(self.message, f"❌ Errore tecnico: {e}")
        finally:
            session.close()

    def handle_kill_dungeon(self):
        user_id = self.chatid
        if not Utente().isAdmin(Utente().getUtente(user_id)):
            return

        session = Database().Session()
        try:
            active_dg = session.query(ActiveDungeon).filter_by(is_active=True).first()
            if not active_dg:
                self.bot.reply_to(self.message, "❌ Nessun Dungeon attivo da chiudere.")
                return

            active_dg.is_active = False
            session.commit()
            self.bot.reply_to(self.message, "✅ Dungeon chiuso forzatamente.")
        except Exception as e:
            print(f"Error in kill_dungeon: {e}")
            self.bot.reply_to(self.message, f"❌ Errore tecnico: {e}")
        finally:
            session.close()

    def handle_add_boss(self):
        # /add_boss [HP] [ATK] [XP] [POINTS] [NOME...]
        # Example: /add_boss 5000 150 1000 500 Cell Perfetto
        args = self.message.text.split()
        if len(args) < 6:
            bot.reply_to(self.message, "Usa: `/add_boss [HP] [ATK] [XP] [POINTS] [NOME]`", parse_mode='Markdown')
            return
        
        try:
            hp = int(args[1])
            atk = int(args[2])
            xp = int(args[3])
            points = int(args[4])
            nome = " ".join(args[5:]) # Everything else is the name
            
            session = Database().Session()
            new_boss = BossTemplate(
                nome=nome,
                hp_max=hp,
                atk=atk,
                xp_reward_total=xp,
                points_reward_total=points,
                image_url=None, # Set later with /set_boss_img
                is_boss=True
            )
            session.add(new_boss)
            session.commit()
            
            bot.reply_to(self.message, f"✅ Boss **{nome}** aggiunto con ID: **{new_boss.id}**\n\nOra rispondi a una sua foto con `/set_boss_img {new_boss.id}` per completarlo!")
            session.close()
            
        except ValueError:
            bot.reply_to(self.message, "⚠️ I primi 4 valori devono essere numeri!")
        except Exception as e:
            bot.reply_to(self.message, f"❌ Errore: {e}")

    def handle_add_saga_boss(self):
        # /add_saga_boss [LV] [SAGA] [NOME...]
        args = self.message.text.split()
        if len(args) < 4:
            bot.reply_to(self.message, "Usa: `/add_saga_boss [LV] [SAGA] [NOME]`", parse_mode='Markdown')
            return
        
        try:
            lv = int(args[1])
            saga = args[2].replace("_", " ") 
            nome = " ".join(args[3:])
            
            session = Database().Session()
            
            # Auto-detect elite from name
            is_elite = "(elite)" in nome.lower()
            
            new_boss = BossTemplate(
                nome=nome,
                saga=saga,
                livello=lv,
                is_boss=True,
                is_elite=is_elite
            )
            new_boss.calculate_and_sync_stats() # Auto calc stats
            session.add(new_boss)
            session.commit()
            
            bot.reply_to(self.message, f"✅ Boss **{nome}** (Livello {lv}) aggiunto alla saga **{saga}** con ID: **{new_boss.id}**")
            session.close()
            
        except ValueError:
            bot.reply_to(self.message, "⚠️ I primi 4 valori devono essere numeri!")
        except Exception as e:
            bot.reply_to(self.message, f"❌ Errore: {e}")

    def handle_add_mob(self):
        # /add_mob [LV] [SAGA] [NOME...]
        args = self.message.text.split()
        if len(args) < 4:
            bot.reply_to(self.message, "Usa: `/add_mob [LV] [SAGA] [NOME]`", parse_mode='Markdown')
            return
        
        try:
            lv = int(args[1])
            saga = args[2].replace("_", " ") 
            nome = " ".join(args[3:])
            
            session = Database().Session()
            
            # Auto-detect elite from name
            is_elite = "(elite)" in nome.lower()
            
            new_boss = BossTemplate(
                nome=nome,
                saga=saga,
                livello=lv,
                is_boss=False, # It's a Mob
                is_elite=is_elite
            )
            new_boss.calculate_and_sync_stats() # Auto calc stats
            session.add(new_boss)
            session.commit()
            
            bot.reply_to(self.message, f"✅ Mob **{nome}** (Livello {lv}) aggiunto alla saga **{saga}** con ID: **{new_boss.id}**")
            session.close()
        except ValueError:
             bot.reply_to(self.message, "⚠️ Il livello deve essere un numero!")
        except Exception as e:
            bot.reply_to(self.message, f"❌ Errore: {e}")

    def handle_add_mob_adv(self):
        # /add_mob_adv [LV] [HP_B] [HP_P] [ATK_B] [ATK_P] [XP_B] [XP_P] [PTS_B] [PTS_P] [SAGA] [NOME...]
        args = self.message.text.split()
        if len(args) < 12:
            bot.reply_to(self.message, "Usa: `/add_mob_adv [LV] [HP_B] [HP_P] [ATK_B] [ATK_P] [XP_B] [XP_P] [PTS_B] [PTS_P] [SAGA] [NOME]`", parse_mode='Markdown')
            return
        try:
            lv = int(args[1]); hp_b = int(args[2]); hp_p = int(args[3])
            atk_b = int(args[4]); atk_p = int(args[5])
            xp_b = int(args[6]); xp_p = int(args[7])
            pts_b = int(args[8]); pts_p = int(args[9])
            saga = args[10].replace("_", " ")
            nome = " ".join(args[11:])

            session = Database().Session()
            new_mob = BossTemplate(
                nome=nome, saga=saga, livello=lv,
                hp_base=hp_b, hp_per_lv=hp_p,
                atk_base=atk_b, atk_per_lv=atk_p,
                xp_base=xp_b, xp_per_lv=xp_p,
                points_base=pts_b, points_per_lv=pts_p,
                is_boss=False
            )
            new_mob.calculate_and_sync_stats()
            session.add(new_mob)
            session.commit()
            bot.reply_to(self.message, f"✅ Mob Avanzato **{nome}** (Livello {lv}) creato con successo!")
            session.close()
        except Exception as e:
            bot.reply_to(self.message, f"❌ Errore: {e}")

    def handle_set_boss_flag(self):
        # /set_boss_flag [ID] [1/0]
        args = self.message.text.split()
        if len(args) < 3:
            bot.reply_to(self.message, "Usa: `/set_boss_flag [ID] [1 per Boss, 0 per Mob]`")
            return
        
        try:
            b_id = int(args[1])
            val = int(args[2]) == 1
            
            session = Database().Session()
            boss = session.get(BossTemplate, b_id)
            if boss:
                boss.is_boss = val
                session.commit()
                label = "BOSS" if val else "MOB"
                bot.reply_to(self.message, f"✅ Nemico {boss.nome} (ID {b_id}) impostato come **{label}**.")
            else:
                bot.reply_to(self.message, "❌ Nemico non trovato.")
            session.close()
        except:
            bot.reply_to(self.message, "❌ Errore nei parametri.")

    def handle_set_lv(self):
        # /set_lv [ID] [LV]
        args = self.message.text.split()
        if len(args) < 3:
            bot.reply_to(self.message, "Usa: `/set_lv [ID] [Livello]`")
            return
        try:
            b_id = int(args[1])
            new_lv = int(args[2])
            session = Database().Session()
            boss = session.get(BossTemplate, b_id)
            if boss:
                boss.livello = new_lv
                boss.calculate_and_sync_stats()
                session.commit()
                bot.reply_to(self.message, f"📈 **{boss.nome}** aggiornato al Livello **{new_lv}**!\n❤️ HP: {boss.hp_max} | ⚔️ ATK: {boss.atk} | ✨ XP: {boss.xp_reward_total} | 💰 {PointsName}: {boss.points_reward_total}")
            else:
                bot.reply_to(self.message, "❌ Nemico non trovato.")
            session.close()
        except Exception as e:
            bot.reply_to(self.message, f"❌ Errore: {e}")

    def handle_edit_boss(self):
        # /edit_boss [ID] [HP] [ATK] [XP] [POINTS]
        args = self.message.text.split()
        if len(args) < 4:
            bot.reply_to(self.message, "Usa: `/edit_boss [ID] [Nuovi HP] [Nuovo ATK] [XP (opz)] [PUNTI (opz)]`", parse_mode='Markdown')
            return
        
        try:
            b_id = int(args[1])
            new_hp = int(args[2])
            new_atk = int(args[3])
            new_xp = int(args[4]) if len(args) > 4 else None
            new_pts = int(args[5]) if len(args) > 5 else None
            
            session = Database().Session()
            boss = session.get(BossTemplate, b_id)
            if boss:
                boss.hp_max = new_hp
                boss.atk = new_atk
                if new_xp is not None: boss.xp_reward_total = new_xp
                if new_pts is not None: boss.points_reward_total = new_pts
                
                session.commit()
                
                msg = f"✅ Nemico **{boss.nome}** (ID {b_id}) aggiornato!\n❤️ Nuovi HP: {new_hp}\n⚔️ Nuovo ATK: {new_atk}"
                if new_xp is not None: msg += f"\n✨ Nuovo Premio XP: {new_xp}"
                if new_pts is not None: msg += f"\n💰 Nuovo Premio {PointsName}: {new_pts}"
                
                bot.reply_to(self.message, msg, parse_mode='Markdown')
            else:
                bot.reply_to(self.message, "❌ Nemico non trovato.")
            session.close()
        except ValueError:
            bot.reply_to(self.message, "⚠️ Tutti i valori devono essere numeri!")
        except Exception as e:
            bot.reply_to(self.message, f"❌ Errore: {e}")



    def handle_buy_potion(self):
        import datetime
        
        # 0. Identify Potion
        tipo_pozione = None
        for tipo in ["Piccola", "Media", "Grande", "Enorme"]:
            if tipo in self.message.text:
                tipo_pozione = tipo
                break
        
        if not tipo_pozione:
            self.bot.reply_to(self.message, "Tipo di pozione non riconosciuto.")
            return

        utente = Utente().getUtente(self.chatid)
        lv = utente.livello if utente else 1
        costo = self._get_potion_price(tipo_pozione, lv)
        
        # Potion stats (Vita/Aura restored)
        pozioni_stats = {
            "Piccola": 100, "Media": 200, "Grande": 500, "Enorme": 1000
        }
        vita_extra = pozioni_stats[tipo_pozione]
        
        # 1. Check Global Daily Stock (id_utente = 0 for shared stock)
        session = Database().Session()
        oggi = datetime.date.today()
        # Message text IS the potion name e.g. "🧪 Pozione Rigenerante Piccola"
        full_potion_name = self.message.text.replace("🧪 ", "") # Remove emoji if present
        
        # Use id_utente=0 for GLOBAL shared stock
        daily_shop = session.query(DailyShop).filter_by(id_utente=0, data=oggi, tipo_pozione=full_potion_name).first()
        
        if not daily_shop:
            # Initialize Global Stock (10 for everyone combined)
            daily_shop = DailyShop(id_utente=0, data=oggi, tipo_pozione=full_potion_name, pozioni_rimanenti=10)
            session.add(daily_shop)
            session.commit()
            
        if daily_shop.pozioni_rimanenti <= 0:
            self.bot.reply_to(self.message, f"⛔️ Le scorte di {full_potion_name} sono esaurite per oggi!", reply_markup=Database().negozioPozioniMarkup(self.chatid))
            session.close()
            return
            
        # 2. Check Funds
        if utente.points < costo:
            self.bot.reply_to(self.message, f"❌ Non hai abbastanza {PointsName}! Ti servono {costo} fagioli.", reply_markup=Database().negozioPozioniMarkup(self.chatid))
            session.close()
            return

        # 3. Execute Purchase
        try:
            # Deduct points and save to database
            new_points = utente.points - costo
            Database().update_user(self.chatid, {'points': new_points})
            
            # Update local object for the final info display
            utente.points = new_points
            
            # Add to Inventory
            # Format: 'Pozione {Type} {Size}'
            if "Rigenerante" in self.message.text:
                category = "Rigenerante"
            elif "Aura" in self.message.text:
                category = "Aura"
            else:
                category = "Rigenerante" # Fallback

            nome_oggetto = f"Pozione {category} {tipo_pozione}"
            
            # Use local session to create collectible to avoid locks
            new_item = Collezionabili(
                id_telegram=str(self.chatid),
                oggetto=nome_oggetto,
                quantita=1,
                data_acquisizione=datetime.datetime.now()
            )
            session.add(new_item)
            
            # Decrement Stock
            daily_shop.pozioni_rimanenti -= 1
            session.commit()
            
            # Confirm
            msg = f"✅ Hai acquistato una {nome_oggetto}!\n"
            msg += f"🎒 È stata aggiunta al tuo inventario.\n"
            msg += f"💰 Costo: {costo}\n"
            msg += f"📦 Scorte globali rimanenti: {daily_shop.pozioni_rimanenti}"
            
            self.bot.reply_to(self.message, msg + "\n\n" + Utente().infoUser(utente), reply_markup=Database().negozioPozioniMarkup(self.chatid))
            
        except Exception as e:
            session.rollback()
            print(f"Errore acquisto pozione: {e}")
            self.bot.reply_to(self.message, "Errore durante l'acquisto, contatta un admin.")
        finally:
            session.close()

    def handle_buy_blutz(self):
        utente = Utente().getUtente(self.chatid)
        costo = 1500
        full_name = "Generatore di Onde Blutz"
        
        if utente.points < costo:
            self.bot.reply_to(self.message, f"❌ Non hai abbastanza Fagioli! Servono {costo}.", reply_markup=Database().negozioPozioniMarkup(self.chatid))
            return

        session = Database().Session()
        oggi = datetime.date.today()
        try:
            # Global Stock Check
            daily_shop = session.query(DailyShop).filter_by(id_utente=0, data=oggi, tipo_pozione=full_name).first()
            if not daily_shop:
                daily_shop = DailyShop(id_utente=0, data=oggi, tipo_pozione=full_name, pozioni_rimanenti=5) # 5 per giorno
                session.add(daily_shop)
                session.commit()
            
            if daily_shop.pozioni_rimanenti <= 0:
                self.bot.reply_to(self.message, f"⛔️ Le scorte di {full_name} sono esaurite per oggi!", reply_markup=Database().negozioPozioniMarkup(self.chatid))
                return

            u_sess = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            u_sess.points -= costo
            
            # Add to expiry (1 hour)
            now = datetime.datetime.now()
            current_expiry = u_sess.artificial_moon_expiry if u_sess.artificial_moon_expiry and u_sess.artificial_moon_expiry > now else now
            u_sess.artificial_moon_expiry = current_expiry + datetime.timedelta(hours=1)
            
            # Decrement Stock
            daily_shop.pozioni_rimanenti -= 1
            session.commit()
            
            expiry_str = u_sess.artificial_moon_expiry.strftime("%H:%M:%S")
            msg = f"🧪 **GENERATORE DI ONDE BLUTZ ATTIVATO!** 🧪\n\nHai creato una Luna Artificiale personale.\n✨ Scadenza: oggi alle **{expiry_str}**.\n\nOra puoi scatenare l'Oozaru anche di giorno!"
            self.bot.reply_to(self.message, msg, parse_mode='Markdown', reply_markup=Database().negozioPozioniMarkup(self.chatid))
        except Exception as e:
            session.rollback()
            print(f"Error buy blutz: {e}")
            self.bot.reply_to(self.message, "Errore durante l'acquisto.")
        finally:
            session.close()

    def handle_set_pg_img(self):
        # Usage: Reply to an image with /set_pg_img [pg_id]
        if not self.message.reply_to_message or not self.message.reply_to_message.photo:
            self.bot.reply_to(self.message, "⚠️ Devi rispondere a un'immagine!")
            return

        msg_text = self.message.text or self.message.caption or ""
        pg_id = 0
        args = msg_text.split()
        if len(args) > 1 and args[1].isdigit():
            pg_id = int(args[1])
        
        if pg_id == 0:
             self.bot.reply_to(self.message, "⚠️ Specifica l'ID del personaggio (es: `/set_pg_img 19`).")
             return
            
        file_id = self.message.reply_to_message.photo[-1].file_id
        
        session = Database().Session()
        try:
            pg = session.get(Livello, pg_id)
            if pg:
                pg.link_img = file_id
                session.commit()
                self.bot.reply_to(self.message, f"✅ Immagine del Personaggio **{pg.nome}** (ID {pg_id}) aggiornata!")
            else:
                self.bot.reply_to(self.message, "❌ Personaggio non trovato.")
        except Exception as e:
            self.bot.reply_to(self.message, f"❌ Errore: {e}")
        finally:
            session.close()

    def handle_crea_luna(self):
        utente = Utente().getUtente(self.chatid)
        curr_lv = Livello().infoLivelloByID(utente.livello_selezionato)
        
        # Canonical check: Only specific characters can create the Power Ball
        can_create = "Vegeta" in curr_lv.nome or "Bardock" in curr_lv.nome
        if not can_create:
            self.bot.reply_to(self.message, "❌ Solo guerrieri esperti come Vegeta o Bardock sanno creare una Luna Artificiale con la propria energia!")
            return

        costo_aura = 200
        if utente.aura < costo_aura:
            self.bot.reply_to(self.message, f"⚡ Aura insufficiente! La Power Ball richiede {costo_aura} Aura.")
            return

        session = Database().Session()
        try:
            u_sess = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            u_sess.aura -= costo_aura
            
            # Create Artificial Moon (30 minutes)
            now = datetime.datetime.now()
            current_expiry = u_sess.artificial_moon_expiry if u_sess.artificial_moon_expiry and u_sess.artificial_moon_expiry > now else now
            u_sess.artificial_moon_expiry = current_expiry + datetime.timedelta(minutes=30)
            
            session.commit()
            
            expiry_str = u_sess.artificial_moon_expiry.strftime("%H:%M:%S")
            msg = f"🌕 **BOKERETSU!** (Power Ball)\n\n{utente.nome} ha lanciato una sfera di energia nel cielo!\n✨ La Luna Artificiale brillerà fino alle **{expiry_str}**.\n\n_Puoi trasformarti ora!_"
            self.bot.reply_to(self.message, msg, parse_mode='Markdown')
        except Exception as e:
            session.rollback()
            print(f"Error crea_luna: {e}")
        finally:
            session.close()

    def handle_distruggi_luna(self):
        utente = Utente().getUtente(self.chatid)
        curr_lv = Livello().infoLivelloByID(utente.livello_selezionato)
        
        # Canonical check: Roshi or Piccolo
        can_destroy = "Muten" in curr_lv.nome or "Piccolo" in curr_lv.nome
        if not can_destroy:
            self.bot.reply_to(self.message, "❌ Solo guerrieri capaci di colpi energetici devastanti come il Maestro Muten o Piccolo possono distruggere la Luna!")
            return

        costo_aura = 150
        if utente.aura < costo_aura:
            self.bot.reply_to(self.message, f"⚡ Aura insufficiente! Distruggere la Luna richiede {costo_aura} Aura.")
            return

        session = Database().Session()
        try:
            u_sess = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            u_sess.aura -= costo_aura
            
            # Reset Artificial Moon (set to now)
            u_sess.artificial_moon_expiry = datetime.datetime.now()
            
            session.commit()
            
            msg = f"💥 **MESSATSU!**\n\n{utente.nome} ha lanciato un colpo potentissimo verso il cielo, distruggendo la Luna Artificiale!\n🌔 L'oscurità (o la luce del sole) torna a regnare."
            self.bot.reply_to(self.message, msg, parse_mode='Markdown')
        except Exception as e:
            session.rollback()
            print(f"Error distruggi_luna: {e}")
        finally:
            session.close()

    def handle_buy_radar(self):
        
        session = Database().Session()
        now = datetime.datetime.now()
        oggi = datetime.date.today()
        
        try:
            # 0. Fetch User within this session
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente:
                self.bot.reply_to(self.message, "Utente non trovato.")
                return

            # Fetch the actual object (Radar Cercasfere) for current user within this session
            radar = session.query(Collezionabili).filter_by(id_telegram=str(self.chatid), oggetto="Radar Cercasfere", data_utilizzo=None).first()
            
            # --- 1. Personal Cooldown (24h) ---
            if utente.last_radar_purchase:
                diff = now - utente.last_radar_purchase
                if diff.total_seconds() < 24 * 3600:
                    hours_left = int(24 - (diff.total_seconds() / 3600))
                    self.bot.reply_to(self.message, f"⏳ Sei in cooldown personale! Potrai acquistare di nuovo tra circa {hours_left} ore.")
                    return

            # --- 2. Determine Item Type ---
            if not radar:
                costo = 1500
                full_name = "Radar Cercasfere"
                charges_to_add = 5
            else:
                costo = 1000
                full_name = "Cariche Radar"
                charges_to_add = 10

            # --- 3. Global Stock Check (2-Day Cycle / 48h) ---
            daily = session.query(DailyShop).filter_by(id_utente=0, tipo_pozione=full_name).order_by(DailyShop.data.desc()).first()
            
            if not daily or (oggi - daily.data).days >= 2:
                daily = DailyShop(id_utente=0, data=oggi, tipo_pozione=full_name, pozioni_rimanenti=10)
                session.add(daily)
                session.flush()

            if daily.pozioni_rimanenti <= 0:
                days_since_start = (oggi - daily.data).days
                days_left = 2 - days_since_start
                self.bot.reply_to(self.message, f"⛔️ Le scorte globali di {full_name} sono esaurite!\nTorna tra circa {days_left} giorno/i per il rifornimento.")
                return

            # --- 4. Funds Check ---
            if utente.points < costo:
                self.bot.reply_to(self.message, f"❌ Non hai abbastanza {PointsName}! Ti servono {costo} fagioli.")
                return

            # --- 5. Finalize Purchase ---
            # Update user directly on the object fetched with the session
            utente.points -= costo
            utente.last_radar_purchase = now
            
            if not radar:
                # First purchase: Create new collectible
                # We use the internal logic but bypass the separate session if possible
                # However, CreateCollezionabile creates its own session. 
                # Let's do it manually here to stay in the same session.
                new_item = Collezionabili(
                    id_telegram=str(self.chatid),
                    oggetto="Radar Cercasfere",
                    quantita=1,
                    cariche=5,
                    data_acquisizione=datetime.datetime.now()
                )
                session.add(new_item)
                msg = f"📟 **Radar Cercasfere** ottenuto con **5 cariche**!"
            else:
                # Refill: Update existing object
                radar.cariche += 10
                msg = f"🔋 **Ricarica Effettuata**! +10 cariche (Totale: {radar.cariche})."
            
            daily.pozioni_rimanenti -= 1
            session.commit()
            
            final_msg = f"✅ {msg}\n💰 Costo: {costo} fagioli\n📦 Scorte globali rimanenti: {daily.pozioni_rimanenti}\n⏳ Prossimo acquisto disponibile tra 24 ore."
            self.bot.reply_to(self.message, final_msg, parse_mode='Markdown', reply_markup=Database().negozioPozioniMarkup(self.chatid))

        except Exception as e:
            session.rollback()
            print(f"Errore gestione radar: {e}")
            self.bot.reply_to(self.message, "Errore tecnico durante l'operazione.")
        finally:
            session.close()

    POTION_CONFIG = {
        "hp_pp": {"name": "Pozione Rigenerante Piccola", "label": "❤️PP", "stat": "hp", "pct": 0.25, "size": "Piccola", "desc": "+25% Vita"},
        "hp_pm": {"name": "Pozione Rigenerante Media", "label": "❤️PM", "stat": "hp", "pct": 0.50, "size": "Media", "desc": "+50% Vita"},
        "hp_pg": {"name": "Pozione Rigenerante Grande", "label": "❤️PG", "stat": "hp", "pct": 0.75, "size": "Grande", "desc": "+75% Vita"},
        "hp_pc": {"name": "Pozione Rigenerante Enorme", "alt_names": ["Pozione Rigenerante Colossale"], "label": "❤️PC", "stat": "hp", "pct": 1.00, "size": "Enorme", "desc": "+100% Vita"},
        
        "au_pp": {"name": "Pozione Aura Piccola", "label": "💙PP", "stat": "aura", "pct": 0.25, "size": "Piccola", "desc": "+25% Aura"},
        "au_pm": {"name": "Pozione Aura Media", "label": "💙PM", "stat": "aura", "pct": 0.50, "size": "Media", "desc": "+50% Aura"},
        "au_pg": {"name": "Pozione Aura Grande", "label": "💙PG", "stat": "aura", "pct": 0.75, "size": "Grande", "desc": "+75% Aura"},
        "au_pc": {"name": "Pozione Aura Enorme", "alt_names": ["Pozione Aura Colossale"], "label": "💙PC", "stat": "aura", "pct": 1.00, "size": "Enorme", "desc": "+100% Aura"},
        
        "elisir": {"name": "Elisir", "alt_names": ["Fagiolo Senzu", "Fagioli Senzu"], "label": "✨ Elisir", "stat": "both", "pct": 1.00, "size": "Elisir", "desc": "+100% Vita & Aura"},
    }

    def _get_potions_counts(self, user_id):
        """Conta le pozioni attualmente possedute dal giocatore."""
        session = Database().Session()
        try:
            items = session.query(Collezionabili).filter_by(id_telegram=str(user_id), data_utilizzo=None).all()
            inventory = {}
            for it in items:
                name = (it.oggetto or "").strip()
                qty = it.quantita if it.quantita is not None else 1
                inventory[name] = inventory.get(name, 0) + qty
            
            counts = {}
            for p_key, cfg in self.POTION_CONFIG.items():
                tot = inventory.get(cfg["name"], 0)
                for alt in cfg.get("alt_names", []):
                    tot += inventory.get(alt, 0)
                counts[p_key] = tot
            return counts
        finally:
            session.close()

    def _build_potions_markup(self, utente):
        """Costruisce la tastiera rapida pozioni stile aROMA con scorte in tempo reale e tasti acquisto."""
        counts = self._get_potions_counts(utente.id_telegram)
        markup = types.InlineKeyboardMarkup()
        
        # Riga 1: ❤️PP (x) | 🛒 | 💙PP (y) | 🛒
        markup.row(
            types.InlineKeyboardButton(f"❤️PP ({counts['hp_pp']})", callback_data="drink_hp_pp"),
            types.InlineKeyboardButton("🛒", callback_data="buy_hp_pp"),
            types.InlineKeyboardButton(f"💙PP ({counts['au_pp']})", callback_data="drink_au_pp"),
            types.InlineKeyboardButton("🛒", callback_data="buy_au_pp")
        )
        # Riga 2: ❤️PM (x) | 🛒 | 💙PM (y) | 🛒
        markup.row(
            types.InlineKeyboardButton(f"❤️PM ({counts['hp_pm']})", callback_data="drink_hp_pm"),
            types.InlineKeyboardButton("🛒", callback_data="buy_hp_pm"),
            types.InlineKeyboardButton(f"💙PM ({counts['au_pm']})", callback_data="drink_au_pm"),
            types.InlineKeyboardButton("🛒", callback_data="buy_au_pm")
        )
        # Riga 3: ❤️PG (x) | 🛒 | 💙PG (y) | 🛒
        markup.row(
            types.InlineKeyboardButton(f"❤️PG ({counts['hp_pg']})", callback_data="drink_hp_pg"),
            types.InlineKeyboardButton("🛒", callback_data="buy_hp_pg"),
            types.InlineKeyboardButton(f"💙PG ({counts['au_pg']})", callback_data="drink_au_pg"),
            types.InlineKeyboardButton("🛒", callback_data="buy_au_pg")
        )
        # Riga 4: ❤️PC (x) | 🛒 | 💙PC (y) | 🛒
        markup.row(
            types.InlineKeyboardButton(f"❤️PC ({counts['hp_pc']})", callback_data="drink_hp_pc"),
            types.InlineKeyboardButton("🛒", callback_data="buy_hp_pc"),
            types.InlineKeyboardButton(f"💙PC ({counts['au_pc']})", callback_data="drink_au_pc"),
            types.InlineKeyboardButton("🛒", callback_data="buy_au_pc")
        )
        # Riga 5: ✨ Elisir (z) | 🛒
        markup.row(
            types.InlineKeyboardButton(f"✨ Elisir ({counts['elisir']})", callback_data="drink_elisir"),
            types.InlineKeyboardButton("🛒", callback_data="buy_elisir")
        )
        # Riga 6: 🔄 Aggiorna | ⬅️ Profilo
        markup.row(
            types.InlineKeyboardButton("🔄 Aggiorna", callback_data="web_pozioni"),
            types.InlineKeyboardButton("⬅️ Profilo", callback_data="profilo_refresh")
        )
        return markup

    def handle_quick_potions(self, call=None):
        """Apre il pannello rapido delle pozioni direttamente sul profilo PG."""
        utente = Utente().getUtente(self.chatid)
        if not utente:
            if call:
                try: self.bot.answer_callback_query(call.id, "Utente non trovato.")
                except: pass
            return
        markup = self._build_potions_markup(utente)
        self.handle_info(call=call, markup=markup)
        if call:
            try: self.bot.answer_callback_query(call.id, "🧪 Menu Pozioni Rapido aperto!")
            except: pass

    def handle_quick_drink(self, p_key, call):
        """Bevi rapidamente una pozione rigenerando Vita o Aura in percentuale."""
        cfg = self.POTION_CONFIG.get(p_key)
        if not cfg:
            try: self.bot.answer_callback_query(call.id, "Pozione sconosciuta.")
            except: pass
            return

        session = Database().Session()
        try:
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente:
                self.bot.answer_callback_query(call.id, "Utente non trovato.")
                return

            max_hp = 50 + ((utente.stat_vita or 0) * 10)
            max_aura = 60 + ((utente.stat_aura or 0) * 5)
            curr_hp = utente.vita if utente.vita is not None else 50
            curr_aura = utente.aura if utente.aura is not None else 60

            # Controllo se la statistica è già al massimo
            if cfg["stat"] == "hp" and curr_hp >= max_hp:
                self.bot.answer_callback_query(call.id, "❤️ La tua Vita è già al massimo!", show_alert=False)
                return
            if cfg["stat"] == "aura" and curr_aura >= max_aura:
                self.bot.answer_callback_query(call.id, "💙 La tua Aura è già al massimo!", show_alert=False)
                return
            if cfg["stat"] == "both" and curr_hp >= max_hp and curr_aura >= max_aura:
                self.bot.answer_callback_query(call.id, "✨ Vita e Aura sono già al massimo!", show_alert=False)
                return

            # Cerca l'oggetto nell'inventario
            item_names = [cfg["name"]] + cfg.get("alt_names", [])
            item = session.query(Collezionabili).filter(
                Collezionabili.id_telegram == str(self.chatid),
                Collezionabili.oggetto.in_(item_names),
                Collezionabili.data_utilizzo == None
            ).first()

            if not item or (item.quantita is not None and item.quantita <= 0):
                costo_preview = 400 + ((utente.livello or 1) * 30) if cfg.get("size") == "Elisir" else self._get_potion_price(cfg.get("size", "Piccola"), utente.livello or 1)
                self.bot.answer_callback_query(call.id, f"❌ Non hai {cfg['label']}!\nTocca 🛒 per acquistarla ({costo_preview} fagioli).", show_alert=True)
                return

            # Consuma la pozione
            if (item.quantita or 1) > 1:
                item.quantita -= 1
            else:
                item.data_utilizzo = datetime.datetime.now()

            # Applica effetto
            pct = cfg["pct"]
            if cfg["stat"] == "hp":
                heal = max(1, int(max_hp * pct))
                utente.vita = min(max_hp, curr_hp + heal)
            elif cfg["stat"] == "aura":
                restore = max(1, int(max_aura * pct))
                utente.aura = min(max_aura, curr_aura + restore)
            elif cfg["stat"] == "both":
                utente.vita = max_hp
                utente.aura = max_aura

            session.commit()

            toast = f"🧪 Hai bevuto {cfg['label']} ({cfg['desc']})!\n❤️ Vita: {utente.vita}/{max_hp} | 💙 Aura: {utente.aura}/{max_aura}"
            try: self.bot.answer_callback_query(call.id, toast, show_alert=False)
            except: pass

            self.handle_info(call=call, markup=self._build_potions_markup(utente))
        except Exception as e:
            session.rollback()
            print(f"Error in handle_quick_drink: {e}")
            try: self.bot.answer_callback_query(call.id, "Errore tecnico durante l'uso.")
            except: pass
        finally:
            session.close()

    def handle_quick_buy(self, p_key, call):
        """Acquista al volo 1x pozione dal carrello detraendo Fagioli Zen."""
        cfg = self.POTION_CONFIG.get(p_key)
        if not cfg:
            try: self.bot.answer_callback_query(call.id, "Pozione sconosciuta.")
            except: pass
            return

        session = Database().Session()
        oggi = datetime.date.today()
        try:
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente:
                self.bot.answer_callback_query(call.id, "Utente non trovato.")
                return

            lv = utente.livello or 1
            size = cfg.get("size", "Piccola")
            if size == "Elisir":
                costo = 400 + (lv * 30)
            else:
                costo = self._get_potion_price(size, lv)

            points = utente.points or 0
            if points < costo:
                self.bot.answer_callback_query(call.id, f"❌ Fagioli Zen insufficienti!\nTi servono {costo} fagioli (Ne hai {points}).", show_alert=True)
                return

            full_potion_name = cfg["name"]
            daily_shop = session.query(DailyShop).filter_by(id_utente=0, data=oggi, tipo_pozione=full_potion_name).first()
            if not daily_shop:
                daily_shop = DailyShop(id_utente=0, data=oggi, tipo_pozione=full_potion_name, pozioni_rimanenti=10)
                session.add(daily_shop)
                session.commit()

            if daily_shop.pozioni_rimanenti <= 0:
                self.bot.answer_callback_query(call.id, f"⛔️ Scorte esaurite per oggi per {full_potion_name}!", show_alert=True)
                return

            # Scala monete e scorta
            utente.points = points - costo
            daily_shop.pozioni_rimanenti -= 1

            # Aggiungi a inventario
            existing = session.query(Collezionabili).filter_by(
                id_telegram=str(self.chatid),
                oggetto=full_potion_name,
                data_utilizzo=None
            ).first()

            if existing:
                existing.quantita = (existing.quantita or 1) + 1
            else:
                new_item = Collezionabili(
                    id_telegram=str(self.chatid),
                    oggetto=full_potion_name,
                    quantita=1,
                    data_acquisizione=datetime.datetime.now()
                )
                session.add(new_item)

            session.commit()

            toast = f"🛒 Acquistata 1x {cfg['label']}!\n💰 -{costo} Fagioli (Rimanenti: {utente.points})"
            try: self.bot.answer_callback_query(call.id, toast, show_alert=False)
            except: pass

            self.handle_info(call=call, markup=self._build_potions_markup(utente))
        except Exception as e:
            session.rollback()
            print(f"Error in handle_quick_buy: {e}")
            try: self.bot.answer_callback_query(call.id, "Errore tecnico durante l'acquisto.")
            except: pass
        finally:
            session.close()

    def _build_profile_markup(self, utente):
        """Costruisce la tastiera interattiva completa del profilo (stile aROMA) con tasto Web Panel."""
        markup = types.InlineKeyboardMarkup()
        markup.row(types.InlineKeyboardButton("🧪 Pozioni", callback_data="web_pozioni"))
        
        rest_label = "☀️ Esci dalla Kame House" if getattr(utente, "is_resting", False) else "🛏️ Riposa nella Kamehouse"
        markup.row(types.InlineKeyboardButton(rest_label, callback_data="web_riposa"))
        
        markup.row(types.InlineKeyboardButton("🔄 Aggiorna", callback_data="profilo_refresh"))
        markup.row(
            types.InlineKeyboardButton("📊 Statistiche", callback_data="stat_menu"),
            types.InlineKeyboardButton("🎒 Equip", callback_data="web_equip")
        )
        markup.row(types.InlineKeyboardButton("❌ Chiudi", callback_data="web_close"))
        markup.row(
            types.InlineKeyboardButton("🏆 Titoli", callback_data="web_titoli"),
            types.InlineKeyboardButton("🎭 Skin", callback_data="web_skin")
        )
        markup.row(types.InlineKeyboardButton("🔥 Trasformazione", callback_data="trans_menu"))
        
        can_grow, _ = utente.verifica_crescita()
        if can_grow:
            markup.row(types.InlineKeyboardButton("🌟 CRESCI (Disponibile!)", callback_data="trigger_growth"))
            
        # Collegamento al pannello Web personale (permanente)
        token, _ = generate_panel_token(utente.id_telegram)
        base_url = getattr(settings, "WEB_BASE_URL", "http://localhost:5000")
        panel_url = f"{base_url}/panel?user_id={utente.id_telegram}&token={token}"
        
        if base_url.startswith("https://"):
            markup.row(types.InlineKeyboardButton("🌐 Accedi al pannello Dragon Ball", url=panel_url))
        else:
            markup.row(types.InlineKeyboardButton("🌐 Accedi al pannello Dragon Ball ↗", callback_data="web_panel_open"))
            
        return markup

    def handle_info(self, call=None, markup=None):
        try:
            utente = Utente().getUtente(self.chatid)
            if not utente:
                if call: self.bot.answer_callback_query(call.id, "Utente non trovato.")
                else: self.bot.reply_to(self.message, "Utente non trovato.")
                return

            msg, img_url = Utente().get_visual_status(utente)
            if markup is None:
                markup = self._build_profile_markup(utente)
            
            if call:
                # Refresh by editing
                try:
                    if call.message.content_type == 'photo':
                        if img_url:
                            self.bot.edit_message_caption(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
                        else:
                            # Cannot edit photo to text, send new
                            self.bot.send_message(self.target_id, msg, parse_mode='Markdown', reply_markup=markup)
                        return
                    else:
                        if not img_url:
                            self.bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
                        else:
                            # Cannot edit text to photo, send new
                            self.bot.send_photo(self.target_id, img_url, caption=msg, parse_mode='Markdown', reply_markup=markup)
                        return
                except:
                    pass

            # Fallback to sending new
            if img_url:
                try:
                    self.bot.send_photo(self.target_id, img_url, caption=msg, parse_mode='Markdown', reply_markup=markup)
                except Exception as e:
                    print(f"Error sending photo in handle_info: {e}")
                    self.bot.send_message(self.target_id, msg, parse_mode='Markdown', reply_markup=markup)
            else:
                self.bot.send_message(self.target_id, msg, parse_mode='Markdown', reply_markup=markup)
        except Exception as e:
            print(f"ERROR in handle_info: {e}")
            if call:
                try: self.bot.answer_callback_query(call.id, "Errore nel caricamento del profilo.")
                except: pass
            else:
                self.bot.reply_to(self.message, "Errore nel caricamento del profilo.")

    def handle_stats_menu(self, call=None):
        utente = Utente().getUtente(self.chatid)
        
        # Calculate Points
        total_points = utente.livello * 2
        used_points = (utente.stat_vita + utente.stat_aura + utente.stat_danno + 
                       utente.stat_velocita + utente.stat_resistenza + utente.stat_crit_rate)
        available_points = total_points - used_points

        msg = "📊 ALLOCAZIONE STATISTICHE\n\n"
        msg += f"🎯 Punti Totali: {total_points} (Livello {utente.livello})\n"
        msg += f"✅ Punti Usati: {used_points}\n"
        msg += f"🆓 Punti Disponibili: {available_points}\n\n"
        msg += "Allocati:\n"
        msg += f"❤️ Vita: {utente.stat_vita} (+{utente.stat_vita * 10} HP)\n"
        msg += f"💙 Aura: {utente.stat_aura} (+{utente.stat_aura * 5} MP)\n"
        msg += f"⚔️ Danno: {utente.stat_danno} (+{utente.stat_danno * 2} DMG)\n"
        msg += f"⚡️ Velocità: {utente.stat_velocita} (+{utente.stat_velocita})\n"
        msg += f"🛡️ Resistenza: {utente.stat_resistenza} (+{utente.stat_resistenza}%)\n"
        msg += f"🎯 Crit Rate: {utente.stat_crit_rate} (+{utente.stat_crit_rate}% / Max 75%)\n\n"
        
        if available_points > 0:
            msg += f"💡 Hai {available_points} punto/i da allocare"
        else:
            msg += "✨ Tutti i punti sono stati allocati!"

        # Inline Keyboard
        markup = types.InlineKeyboardMarkup()
        if available_points > 0:
            markup.row(
                types.InlineKeyboardButton("❤️ +1", callback_data="stat_add_vita"),
                types.InlineKeyboardButton("💙 +1", callback_data="stat_add_aura")
            )
            markup.row(
                types.InlineKeyboardButton("⚔️ +1", callback_data="stat_add_danno"),
                types.InlineKeyboardButton("⚡️ +1", callback_data="stat_add_velocita")
            )
            markup.row(
                types.InlineKeyboardButton("🛡️ +1", callback_data="stat_add_resistenza"),
                types.InlineKeyboardButton("🎯 +1", callback_data="stat_add_crit_rate")
            )
            markup.row(
                types.InlineKeyboardButton("⚖️ Bilanciato", callback_data="stat_add_bilanciato")
            )
        
        markup.add(types.InlineKeyboardButton("🔄 Reset Statistiche (500 Fagioli)", callback_data="stat_reset"))
        
        can_grow, _ = utente.verifica_crescita()
        if can_grow:
            markup.add(types.InlineKeyboardButton("🌟 CRESCI (Disponibile!)", callback_data="trigger_growth"))

        markup.add(types.InlineKeyboardButton("🔙 Ritorna al Profilo", callback_data="profilo_menu"))

        if call:
            try:
                if call.message.content_type == 'photo':
                    self.bot.edit_message_caption(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
                else:
                    self.bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
                return
            except:
                pass
        
        self.bot.send_message(self.target_id, msg, reply_markup=markup, parse_mode='Markdown')

    def handle_daily(self):
        utente = Utente().getUtente(self.chatid)
        if not utente:
            self.bot.reply_to(self.message, "Utente non trovato nel database.")
            return

        now = datetime.datetime.now()
        oggi = now.date()

        if utente.last_daily and utente.last_daily.date() == oggi:
            self.bot.reply_to(self.message, "❌ **Hai già ritirato la ricompensa di oggi!** Torna domani.")
            return

        # Rewards Generation
        points_reward = random.randint(200, 500)
        exp_reward = random.randint(50, 150)
        
        # 10% Chance for a rare item
        rare_item = None
        if random.random() < 0.10:
            rare_pool = ["Sfera del Drago", "Generatore di Onde Blutz", "Pozione Rigenerante Enorme", "Nitro", "Cariche Radar"]
            rare_item = random.choice(rare_pool)

        # Update Database
        session = Database().Session()
        try:
            db_utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if db_utente:
                db_utente.points += points_reward
                db_utente.exp += exp_reward
                db_utente.last_daily = now
                session.commit()
                
                # Check level up
                can_grow, res_msg = db_utente.verifica_crescita()
                if can_grow:
                    self.bot.send_message(self.chatid, res_msg)

            if rare_item:
                Collezionabili().aggiungi_quantita(self.chatid, rare_item, 1)

            # Build Message
            msg = f"🎁 **RICOMPENSA GIORNALIERA RITIRATA!** 🎁\n\n"
            msg += f"Hai appena ottenuto:\n"
            msg += f"💰 **+{points_reward}** Fagioli Zen\n"
            msg += f"✨ **+{exp_reward}** XP\n"
            
            if rare_item:
                msg += f"\n🎉 **FORTUNA INCREDIBILE!** 🎉\n"
                msg += f"Hai trovato un oggetto raro: **{rare_item}**!\n"
            
            msg += "\n_Torna domani per un'altra ricompensa!_"
            
            # Send message and optionally update rank
            self.bot.reply_to(self.message, msg, parse_mode='Markdown')
            
            # Update Keyboard to remove the daily button
            nuovo_utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            self.bot.send_message(self.target_id, "Menu Aggiornato", reply_markup=Database().startMarkup(nuovo_utente))
            
            # Hook: Inactivity Cleanup (once a day per user is enough)
            self.clean_inactive_factions()
            
        except Exception as e:
            session.rollback()
            print(f"Error in handle_daily: {e}")
            self.bot.reply_to(self.message, "Errore durante il riscatto della ricompensa.")
        finally:
            session.close()

    def handle_back(self):
        utente = Utente().getUtente(self.chatid)
        self.bot.reply_to(self.message, "Torna al menu principale", reply_markup=Database().startMarkup(utente))

    def handle_equip(self):
        session = Database().Session()
        try:
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente:
                self.bot.reply_to(self.message, "Utente non trovato. Usa /start.")
                return

            all_eq = session.query(UserEquipment).filter_by(user_id=self.chatid).all()
            equipped = {e.slot: e for e in all_eq if e.is_equipped}

            def _slot_line(emoji, label, slot_key):
                item = equipped.get(slot_key)
                if item:
                    return f"[{emoji} {label:<10}] ⚪ {item.name} [{item.rarity}]"
                return f"[{emoji} {label:<10}] ⚫ ---"

            res = sum((e.bonus_resistenza or 0) for e in equipped.values())
            crit = sum((e.bonus_crit or 0) for e in equipped.values())
            atk = sum((e.bonus_danno or 0) for e in equipped.values())
            vel = sum((e.bonus_velocita or 0) for e in equipped.values())
            hp_b = sum((e.bonus_vita or 0) * 10 for e in equipped.values())
            ki_b = sum((e.bonus_aura or 0) * 5 for e in equipped.values())

            head_icon = "🕶️" if "accessorio" in equipped else "👑"
            hand_icon = "🥊" if "polsini" in equipped else "⚔️"
            body_icon = "👕" if "maglietta" in equipped else "│"
            armor_icon = "🥋" if "armatura" in equipped else "🔗"
            boot_icon = "🥾" if "stivali" in equipped else "👟"

            nome_disp = utente.username or utente.nome or "Guerriero"
            lv = utente.livello or 1

            lines = [
                "╔══════════════════════════════╗",
                f"🥋 {nome_disp} | Lv {lv}",
                "╠══════════════════════════════╣",
                "",
                f"        {head_icon}",
                "        O",
                f"    💪 /{body_icon}\\ {hand_icon}",
                "        |",
                f"        {armor_icon}",
                "       / \\",
                f"      {boot_icon} {boot_icon}",
                "",
                _slot_line("🕶️", "TESTA", "accessorio"),
                _slot_line("👕", "MAGLIETTA", "maglietta"),
                _slot_line("🥋", "ARMATURA", "armatura"),
                _slot_line("🥊", "POLSINI", "polsini"),
                _slot_line("🥾", "STIVALI", "stivali"),
                "",
                "══════ TOTALE BONUS ══════",
                f"🛡️ Res: +{res:<4} 💥 Crit: +{crit}%",
                f"⚔️ Atk: +{atk:<4} ⚡ Vel: +{vel}",
                f"❤️ HP: +{hp_b:<5} 💙 Ki: +{ki_b}",
                "╠══════════════════════════════╣",
                f"📦 Zaino: {len(all_eq)} item   ⚔️ Equip: {len(equipped)} / 5",
                "╚══════════════════════════════╝"
            ]
            msg_text = "```\n" + "\n".join(lines) + "\n```"

            markup = types.InlineKeyboardMarkup()
            try:
                token = generate_panel_token(self.chatid)
                base_url = getattr(settings, "WEB_BASE_URL", "http://localhost:5000")
                eq_url = f"{base_url}/panel?user_id={self.chatid}&token={token}&tab=equipaggiamento"
                markup.row(types.InlineKeyboardButton("⚒️ Gestisci dal Pannello", url=eq_url))
            except Exception:
                pass
            markup.row(types.InlineKeyboardButton("🔄 Aggiorna Equip", callback_data="web_equip"))

            self.bot.send_message(self.message.chat.id, msg_text, parse_mode='Markdown', reply_markup=markup)
        except Exception as e:
            print(f"Error handle_equip: {e}")
            self.bot.reply_to(self.message, "Errore caricamento equipaggiamento.")
        finally:
            session.close()

    def handle_inventario(self):
        inventario = Collezionabili().getInventarioUtente(self.chatid)
        msg = "🎒 Inventario 🎒\n\n"
        if inventario:
            for oggetto in inventario:
                if oggetto.oggetto not in ['TNT'] and "Sfera del Drago" not in oggetto.oggetto:
                    if oggetto.oggetto == "Nitro":
                        icon = "🚀"
                    elif oggetto.oggetto == "Cassa":
                        icon = "📦"
                    elif "Pozione" in oggetto.oggetto:
                        icon = "🧪"
                    else:
                        icon = "🧷"
                    
                    msg += f"{icon} {oggetto.oggetto}"
                    if oggetto.quantita > 1:
                        msg += f" ({oggetto.quantita})"
                    msg += "\n"
        else:
            msg = "Il tuo inventario è vuoto, partecipa attivamente nel gruppo per trovare oggetti preziosi"
        

        keyboard = Database().startMarkup(Utente().getUtente(self.chatid))
        
        reply_markup = None
        if inventario:
            # Check if there's at least one usable item
            has_usable_items = any(o.oggetto in ['Nitro', 'Cassa', 'TNT'] or "Pozione" in o.oggetto for o in inventario)
            if has_usable_items:
                reply_markup = types.InlineKeyboardMarkup()
                reply_markup.add(types.InlineKeyboardButton("🎁 Usa Oggetto", callback_data="use_item_list"))
        
        self.bot.reply_to(self.message, msg, reply_markup=reply_markup if reply_markup else keyboard)
        # If we sent inline keyboard, we still need to make sure the user has the reply keyboard
        if reply_markup:
            self.bot.send_message(self.target_id, "Scegli cosa fare dal menu sopra.", reply_markup=keyboard)
        
        # Check for Dragon Balls
        can_summon_shenron = Collezionabili().checkShenron(self.chatid)
        can_summon_porunga = Collezionabili().checkPorunga(self.chatid)
        
        if can_summon_shenron or can_summon_porunga:
            markup = types.InlineKeyboardMarkup()
            if can_summon_shenron:
                markup.add(types.InlineKeyboardButton("🐉 Evoca Shenron 🐉", callback_data="evoca_shenron"))
            if can_summon_porunga:
                markup.add(types.InlineKeyboardButton("🐲 Evoca Porunga 🐲", callback_data="evoca_porunga"))
            
            self.bot.send_message(self.target_id, "🔮 Hai riunito le Sfere del Drago! 🔮", reply_markup=markup)
    def handle_broadcast(self):
        message = self.message
        # Ottieni il messaggio da inviare
        messaggio = message.text.split('/broadcast')[1]

        # Invia il messaggio a tutti gli utenti del bot
        for utente in Utente().getUsers():
            try:
                msg = messaggio.replace('{nome_utente}',utente.nome)
                self.bot.send_message(utente.id_telegram, msg,parse_mode='markdown')
            except Exception as e:
                print("ERRORE",str(e))
        # Invia un messaggio di conferma all'utente che ha inviato il comando
        self.bot.reply_to(message, 'Messaggio inviato a tutti gli utenti')

    def handle_status(self, call=None):
        self.handle_info(call=call)

    def handle_web_panel_notice(self, call=None):
        """Invia l'avviso di accesso al pannello web con link univoco della durata di 10 minuti."""
        utente = Utente().getUtente(self.chatid)
        if not utente:
            if call:
                self.bot.answer_callback_query(call.id, "Utente non registrato!", show_alert=True)
            else:
                self.bot.reply_to(self.message, "Utente non registrato.")
            return

        # Genera il token permanente
        token, _ = generate_panel_token(self.chatid)
        
        base_url = getattr(settings, "WEB_BASE_URL", "http://localhost:5000")
        panel_url = f"{base_url}/panel?user_id={self.chatid}&token={token}"
        use_webapp = getattr(settings, "WEB_USE_WEBAPP", False)

        is_local = ("localhost" in base_url) or ("127.0.0.1" in base_url)

        markup = types.InlineKeyboardMarkup()
        if base_url.startswith("https://"):
            markup.add(types.InlineKeyboardButton("Accedi al pannello Dragon Ball", url=panel_url))
        elif not is_local:
            markup.add(types.InlineKeyboardButton("Accedi al pannello Dragon Ball", url=panel_url))
        else:
            markup = None

        msg = (
            "🌐 **Pannello Dragon Ball**\n"
            "Profilo e statistiche, equipaggiamento, fazione, mercato, dungeon, achievement, saghe e guide.\n"
            "Il link è personale e permanente: non condividerlo con altri."
        )

        if is_local:
            msg += f"\n\n🔗 **Accedi al tuo pannello:**\n{panel_url}\n\n_(Nota: Telegram non supporta i pulsanti per 'localhost'. Per abilitare il pulsante WebApp, imposta un URL pubblico HTTPS come ngrok o Cloudflare in settings.py)._"

        target_chat = call.message.chat.id if call else self.target_id
        if call:
            try:
                self.bot.answer_callback_query(call.id)
            except:
                pass

        try:
            if call:
                self.bot.send_message(target_chat, msg, parse_mode="Markdown", reply_markup=markup)
            else:
                self.bot.reply_to(self.message, msg, parse_mode="Markdown", reply_markup=markup)
        except Exception as e:
            # Fallback sicuro nel caso in cui Telegram rifiuti l'URL del pulsante
            fallback_msg = (
                "🌐 **Pannello Dragon Ball**\n"
                "Profilo e statistiche, equipaggiamento, fazione, mercato, dungeon, achievement, saghe e guide.\n"
                "Il link è personale e vale 10 minuti: non condividerlo.\n\n"
                f"🔗 **Accedi al tuo pannello:**\n{panel_url}"
            )
            self.bot.send_message(target_chat, fallback_msg, parse_mode="Markdown")

    def handle_web_menu(self, call=None):
        """Mostra il menu interattivo con pulsanti rapidi e tasto per il pannello web."""
        utente = Utente().getUtente(self.chatid)
        if not utente:
            self.bot.reply_to(self.message, "Utente non registrato.")
            return

        nome_display = utente.nome if utente.username is None else utente.username
        max_vita = 50 + ((utente.stat_vita or 0) * 10)
        max_aura = 60 + ((utente.stat_aura or 0) * 5)
        curr_vita = utente.vita if utente.vita is not None else 50
        curr_aura = utente.aura if utente.aura is not None else 60

        msg = f"🎮 **Pannello Rapido di {nome_display}** (Lv. {utente.livello})\n"
        msg += f"❤️ Vita: {curr_vita}/{max_vita} | ⚡ Aura: {curr_aura}/{max_aura}\n"
        msg += f"🫘 Fagioli: {utente.points or 0} | 💤 Riposo: {'Sì' if utente.is_resting else 'No'}\n\n"
        msg += "Scegli un'opzione o apri la dashboard web completa:"

        # Genera link web app permanente per il pulsante
        token, _ = generate_panel_token(self.chatid)
        base_url = getattr(settings, "WEB_BASE_URL", "http://localhost:5000")
        panel_url = f"{base_url}/panel?user_id={self.chatid}&token={token}"

        markup = types.InlineKeyboardMarkup()
        markup.row(types.InlineKeyboardButton("🧪 Pozioni", callback_data="web_pozioni"))
        markup.row(types.InlineKeyboardButton("🛏️ Riposa nella Kamehouse", callback_data="web_riposa"))
        markup.row(types.InlineKeyboardButton("🔄 Aggiorna", callback_data="web_refresh"))
        markup.row(
            types.InlineKeyboardButton("📊 Statistiche", callback_data="stat_menu"),
            types.InlineKeyboardButton("🎒 Equip", callback_data="web_equip")
        )
        markup.row(types.InlineKeyboardButton("❌ Chiudi", callback_data="web_close"))
        markup.row(
            types.InlineKeyboardButton("🏆 Titoli", callback_data="web_titoli"),
            types.InlineKeyboardButton("🎭 Skin", callback_data="web_skin")
        )
        markup.row(types.InlineKeyboardButton("🔥 Trasformazione", callback_data="trans_menu"))
        if base_url.startswith("https://"):
            markup.row(types.InlineKeyboardButton("🌐 Accedi al pannello Dragon Ball", url=panel_url))
        else:
            markup.row(types.InlineKeyboardButton("🌐 Accedi al pannello Dragon Ball ↗", callback_data="web_panel_open"))

        target_chat = call.message.chat.id if call else self.target_id
        if call:
            try:
                self.bot.edit_message_text(msg, target_chat, call.message.message_id, parse_mode="Markdown", reply_markup=markup)
                self.bot.answer_callback_query(call.id)
            except Exception:
                self.bot.send_message(target_chat, msg, parse_mode="Markdown", reply_markup=markup)
        else:
            self.bot.reply_to(self.message, msg, parse_mode="Markdown", reply_markup=markup)

    def handle_fazioni(self):
        from model import Fazione
        session = Database().Session()
        try:
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente: return
            
            fazioni = session.query(Fazione).all()
            if not fazioni:
                self.bot.reply_to(self.message, "Nessuna fazione disponibile al momento.")
                return

            msg = "🚩 **LISTA FAZIONI** 🚩\n\nAttenzione: La scelta della fazione è permanente per l'intera durata della stagione!\n\n"
            
            markup = types.InlineKeyboardMarkup()
            for f in fazioni:
                # Conta membri attuali
                count = session.query(Utente).filter_by(id_fazione=f.id).count()
                capacity_str = f"({count}/{f.max_members})"
                
                msg += f"🏅 **{f.nome}** {capacity_str}\n"
                if f.req_livello > 1:
                    msg += f"📊 Requisito: Lv. {f.req_livello}\n"
                msg += f"_{f.descrizione}_\n\n"
                
                # Regole per mostrare il pulsante "Unisciti"
                if not utente.id_fazione:
                    # Se la fazione è chiusa e non è una di quelle base, serve un invito (per ora gestiamo solo l'adesione se aperta o base)
                    can_join_visually = f.is_open or not f.is_custom
                    if can_join_visually and count < f.max_members:
                        markup.add(types.InlineKeyboardButton(f"Unisciti a {f.nome}", callback_data=f"join_fazione_{f.id}"))
            
            
            if not utente.id_fazione:
                msg += "\n💰 Puoi creare la tua fazione personalizzata (50 membri max) per **100.000 Fagioli**."
                markup.add(types.InlineKeyboardButton("➕ Crea Fazione", callback_data="faz_crea_info"))

            if utente.id_fazione:
                fazione_attuale = session.get(Fazione, utente.id_fazione)
                msg += f"✅ Sei già membro di: **{fazione_attuale.nome}**\nUsa /fazione per i dettagli."
                self.bot.reply_to(self.message, msg, parse_mode='Markdown')
            else:
                self.bot.reply_to(self.message, msg, reply_markup=markup, parse_mode='Markdown')
        finally:
            session.close()

    def handle_fazione(self):
        from model import Fazione
        session = Database().Session()
        try:
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente or not utente.id_fazione:
                self.handle_fazioni()
                return
            
            fazione = session.get(Fazione, utente.id_fazione)
            
            # Conta membri
            membri = session.query(Utente).filter_by(id_fazione=fazione.id).count()
            
            # Layout Premium (stile PG)
            msg = f"🚩 **{fazione.nome.upper()}** 🚩\n"
            msg += "╔" + "═" * 15 + "╗\n"
            msg += f"  _{fazione.descrizione}_\n"
            msg += "╚" + "═" * 15 + "╝\n\n"
            
            msg += f"🏆 Punteggio: **{fazione.punteggio}**\n"
            msg += f"👥 Membri: **{membri}/{fazione.max_members}**\n"
            if fazione.req_livello > 1:
                msg += f"📊 Requisito: **Lv. {fazione.req_livello}**\n"
            
            msg += f"\n🔓 Stato: **{'Aperta' if fazione.is_open else 'Privata'}**\n\n"
            msg += "✨ *Combatti nei Raid e Dungeon per la gloria della tua fazione!*"
            
            # Immagine di fallback se manca
            img_url = fazione.link_immagine if fazione.link_immagine else "https://i.imgur.com/M6X8jW0.png" # Banner di default
            
            markup = types.InlineKeyboardMarkup()
            markup.row(
                types.InlineKeyboardButton("📋 Lista Fazioni", callback_data="faz_lista"),
                types.InlineKeyboardButton("🏆 Classifica", callback_data="faz_classifica")
            )
            
            is_admin = Utente().isAdmin(utente)
            is_leader = fazione.is_custom and fazione.creator_id == utente.id_telegram
            
            if is_admin or is_leader:
                markup.row(
                    types.InlineKeyboardButton("⚙️ Impostazioni", callback_data="faz_settings"),
                    types.InlineKeyboardButton("🛠️ Gestione", callback_data="faz_gestione_info")
                )
            
            markup.row(types.InlineKeyboardButton("🏳️ Abbandona Fazione", callback_data="faz_abbandona_info"))

            if img_url:
                try:
                    self.bot.send_photo(self.target_id, img_url, caption=msg, reply_markup=markup, parse_mode='Markdown')
                except Exception as e:
                    print(f"Error sending faction image: {e}")
                    self.bot.reply_to(self.message, msg, reply_markup=markup, parse_mode='Markdown')
            else:
                self.bot.reply_to(self.message, msg, reply_markup=markup, parse_mode='Markdown')
        finally:
            session.close()

    def handle_classifica_fazioni(self):
        from model import Fazione
        session = Database().Session()
        try:
            fazioni = session.query(Fazione).order_by(Fazione.punteggio.desc()).all()
            if not fazioni:
                self.bot.reply_to(self.message, "Nessuna fazione disponibile.")
                return
                
            msg = "🏆 **CLASSIFICA FAZIONI** 🏆\n\n"
            for i, f in enumerate(fazioni):
                medaglia = "🥇" if i == 0 else "🥈" if i == 1 else "🥉" if i == 2 else "🎖"
                msg += f"{medaglia} **{f.nome}**: {f.punteggio} Punti\n"
                
            self.bot.reply_to(self.message, msg, parse_mode='Markdown')
        finally:
            session.close()

    def handle_crea_fazione(self):
        # /crea_fazione Nome
        parts = self.message.text.split()
        if len(parts) < 2:
            self.bot.reply_to(self.message, "⚠️ Inserisci un nome per la fazione! Uso: `/crea_fazione Nome`", parse_mode='Markdown')
            return
        
        nome_fazione = " ".join(parts[1:])
        if len(nome_fazione) > 32:
            self.bot.reply_to(self.message, "⚠️ Il nome della fazione non può superare i 32 caratteri.")
            return

        session = Database().Session()
        try:
            from model import Fazione
            # Check if name exists
            exists = session.query(Fazione).filter_by(nome=nome_fazione).first()
            if exists:
                self.bot.reply_to(self.message, "⚠️ Esiste già una fazione con questo nome!")
                return
            
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente: return
            
            if utente.id_fazione:
                self.bot.reply_to(self.message, "⚠️ Fai già parte di una fazione! Devi uscire prima di crearne una nuova.")
                return
            
            # COST: 100.000 Fagioli
            costo = 100000
            if utente.points < costo:
                self.bot.reply_to(self.message, f"⚠️ Non hai abbastanza Fagioli Zen! Crearne una costa **{costo}** 🫘.", parse_mode='Markdown')
                return
            
            # Create Faction
            nuova_f = Fazione(
                nome=nome_fazione,
                descrizione=f"Fazione fondata da {utente.nome}",
                is_custom=True,
                creator_id=utente.id_telegram,
                max_members=50
            )
            session.add(nuova_f)
            session.flush() # Get ID
            
            # Deduct points and Join
            utente.points -= costo
            utente.id_fazione = nuova_f.id
            session.commit()
            
            self.bot.reply_to(self.message, f"🎉 **FAZIONE CREATA!** 🎉\n\nTi sei unito alla fazione **{nome_fazione}** come Leader!\nOra puoi gestirla con i comandi:\n/desc_fazione\n/set_img_fazione\n/impostazioni_fazione\n/kick_fazione", parse_mode='Markdown')
        except Exception as e:
            print(f"Error creating fazione: {e}")
            session.rollback()
            self.bot.reply_to(self.message, "Errore durante la creazione della fazione.")
        finally:
            session.close()

    def handle_abbandona_fazione(self):
        session = Database().Session()
        try:
            from model import Fazione
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente or not utente.id_fazione:
                self.bot.reply_to(self.message, "Non fai parte di nessuna fazione!")
                return
            
            fazione = session.get(Fazione, utente.id_fazione)
            nome_f = fazione.nome
            
            # Se è il leader
            if fazione.creator_id == utente.id_telegram:
                # Cerca il membro con il livello più alto
                successore = session.query(Utente).filter(Utente.id_fazione == fazione.id, Utente.id_telegram != utente.id_telegram).order_by(Utente.livello.desc()).first()
                
                if successore:
                    fazione.creator_id = successore.id_telegram
                    self.bot.send_message(successore.id_telegram, f"👑 Il leader ha abbandonato la fazione **{nome_f}**. Essendo il membro con il livello più alto, sei stato nominato nuovo Leader!")
                else:
                    # Nessun altro membro, sciogli fazione (se custom)
                    if fazione.is_custom:
                        session.delete(fazione)
                        self.bot.reply_to(self.message, f"🏳️ Hai abbandonato la fazione **{nome_f}**. Essendo l'unico membro, la fazione è stata sciolta.")
                    else:
                        # Fazione base, non si scioglie
                        pass

            utente.id_fazione = None
            session.commit()
            self.bot.reply_to(self.message, f"🏳️ Hai abbandonato la fazione **{nome_f}**.")
        except Exception as e:
            print(f"Error leaving fazione: {e}")
            session.rollback()
            self.bot.reply_to(self.message, "Errore durante l'uscita dalla fazione.")
        finally:
            session.close()

    def handle_kick_fazione(self):
        # /kick_fazione @utente
        parts = self.message.text.split()
        if len(parts) < 2:
            self.bot.reply_to(self.message, "⚠️ Specifica l'utente da cacciare! Uso: `/kick_fazione @utente`", parse_mode='Markdown')
            return
        
        target_username = parts[1].replace("@", "")
        session = Database().Session()
        try:
            from model import Fazione
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente or not utente.id_fazione: return
            
            fazione = session.get(Fazione, utente.id_fazione)
            
            is_admin = Utente().isAdmin(utente)
            is_leader = fazione.is_custom and fazione.creator_id == utente.id_telegram
            
            if not is_admin and not is_leader:
                if not fazione.is_custom:
                    self.bot.reply_to(self.message, "⚠️ Le Fazioni Base non possono essere modificate dai membri. Solo l'Admin può farlo!")
                else:
                    self.bot.reply_to(self.message, "⚠️ Solo il Leader può cacciare i membri!")
                return
            
            target = session.query(Utente).filter_by(username=target_username).first()
            if not target or target.id_fazione != fazione.id:
                self.bot.reply_to(self.message, "⚠️ Utente non trovato o non appartiene alla tua fazione.")
                return
            
            if target.id_telegram == utente.id_telegram:
                self.bot.reply_to(self.message, "⚠️ Non puoi cacciarti da solo! Usa /abbandona_fazione.")
                return
            
            target.id_fazione = None
            session.commit()
            self.bot.reply_to(self.message, f"👢 Hai cacciato @{target_username} dalla fazione!")
            self.bot.send_message(target.id_telegram, f"👢 Sei stato cacciato dalla fazione **{fazione.nome}**.")
        except Exception as e:
            print(f"Error kicking from fazione: {e}")
            session.rollback()
            self.bot.reply_to(self.message, "Errore durante l'operazione.")
        finally:
            session.close()

    def handle_desc_fazione(self):
        # /desc_fazione Nuova descrizione
        parts = self.message.text.split()
        if len(parts) < 2:
            self.bot.reply_to(self.message, "⚠️ Inserisci la nuova descrizione! Uso: `/desc_fazione Testo...`", parse_mode='Markdown')
            return
        
        new_desc = " ".join(parts[1:])
        if len(new_desc) > 128:
            self.bot.reply_to(self.message, "⚠️ La descrizione non può superare i 128 caratteri.")
            return

        session = Database().Session()
        try:
            from model import Fazione
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente or not utente.id_fazione: return
            
            fazione = session.get(Fazione, utente.id_fazione)
            
            is_admin = Utente().isAdmin(utente)
            is_leader = fazione.is_custom and fazione.creator_id == utente.id_telegram
            
            if not is_admin and not is_leader:
                if not fazione.is_custom:
                    self.bot.reply_to(self.message, "⚠️ Le Fazioni Base non possono essere modificate dai membri. Solo l'Admin può farlo!")
                else:
                    self.bot.reply_to(self.message, "⚠️ Solo il Leader può modificare la fazione!")
                return
            
            fazione.descrizione = new_desc
            session.commit()
            self.bot.reply_to(self.message, "📝 Descrizione aggiornata con successo!")
        finally:
            session.close()

    def handle_set_img_fazione(self):
        # /set_img_fazione URL
        parts = self.message.text.split()
        if len(parts) < 2:
            self.bot.reply_to(self.message, "⚠️ Inserisci l'URL dell'immagine! Uso: `/set_img_fazione https://...`", parse_mode='Markdown')
            return
        
        url = parts[1]
        session = Database().Session()
        try:
            from model import Fazione
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente or not utente.id_fazione: return
            
            fazione = session.get(Fazione, utente.id_fazione)
            
            is_admin = Utente().isAdmin(utente)
            is_leader = fazione.is_custom and fazione.creator_id == utente.id_telegram
            
            if not is_admin and not is_leader:
                if not fazione.is_custom:
                    self.bot.reply_to(self.message, "⚠️ Le Fazioni Base non possono essere modificate dai membri. Solo l'Admin può farlo!")
                else:
                    self.bot.reply_to(self.message, "⚠️ Solo il Leader può modificare la fazione!")
                return
            
            fazione.link_immagine = url
            session.commit()
            self.bot.reply_to(self.message, "🖼️ Immagine della fazione aggiornata!")
        finally:
            session.close()

    def handle_impostazioni_fazione(self):
        session = Database().Session()
        try:
            from model import Fazione
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente or not utente.id_fazione:
                self.bot.reply_to(self.message, "Non fai parte di nessuna fazione!")
                return
            
            fazione = session.get(Fazione, utente.id_fazione)
            
            is_admin = Utente().isAdmin(utente)
            is_leader = fazione.is_custom and fazione.creator_id == utente.id_telegram
            
            if not is_admin and not is_leader:
                if not fazione.is_custom:
                    self.bot.reply_to(self.message, "⚠️ Le Fazioni Base non possono essere modificate dai membri. Solo l'Admin può farlo!")
                else:
                    self.bot.reply_to(self.message, "⚠️ Solo il Leader può modificare queste impostazioni!")
                return
            
            msg = f"⚙️ **IMPOSTAZIONI FAZIONE: {fazione.nome}** ⚙️\n\n"
            msg += f"🔓 Stato: {'Aperta ✅' if fazione.is_open else 'Privata 🔒'}\n"
            msg += f"📊 Livello Minimo: {fazione.req_livello}\n\n"
            msg += "Scegli cosa modificare:"
            
            markup = types.InlineKeyboardMarkup()
            toggle_text = "Rendi PRIVATA 🔒" if fazione.is_open else "Rendi APERTA ✅"
            markup.row(types.InlineKeyboardButton(toggle_text, callback_data=f"faz_toggle_open_{fazione.id}"))
            markup.row(types.InlineKeyboardButton("Set Livello Minimo 📊", callback_data=f"faz_set_lv_{fazione.id}"))
            
            self.bot.reply_to(self.message, msg, reply_markup=markup, parse_mode='Markdown')
        finally:
            session.close()

    def handle_set_fazione_livello(self):
        # /set_fazione_livello <numero>
        parts = self.message.text.split()
        if len(parts) < 2:
            self.bot.reply_to(self.message, "⚠️ Specifica il livello minimo! Uso: `/set_fazione_livello 20`", parse_mode='Markdown')
            return
        
        try:
            nuovo_lv = int(parts[1])
        except:
            self.bot.reply_to(self.message, "⚠️ Inserisci un numero valido.")
            return

        session = Database().Session()
        try:
            from model import Fazione
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente or not utente.id_fazione: return
            
            fazione = session.get(Fazione, utente.id_fazione)
            
            is_admin = Utente().isAdmin(utente)
            is_leader = fazione.is_custom and fazione.creator_id == utente.id_telegram
            
            if not is_admin and not is_leader:
                if not fazione.is_custom:
                    self.bot.reply_to(self.message, "⚠️ Le Fazioni Base non possono essere modificate dai membri. Solo l'Admin può farlo!")
                else:
                    self.bot.reply_to(self.message, "⚠️ Solo il Leader può modificare questa impostazione!")
                return
            
            fazione.req_livello = nuovo_lv
            session.commit()
            self.bot.reply_to(self.message, f"📊 Livello minimo richiesto impostato a: **{nuovo_lv}**!", parse_mode='Markdown')
        finally:
            session.close()

    def clean_inactive_factions(self):
        """Disbands custom factions where the leader has been inactive for > 30 days."""
        from datetime import datetime, timedelta
        session = Database().Session()
        try:
            from model import Fazione
            limit_date = datetime.now() - timedelta(days=30)
            
            # Find custom factions
            fazioni_custom = session.query(Fazione).filter_by(is_custom=True).all()
            for f in fazioni_custom:
                leader = session.query(Utente).filter_by(id_telegram=f.creator_id).first()
                if not leader or (leader.last_active and leader.last_active < limit_date):
                    nome_f = f.nome
                    # Free members
                    members = session.query(Utente).filter_by(id_fazione=f.id).all()
                    for m in members:
                        m.id_fazione = None
                        try:
                            self.bot.send_message(m.id_telegram, f"🏳️ La fazione **{nome_f}** è stata sciolta a causa dell'inattività prolungata del Leader.")
                        except: pass
                    session.delete(f)
            session.commit()
        except Exception as e:
            print(f"Error cleaning inactive factions: {e}")
            session.rollback()
        finally:
            session.close()

    def handle_end_faction_season(self):
        # Admin command to distribute rewards and reset points
        session = Database().Session()
        try:
            from model import Fazione
            fazioni = session.query(Fazione).order_by(Fazione.punteggio.desc()).all()
            if not fazioni:
                self.bot.reply_to(self.message, "Nessuna fazione attiva.")
                return
            
            winning_faction = fazioni[0]
            if winning_faction.punteggio == 0:
                self.bot.reply_to(self.message, "Nessuna fazione ha segnato punti. Stagione resettata senza vincitori.")
            else:
                # Distribute rewards
                members = session.query(Utente).filter_by(id_fazione=winning_faction.id).all()
                reward_fagioli = 5000
                reward_exp = 2000
                
                for member in members:
                    member.points += reward_fagioli
                    member.exp += reward_exp
                
                # Broadcast winner
                msg = f"🎉 **LA STAGIONE DELLE FAZIONI È TERMINATA!** 🎉\n\n"
                msg += f"La vittoria va a: **{winning_faction.nome}** (con {winning_faction.punteggio} punti)!\n\n"
                msg += f"Tutti i membri della fazione vincitrice hanno ricevuto:\n"
                msg += f"💰 +{reward_fagioli} Fagioli Zen\n✨ +{reward_exp} XP\n\n"
                msg += "I punteggi sono stati ripristinati. Lottate per la gloria nella prossima stagione!"
                
                # Send to main group
                self.bot.send_message(Tecnologia_GRUPPO, msg, parse_mode='Markdown')
            
            # Reset Points
            for f in fazioni:
                f.punteggio = 0
            session.commit()
            self.bot.reply_to(self.message, "Stagione fazione resettata con successo. Premi accreditati se applicabile.")
            
        except Exception as e:
            print(f"Error ending faction season: {e}")
            session.rollback()
            self.bot.reply_to(self.message, "Si è verificato un errore durante la chiusura stagionale delle fazioni.")
        finally:
            session.close()

    def handle_set_saga_active(self, call, cat_id):
        user_id = call.from_user.id
        session = Database().Session()
        try:
            import json
            
            category = session.get(AchievementCategory, cat_id)
            if not category:
                self.bot.answer_callback_query(call.id, "Saga non trovata.")
                return

            utente = session.query(Utente).filter_by(id_telegram=user_id).first()
            if not utente: return

            # Validation (Already done in UI, but double check)
            # ... (threshold check logic could be repeated here for security)
            
            # Update misc_data
            misc = {}
            if utente.misc_data:
                try: misc = json.loads(utente.misc_data)
                except: pass
            
            misc["active_saga_override"] = category.nome
            utente.misc_data = json.dumps(misc)
            session.commit()
            
            self.bot.answer_callback_query(call.id, f"Saga impostata: {category.nome}")
            
            # Refresh formatting? Or just alert.
            # Let's refresh to show the "📍" icon update
            self.handle_saga(call)
            
        except Exception as e:
            print(f"Error set active: {e}")
            self.bot.answer_callback_query(call.id, "Errore durante il cambio saga.")
        finally:
            session.close()

    def handle_saga(self, call=None):
        # /saga command - Show categories
        # Supports call=CallbackQuery for "Back" button to edit message
        user_id = self.chatid
        if call:
            user_id = call.from_user.id
            
        session = Database().Session()
        try:
            import json

            categories = session.query(AchievementCategory).all() # Should order by something? ID is chronological usually
            if not categories:
                if call:
                    self.bot.answer_callback_query(call.id, "📭 Nessun obiettivo saga configurato.")
                else:
                    self.bot.reply_to(self.message, "📭 Nessun obiettivo saga configurato.")
                return
            
            utente = session.query(Utente).filter_by(id_telegram=user_id).first()
            if not utente: return # Should not happen

            # 1. Determine User Saga State
            # Map Levels to Sagas (Approximate)
            # 1-19: Earth Sagas (1, 2, 3)
            # 20-25: Saiyan (4)
            # 26-35: Freezer (5)
            # 36-39: Garlic (6)
            # 40-49: Androids (7)
            # 50-54: 4 Galaxies (8)
            # 55-59: High School (9)
            # 60-70: Majin Bu (10)
            
            # Sagas ID map (Assuming add_all_sagas inserted them sequentially or check via Name)
            # Better to use name-based mapping or dynamic check
            
            # Simple Logic: Saga is unlocked if (User Lv >= Saga Min Lv) OR (User Lv is High enough to have passed it)
            # We can hardcode the threshold for now as defined in Plan
            saga_thresholds = {
                "Saga di Pilaf": 1,
                "Saga del 21° Torneo Tenkaichi": 5,
                "Saga del Red Ribbon": 10,
                "Saga di Karin": 15,
                "Saga del 22° Torneo Tenkaichi": 20,
                "Saga del Grande Mago Piccolo": 25,
                "Saga del 23° Torneo Tenkaichi": 30,
                "Saga dei Saiyan": 35,
                "Saga di Freezer": 45,
                "Saga di Garlic Jr.": 50,
                "Saga degli Androidi": 55,
                "Saga di Cell": 60,
                "Saga del Torneo delle Quattro Galassie": 65,
                "Saga della High School": 70,
                "Saga di Majin Bu": 75,
                # GT Sagas
                "Saga delle Sfere Nere": 85,
                "Saga di Baby": 90,
                "Saga di Super 17": 95,
                "Saga dei Draghi Malvagi": 100,
                # DBS Sagas
                "Saga della Battaglia degli Dei": 105,
                "Saga della Resurrezione di 'F'": 110,
                "Saga dell'Universo 6": 115,
                "Saga di Trunks del Futuro": 120,
                "Saga della Sopravvivenza dell'Universo": 125,
                "Saga di Broly": 130,
                "Saga dei Prigionieri della Pattuglia Galattica": 135,
                "Saga di Granolah, il sopravvissuto": 140,
                "Saga dei Supereroi": 145
            }
            
            # Get User Active Saga Override & Completed Dungeons
            active_override = None
            completed_dgs = set()
            if utente.misc_data:
                try:
                    misc = json.loads(utente.misc_data)
                    active_override = misc.get("active_saga_override")
                    completed_dgs = set(misc.get("completed_dungeons", []))
                except: pass

            saga_prev_dungeon = {
                "Saga del 21° Torneo Tenkaichi": "pilaf",
                "Saga del Red Ribbon": "tenkaichi21",
                "Saga del 22° Torneo Tenkaichi": "red_ribbon",
                "Saga del Grande Mago Piccolo": "tenkaichi22",
                "Saga del 23° Torneo Tenkaichi": "piccolo_daimao",
                "Saga dei Saiyan": "tenkaichi23",
                "Saga di Freezer": "vegeta",
                "Saga di Garlic Jr.": "freezer",
                "Saga degli Androidi": "garlic_jr",
                "Saga di Cell": "garlic_jr",
                "Saga del Torneo delle Quattro Galassie": "androidi_cell",
                "Saga di Majin Bu": "quattro_galassie",
                "Saga delle Sfere Nere": "majin_bu",
                "Saga di Baby": "gt_stelle_nere",
                "Saga di Super 17": "gt_baby",
                "Saga dei Draghi Malvagi": "gt_super17",
                "Saga della Battaglia degli Dei": "gt_draghi_malvagi",
                "Saga della Resurrezione di 'F'": "super_beerus",
                "Saga dell'Universo 6": "super_golden_f",
                "Saga di Trunks del Futuro": "super_u6",
                "Saga della Sopravvivenza dell'Universo": "super_black",
                "Saga di Broly": "super_top",
            }

            # Sort categories by threshold to ensure correct display order
            categories = sorted(categories, key=lambda c: saga_thresholds.get(c.nome, 999))

            msg = "🏆 **I TUOI OBIETTIVI SAGA**\n\n"
            msg += f"Livello Attuale: {utente.livello}\n"
            if active_override:
                msg += f"🔖 **Saga Selezionata**: {active_override}\n"
            msg += "\nSeleziona una saga per vedere gli obiettivi o impostarla come attiva:\n"
            
            markup = types.InlineKeyboardMarkup()
            
            # Filter Sagas
            first_locked_shown = False
            for cat in categories:
                threshold = saga_thresholds.get(cat.nome, 999)
                req_prev_dg = saga_prev_dungeon.get(cat.nome)
                is_unlocked = (utente.livello >= threshold) or (req_prev_dg in completed_dgs)
                
                status_icon = "🔒"
                if is_unlocked:
                    status_icon = "✅"
                    if active_override == cat.nome:
                         status_icon = "📍" # Current Selected
                
                # Show only unlocked or next one?
                # Show all but locked ones have "locked" behavior or just symbol
                # User wants to see them but maybe not interact deeply if locked? 
                # Let's show all but mark them.

                if is_unlocked:
                    markup.add(types.InlineKeyboardButton(f"{status_icon} {cat.nome}", callback_data=f"saga_detail_{cat.id}"))
                elif not first_locked_shown:
                    # Show the first locked saga as Preview
                    markup.add(types.InlineKeyboardButton(f"🔒 {cat.nome} (Anteprima)", callback_data=f"saga_detail_{cat.id}"))
                    first_locked_shown = True
            
            if len(markup.keyboard) == 0:
                 markup.add(types.InlineKeyboardButton("🔒 Nessuna Saga Sbloccata (Livello troppo basso)", callback_data="none"))
            
            markup.add(types.InlineKeyboardButton("🔙 Ritorna al Profilo", callback_data="profilo_menu"))

            if call:
                try:
                    if call.message.content_type == 'photo':
                        self.bot.edit_message_caption(msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown', reply_markup=markup)
                    else:
                        self.bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown', reply_markup=markup)
                except:
                    self.bot.send_message(self.target_id, msg, parse_mode='Markdown', reply_markup=markup)
            else:
                 self.bot.reply_to(self.message, msg, parse_mode='Markdown', reply_markup=markup)

        except Exception as e:
            print(f"Error in handle_saga: {e}")
            self.bot.reply_to(self.message, "Errore caricamento saghe.")
        finally:
            session.close()

    def handle_saga_detail(self, call, cat_id):
        # Handles the "inner" view of a saga
        # Options: "View Objectives" | "Set as Active"
        session = Database().Session()
        try:
            category = session.get(AchievementCategory, cat_id)
            if not category: return
            
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("📜 Vedi Obiettivi", callback_data=f"saga_cat_{cat_id}"))
            
            # --- Activation Protection ---
            # 1. Check Threshold again
            user_id = call.from_user.id
            utente = session.query(Utente).filter_by(id_telegram=user_id).first()
            
            # Hardcoded Thresholds re-import or redefine (Simplified: fetch from somewhere or re-define)
            # Re-defining locally for safety and speed (Optimally should be in a shared config/method)
            saga_thresholds = {
                "Saga di Pilaf": 1,
                "Saga del 21° Torneo Tenkaichi": 5,
                "Saga del Red Ribbon": 10,
                "Saga di Karin": 15,
                "Saga del 22° Torneo Tenkaichi": 20,
                "Saga del Grande Mago Piccolo": 25,
                "Saga del 23° Torneo Tenkaichi": 30,
                "Saga dei Saiyan": 35,
                "Saga di Freezer": 45,
                "Saga di Garlic Jr.": 50,
                "Saga degli Androidi": 55,
                "Saga di Cell": 60,
                "Saga del Torneo delle Quattro Galassie": 65,
                "Saga della High School": 70,
                "Saga di Majin Bu": 75,
                # GT Sagas
                "Saga delle Sfere Nere": 85,
                "Saga di Baby": 90,
                "Saga di Super 17": 95,
                "Saga dei Draghi Malvagi": 100,
                # DBS Sagas
                "Saga della Battaglia degli Dei": 105,
                "Saga della Resurrezione di 'F'": 110,
                "Saga dell'Universo 6": 115,
                "Saga di Trunks del Futuro": 120,
                "Saga della Sopravvivenza dell'Universo": 125,
                "Saga di Broly": 130,
                "Saga dei Prigionieri della Pattuglia Galattica": 135,
                "Saga di Granolah, il sopravvissuto": 140,
                "Saga dei Supereroi": 145
            }
            
            threshold = saga_thresholds.get(category.nome, 999)
            is_unlocked = utente.livello >= threshold
            is_admin = Utente().isAdmin(utente)
            
            # Show "Set Active" ONLY if Admin (Users follow auto-progression)
            if is_admin:
                markup.add(types.InlineKeyboardButton("📌 Imposta come Saga Attiva (Admin)", callback_data=f"saga_set_active_{cat_id}"))
            
            markup.add(types.InlineKeyboardButton("⬅️ Indietro", callback_data="saga_back"))
            
            msg = f"**{category.nome}**\n\n{category.descrizione}\n\nCosa vuoi fare?"
            self.bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown', reply_markup=markup)
            
            
        except Exception as e:
            print(e)
            pass
        finally:
            session.close()

    def handle_choose_character_v2(self, call=None):
        """
        Shows the character selection menu.
        Filters characters based on User's Collection (UserCharacter table).
        """
        session = Database().Session()
        try:
            user_id = self.chatid
            if call:
                user_id = call.from_user.id

            utente = session.query(Utente).filter_by(id_telegram=user_id).first()
            if not utente:
                return

            # Join Livello with UserCharacter to get only unlocked characters
            unlocked_livelli = session.query(Livello).join(
                UserCharacter, UserCharacter.character_name == Livello.nome
            ).filter(UserCharacter.user_id == user_id).order_by(Livello.livello).all()
            
            # Fallback: If for some reason collection is empty (shouldn't be), show Level 1 starters
            if not unlocked_livelli:
                unlocked_livelli = session.query(Livello).filter(Livello.is_starter == True).all()

            markup = types.InlineKeyboardMarkup()
            row = []
            
            for lv in unlocked_livelli:
                btn_text = f"{lv.nome}"
                if utente.livello_selezionato == lv.id:
                    btn_text = f"✅ {lv.nome}"
                    
                button = types.InlineKeyboardButton(btn_text, callback_data=f"set_char_{lv.id}")
                row.append(button)
                
                if len(row) == 2:
                    markup.row(*row)
                    row = []

            if row:
                markup.row(*row)
                
            markup.row(types.InlineKeyboardButton("⬅️ Indietro", callback_data="main_menu"))

            msg_text = "👤 **Scegli il tuo Personaggio**\nSeleziona il guerriero con cui vuoi combattere:"
            
            if call:
                try:
                    if call.message.content_type == 'photo':
                        self.bot.edit_message_caption(msg_text, call.message.chat.id, call.message.message_id, parse_mode='Markdown', reply_markup=markup)
                    else:
                        self.bot.edit_message_text(msg_text, call.message.chat.id, call.message.message_id, parse_mode='Markdown', reply_markup=markup)
                except Exception as e:
                    if "message is not modified" not in str(e):
                        print(f"Error editing message in handle_choose_character_v2: {e}")
            else:
                self.bot.reply_to(self.message, msg_text, parse_mode='Markdown', reply_markup=markup)

        except Exception as e:
            print(f"Error handle_choose_character_v2: {e}")
            if call:
                self.bot.answer_callback_query(call.id, "Errore caricamento personaggi.")
            else:
                self.bot.reply_to(self.message, "Errore nel caricamento dei personaggi.")
        finally:
            session.close()

    def handle_pass(self):
        SagaPassHandler(self.bot, self.message, self.chatid).handle_pass()

    def handle_kamehouse(self):
        """Interactive Kame House menu with recovery info and sub-menus."""
        session = Database().Session()
        try:
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente:
                self.bot.reply_to(self.message, "Utente non trovato.")
                return

            # Check if user is transformed
            curr_lv = session.get(Livello, utente.livello_selezionato)
            if curr_lv and curr_lv.is_transformation:
                self.bot.reply_to(self.message, "❌ Non puoi entrare nella Kame House mentre sei trasformato! Torna alla forma base prima di riposare.")
                return

            img_kame = "https://mir-s3-cdn-cf.behance.net/project_modules/1400/dd0c0a69578469.5b864c07b31c9.jpg"
            
            max_vita = 50 + ((utente.stat_vita or 0) * 10)
            max_aura = 60 + ((utente.stat_aura or 0) * 5)
            
            if not utente.is_resting:
                utente.is_resting = True
                session.commit()
                msg = "🐢 **BENVENUTO ALLA KAME HOUSE!** 🐢\n\n"
                msg += "Maestro Muten ti ha accolto! Qui puoi riposare e recuperare le tue forze.\n\n"
                msg += f"❤️ **Vita**: {utente.vita}/{max_vita}\n"
                msg += f"💙 **Aura**: {utente.aura}/{max_aura}\n\n"
                msg += "⏱ _Recupererai 2 HP e 2 Aura ogni minuto._"
            else:
                msg = "🏠 **SEI NELLA KAME HOUSE** 🏠\n\n"
                msg += "Ti stai riposando beatamente...\n\n"
                msg += f"❤️ **Vita**: {utente.vita}/{max_vita}\n"
                msg += f"💙 **Aura**: {utente.aura}/{max_aura}\n\n"
                msg += "😴 _Torna tra poco per vedere i progressi!_"

            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🤝 Scambia Sfere", callback_data="trade_start"))
            markup.add(types.InlineKeyboardButton("🚪 Esci dalla Kame House", callback_data="leave_kamehouse"))
            
            try:
                self.bot.send_photo(self.target_id, img_kame, caption=msg, parse_mode='Markdown', reply_markup=markup)
            except Exception as e_img:
                print(f"Error sending Kame House photo: {e_img}")
                self.bot.send_message(self.target_id, msg, parse_mode='Markdown', reply_markup=markup)

        except Exception as e:
            print(f"Error in handle_kamehouse: {e}")
            self.bot.reply_to(self.message, "Errore durante l'accesso alla Kame House.")
        finally:
            session.close()

    def handle_scambia_sfera(self):
        """Directly gifts a specific Dragon Ball to another user via command."""
        session = Database().Session()
        try:
            # Command format: /gift @user Sfera 1
            text = self.message.text
            parts = text.split()
            if len(parts) < 3:
                self.bot.reply_to(self.message, "⚠️ Uso: `/scambia_sfera @username NomeSfera`\n(es: `/scambia_sfera @lupin Shenron 1`)")
                return

            target_username = parts[1]
            sphere_query = " ".join(parts[2:])

            # Find target
            if not target_username.startswith("@"): target_username = "@" + target_username
            target = session.query(Utente).filter(Utente.username.ilike(target_username)).first()
            if not target:
                self.bot.reply_to(self.message, f"❌ Utente {target_username} non trovato.")
                return

            # Find sphere in sender inventory
            sphere_item = session.query(Collezionabili).filter(
                Collezionabili.id_telegram == str(self.chatid),
                Collezionabili.oggetto.ilike(f"%{sphere_query}%"),
                Collezionabili.data_utilizzo == None
            ).first()

            if not sphere_item:
                self.bot.reply_to(self.message, f"❌ Non possiedi '{sphere_query}'.")
                return

            # Transfer
            sphere_item.id_telegram = str(target.id_telegram)
            session.commit()
            self.bot.reply_to(self.message, f"🎁 Hai regalato **{sphere_item.oggetto}** a {target.username}!")
            try:
                self.bot.send_message(target.id_telegram, f"🎁 Hai ricevuto **{sphere_item.oggetto}** da {self.message.from_user.first_name}!")
            except: pass

        except Exception as e:
            print(f"Error in handle_scambia_sfera: {e}")
            self.bot.reply_to(self.message, "❌ Errore durante il regalo.")
        finally:
            session.close()

    def handle_scambia(self, target_username=None):
        """Interactive trading: prompts for sphere selection if users are in Kame House."""
        session = Database().Session()
        try:
            utente_sender = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente_sender or not utente_sender.is_resting:
                self.bot.reply_to(self.message, "⚠️ Puoi scambiare sfere solo se sei all'interno della **Kame House**!", parse_mode='Markdown')
                return

            # Identify target
            target_user = None
            if self.message.reply_to_message:
                target_user = session.query(Utente).filter_by(id_telegram=self.message.reply_to_message.from_user.id).first()
            elif target_username:
                if not target_username.startswith("@"):
                    target_username = "@" + target_username
                target_user = session.query(Utente).filter(Utente.username.ilike(target_username)).first()
            
            if not target_user:
                if not target_username:
                    msg = self.bot.reply_to(self.message, "🤝 Con chi vuoi scambiare? Rispondi a un suo messaggio o scrivi il suo @username:")
                    self.bot.register_next_step_handler(msg, self._handle_scambia_step2)
                    return
                else:
                    self.bot.reply_to(self.message, f"❌ Utente {target_username} non trovato.")
                    return

            if not target_user.is_resting:
                self.bot.reply_to(self.message, f"⚠️ {target_user.username} non è nella Kame House! Entrambi dovete essere lì per scambiare.")
                return

            if str(target_user.id_telegram) == str(self.chatid):
                self.bot.reply_to(self.message, "🤔 Non puoi scambiare con te stesso!")
                return

            spheres = session.query(Collezionabili).filter(
                Collezionabili.id_telegram == str(self.chatid),
                Collezionabili.oggetto.like('La Sfera del Drago%'),
                Collezionabili.data_utilizzo == None
            ).all()

            if not spheres:
                self.bot.reply_to(self.message, "❌ Non hai Sfere del Drago da scambiare!")
                return

            markup = types.InlineKeyboardMarkup()
            unique_spheres = {}
            for s in spheres:
                unique_spheres[s.oggetto] = unique_spheres.get(s.oggetto, 0) + 1
            
            tradeable_found = False
            for s_name, count in unique_spheres.items():
                if count >= 2:
                    tradeable_found = True
                    short_name = s_name.replace("La Sfera del Drago ", "")
                    code = "SH" if "Shenron" in s_name else "PO"
                    code += s_name[-1]
                    markup.add(types.InlineKeyboardButton(f"🎁 {short_name} (doppia x{count})", callback_data=f"tr_sel|{code}|{target_user.id_telegram}"))
            
            if not tradeable_found:
                self.bot.reply_to(self.message, "❌ Non hai **doppioni** di Sfere del Drago da scambiare (devi averne almeno 2 dello stesso tipo)!", parse_mode='Markdown')
                return

            markup.add(types.InlineKeyboardButton("❌ Annulla", callback_data="tr_den"))
            self.bot.reply_to(self.message, f"🤝 **PROPOSTA SCAMBIO PER {target_user.username}**\n\nSeleziona il **doppione** che vuoi offrire:", parse_mode='Markdown', reply_markup=markup)

        except Exception as e:
            print(f"Error in handle_scambia: {e}")
            self.bot.reply_to(self.message, "❌ Errore tecnico durante lo scambio.")
        finally:
            session.close()

    def _handle_scambia_step2(self, message):
        self.message = message
        text = message.text.strip()
        if text.startswith("@"):
            self.handle_scambia(target_username=text)

    def handle_dungeon(self, call=None):
        user_id = self.chatid
        session = Database().Session()
        try:
            # 1. Check for active group dungeon
            active_dg = session.query(ActiveDungeon).filter_by(is_active=True).first()
            if not active_dg:
                is_admin = Utente().isAdmin(Utente().getUtente(user_id))
                if is_admin:
                    # Provide spawn list directly for admin
                    session.close()
                    return self.handle_spawn_dungeon()
                
                msg = "🏰 **SISTEMA DUNGEON** 🏰\n\nIl portale è chiuso. Un Admin deve attivare la sfida!"
                
                if call:
                    try:
                        if call.message.content_type == 'photo':
                            self.bot.edit_message_caption(msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
                        else:
                            self.bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
                    except:
                        self.bot.send_message(self.target_id, msg, parse_mode='Markdown')
                else: self.bot.send_message(self.target_id, msg, parse_mode='Markdown')
                return

            # 2. Check if user is already a participant
            participant = session.query(DungeonParticipant).filter_by(active_dungeon_id=active_dg.id, user_id=user_id).first()
            
            if participant:
                if not participant.is_alive:
                    self.bot.answer_callback_query(call.id if call else None, "💀 Sei esausto e non puoi più combattere in questo Dungeon.", show_alert=True)
                    return
                # Show battlefield with personal focus if requested
                self._show_group_dungeon_battle(active_dg, session, call, participant_viewing=participant)
            else:
                # User wants to join
                dungeon = session.get(Dungeon, active_dg.dungeon_id)
                msg = f"🏰 **EVENTO DUNGEON: {dungeon.nome}** 🏰\n\n"
                msg += f"{dungeon.descrizione}\n\n"
                msg += f"📍 Stanza Attuale: {active_dg.stanza_attuale} / {dungeon.num_stanze}\n"
                msg += f"⚠️ Entrare costa 1 **Chiave del Dungeon**.\n"
                
                markup = types.InlineKeyboardMarkup()
                if active_dg.is_open:
                    markup.add(types.InlineKeyboardButton("🔑 Usa Chiave ed Entra", callback_data=f"dg_join_{active_dg.id}"))
                else:
                    msg += "\n🔒 Le iscrizioni sono chiuse per questo dungeon."
                
                if call:
                    try:
                        if call.message.content_type == 'photo':
                            self.bot.edit_message_caption(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
                        else:
                            self.bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
                    except:
                        self.bot.send_message(self.target_id, msg, reply_markup=markup, parse_mode='Markdown')
                else: self.bot.send_message(self.target_id, msg, reply_markup=markup, parse_mode='Markdown')
        
        except Exception as e:
            print(f"Error in handle_dungeon: {e}")
        finally:
            session.close()

    def handle_spawn_dungeon(self):
        user_id = self.chatid
        if not Utente().isAdmin(Utente().getUtente(user_id)):
            return

        session = Database().Session()
        try:
            # Check for existing active dungeon
            if session.query(ActiveDungeon).filter_by(is_active=True).first():
                self.bot.reply_to(self.message, "❌ C'è già un Dungeon attivo!")
                return

            dungeons = session.query(Dungeon).all()
            if not dungeons:
                self._seed_dungeons(session)
                dungeons = session.query(Dungeon).all()

            msg = "🛠 **ADMIN: SPAWN DUNGEON** 🛠\nSeleziona il dungeon da aprire al gruppo:"
            markup = types.InlineKeyboardMarkup()
            for d in dungeons:
                markup.add(types.InlineKeyboardButton(f"🚩 {d.nome}", callback_data=f"dg_spawn_id_{d.id}"))
            
            self.bot.send_message(self.target_id, msg, reply_markup=markup, parse_mode='Markdown')
        finally:
            session.close()

    def _seed_dungeons(self, session):
        # Initial seeding of dungeons if empty
        d1 = Dungeon(
            nome="Torre di Karin", 
            descrizione="Un addestramento per scalatori. Nemici semplici.",
            livello_richiesto=1,
            num_stanze=3,
            ricompensa_wumpa=200,
            ricompensa_exp=100,
            difficolta=0.8
        )
        d2 = Dungeon(
            nome="Palazzo del Supremo", 
            descrizione="Sfida la gravità e i servitori del Supremo.",
            livello_richiesto=15,
            num_stanze=5,
            ricompensa_wumpa=500,
            ricompensa_exp=250,
            difficolta=1.2
        )
        session.add_all([d1, d2])
        session.commit()

    def _show_group_dungeon_battle(self, active_dg, session, call=None, participant_viewing=None):
        dungeon = session.get(Dungeon, active_dg.dungeon_id)
        
        # Room progress bar
        prog_bar = "🟦" * (active_dg.stanza_attuale-1) + "⚔️" + "⬜️" * (dungeon.num_stanze - active_dg.stanza_attuale)
        
        msg = f"🏰 **BATTLEFIELD: {dungeon.nome}** 🏰\n"
        msg += f"📍 Stanza {active_dg.stanza_attuale} / {dungeon.num_stanze}\n"
        msg += f"[{prog_bar}]\n\n"
        
        msg += f"👾 **BOSS**: {active_dg.enemy_name or 'Mostro'}\n"
        hp_blocks = 10
        hp_filled = int(round(hp_blocks * active_dg.enemy_hp / active_dg.enemy_max_hp)) if active_dg.enemy_max_hp > 0 else 0
        hp_bar = "🟥" * hp_filled + "⬜️" * (hp_blocks - hp_filled)
        msg += f"❤️ Boss HP: {hp_bar} ({active_dg.enemy_hp}/{active_dg.enemy_max_hp})\n\n"
        
        # Participant List
        participants = session.query(DungeonParticipant).filter_by(active_dungeon_id=active_dg.id).all()
        msg += f"👥 **EROI ({len(participants)})**:\n"
        for p in participants:
            u = session.query(Utente).filter_by(id_telegram=p.user_id).first()
            if not u: continue
            
            status_icon = "👤" if p.is_alive else "💀"
            max_p_hp = 50 + u.stat_vita * 10
            max_p_aura = 60 + u.stat_aura * 5
            hp_perc = int((p.hp_attuale / max_p_hp) * 100) if max_p_hp > 0 else 0
            
            # Highlight the person who is viewing if it's a private view or personal status
            is_me = " (Tu)" if participant_viewing and participant_viewing.user_id == p.user_id else ""
            msg += f"{status_icon} **{u.nome}**{is_me}: {p.hp_attuale}/{max_p_hp} HP | {p.aura_attuale}/{max_p_aura} Aura\n"
            
        msg += f"\n📜 **REGISTRO BATTAGLIA**:\n_{active_dg.last_log or 'In attesa di azioni...'}_"
        
        markup = types.InlineKeyboardMarkup()
        # Row 1: Combat Actions
        markup.row(
            types.InlineKeyboardButton("⚔️ Attacco", callback_data=f"dg_atk_{active_dg.id}"),
            types.InlineKeyboardButton("✨ Speciale (40 Aura)", callback_data=f"dg_spc_{active_dg.id}")
        )
        # Row 2: Items and Refresh
        markup.row(
            types.InlineKeyboardButton("🧪 Pozione", callback_data=f"dg_items_{active_dg.id}"),
            types.InlineKeyboardButton("🔄 Refresh", callback_data=f"dg_refresh_{active_dg.id}")
        )
        # Row 3: Utility
        markup.row(
            types.InlineKeyboardButton("🏳️ Esci dal Dungeon", callback_data=f"dg_surrender_{active_dg.id}")
        )

        if dungeon.image_url:
            try:
                if call:
                    self.bot.edit_message_caption(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
                else:
                    self.bot.send_photo(self.target_id, dungeon.image_url, caption=msg, parse_mode='Markdown', reply_markup=markup)
            except Exception as e_img:
                print(f"Error in dungeon image view: {e_img}")
                if call: self.bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
                else: self.bot.send_message(self.target_id, msg, reply_markup=markup, parse_mode='Markdown')
        else:
            if call:
                try: self.bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
                except Exception as e:
                    if "message is not modified" not in str(e):
                        self.bot.send_message(call.message.chat.id, msg, reply_markup=markup, parse_mode='Markdown')
            else:
                self.bot.send_message(self.target_id, msg, reply_markup=markup, parse_mode='Markdown')

    # --- Market System ---
    def handle_mercato(self):
        """Main menu for the Market."""
        markup = types.InlineKeyboardMarkup()
        markup.row(types.InlineKeyboardButton("💰 Vendi Oggetto", callback_data="market_sell_start"))
        markup.row(types.InlineKeyboardButton("📉 Vedi Offerte (Compra)", callback_data="market_buy_list"))
        markup.row(types.InlineKeyboardButton("📦 Le Mie Vendite", callback_data="market_manage"))
        markup.row(types.InlineKeyboardButton("⬅️ Indietro", callback_data="profilo_menu"))
        
        msg = "🏪 **MERCATO GLOBALE** 🏪\n\n"
        msg += "Benvenuto al mercato! Qui puoi vendere i tuoi oggetti o fare affari comprando da altri giocatori.\n"
        msg += "Scegli cosa vuoi fare:"
        
        self.bot.reply_to(self.message, msg, parse_mode='Markdown', reply_markup=markup)

    def handle_mercato_sell_start(self, call):
        """Step 1 Selling: Show Inventory to pick item."""
        user_id = call.from_user.id
        session = Database().Session()
        try:
            # Get valid items
            items = session.query(Collezionabili).filter(
                Collezionabili.id_telegram == str(user_id),
                Collezionabili.data_utilizzo == None
            ).all()
            
            if not items:
                self.bot.answer_callback_query(call.id, "Il tuo inventario è vuoto!", show_alert=True)
                return

            # Group by name
            item_counts = {}
            for i in items:
                item_counts[i.oggetto] = item_counts.get(i.oggetto, 0) + 1
            
            markup = types.InlineKeyboardMarkup()
            for name, count in item_counts.items():
                # Use a short code or just the name if unique enough. ID is better but we are grouping.
                # We'll pass the name. Ensure name doesn't break callback length limit (64 chars).
                short_name = name[:30] 
                markup.add(types.InlineKeyboardButton(f"{short_name} (x{count})", callback_data=f"mkt_sell_sel|{short_name}"))
            
            markup.add(types.InlineKeyboardButton("⬅️ Indietro", callback_data="market_menu"))
            
            self.bot.edit_message_text("💰 **VENDITA OGGETTO**\nScegli cosa vuoi vendere:", 
                                     call.message.chat.id, call.message.message_id, 
                                     parse_mode='Markdown', reply_markup=markup)
        finally:
            session.close()

    def handle_mercato_buy_list(self, call):
        """Show active listings."""
        session = Database().Session()
        try:
            listings = session.query(MarketListing).filter_by(is_active=True).order_by(MarketListing.timestamp.desc()).limit(20).all()
            
            if not listings:
                self.bot.answer_callback_query(call.id, "Nessuna offerta nel mercato al momento.")
                # Don't return, allow seeing empty list or back button
            
            markup = types.InlineKeyboardMarkup()
            for l in listings:
                seller = session.query(Utente).filter_by(id_telegram=l.seller_id).first()
                seller_name = seller.username if seller and seller.username else (seller.nome if seller else "Utente")
                btn_text = f"{l.item_name} - {l.price} 🥔 ({seller_name})"
                markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"mkt_buy_confirm|{l.id}"))
                
            markup.add(types.InlineKeyboardButton("⬅️ Indietro", callback_data="market_menu"))
            self.bot.edit_message_text("📉 **OFFERTE DI MERCATO**\nClicca su un oggetto per acquistarlo:", 
                                     call.message.chat.id, call.message.message_id, 
                                     parse_mode='Markdown', reply_markup=markup)
        finally:
            session.close()

    def handle_mercato_manage(self, call):
        """Manage own listings (remove them)."""
        user_id = call.from_user.id
        session = Database().Session()
        try:
            my_listings = session.query(MarketListing).filter_by(seller_id=user_id, is_active=True).all()
            
            markup = types.InlineKeyboardMarkup()
            if not my_listings:
                markup.add(types.InlineKeyboardButton("⬅️ Indietro", callback_data="market_menu"))
                self.bot.edit_message_text("📦 **LE TUE VENDITE**\nNon hai oggetti in vendita.", 
                                         call.message.chat.id, call.message.message_id, 
                                         parse_mode='Markdown', reply_markup=markup)
                return

            for l in my_listings:
                markup.add(types.InlineKeyboardButton(f"❌ RITIRA: {l.item_name} ({l.price})", callback_data=f"mkt_remove|{l.id}"))
            
            markup.add(types.InlineKeyboardButton("⬅️ Indietro", callback_data="market_menu"))
            self.bot.edit_message_text("📦 **LE TUE VENDITE**\nClicca per ritirare un oggetto dal mercato:", 
                                     call.message.chat.id, call.message.message_id, 
                                     parse_mode='Markdown', reply_markup=markup)
        finally:
            session.close()

    def handle_mercato_sell_price(self, message, item_name):
        """Step 2 Selling: Set Price and Create Listing."""
        try:
            price = int(message.text.strip())
            if price <= 0:
                self.bot.reply_to(message, "⚠️ Il prezzo deve essere maggiore di 0.")
                return
            if price > 1000000:
                 self.bot.reply_to(message, "⚠️ Prezzo troppo alto!")
                 return
        except ValueError:
            self.bot.reply_to(message, "⚠️ Devi inserire un numero valido.")
            return

        user_id = self.chatid
        session = Database().Session()
        try:
            # 1. Verify item ownership again (Critical)
            item = session.query(Collezionabili).filter(
                Collezionabili.id_telegram == str(user_id),
                Collezionabili.oggetto.like(f"{item_name}%"), # Loose match or specific? partial match from button
                Collezionabili.data_utilizzo == None
            ).first()
            
            if not item:
                self.bot.reply_to(message, "❌ Non possiedi più questo oggetto.")
                return

            # 2. Create Listing
            # We want to store the FULL name, so we use item.oggetto
            listing = MarketListing(
                seller_id=user_id,
                item_name=item.oggetto,
                price=price
            )
            session.add(listing)
            
            # 3. Remove from Inventory (Delete row)
            session.delete(item)
            session.commit()
            
            self.bot.reply_to(message, f"✅ Oggetto **{item.oggetto}** messo in vendita per {price} Fagioli!")
            
        except Exception as e:
            print(f"Error selling item: {e}")
            self.bot.reply_to(message, "❌ Errore durante la vendita.")
        finally:
            session.close()

    def handle_mercato_buy_confirm(self, call, listing_id):
        """Execute Purchase."""
        user_id = self.chatid
        session = Database().Session()
        try:
            listing = session.get(MarketListing, listing_id)
            if not listing or not listing.is_active:
                self.bot.answer_callback_query(call.id, "❌ Offerta non più disponibile.")
                # Refresh list
                self.handle_mercato_buy_list(call)
                return

            if listing.seller_id == user_id:
                self.bot.answer_callback_query(call.id, "🤔 È il tuo oggetto!")
                return

            buyer = session.query(Utente).filter_by(id_telegram=user_id).first()
            
            if buyer.points < listing.price:
                self.bot.answer_callback_query(call.id, f"❌ Non hai abbastanza Fagioli! (Te ne mancano {listing.price - buyer.points})", show_alert=True)
                return

            # Execute Transaction
            # 1. Deduct from Buyer
            buyer.points -= listing.price
            
            # 2. Add to Seller
            seller = session.query(Utente).filter_by(id_telegram=listing.seller_id).first()
            if seller:
                seller.points += listing.price
                # Notify Seller
                try:
                    self.bot.send_message(listing.seller_id, f"💰 **Hai venduto un oggetto!**\n\nQualcuno ha comprato **{listing.item_name}** per {listing.price} Fagioli!")
                except: pass
            
            # 3. Add Item to Buyer Inventory
            new_item = Collezionabili(
                id_telegram=str(user_id),
                oggetto=listing.item_name,
                data_acquisizione=datetime.datetime.now(),
                quantita=1
            )
            session.add(new_item)
            
            # 4. Remove Listing (Delete row or mark inactive? Plan said delete/archive. Let's delete to keep table clean)
            session.delete(listing)
            
            session.commit()
            
            self.bot.answer_callback_query(call.id, f"✅ Acquistato {listing.item_name}!", show_alert=True)
            self.handle_mercato_buy_list(call) # Refresh
            
        except Exception as e:
            print(f"Error buying market item: {e}")
            session.rollback()
            self.bot.answer_callback_query(call.id, "❌ Errore durante l'acquisto.")
        finally:
            session.close()

    def handle_mercato_remove(self, call, listing_id):
        """Remove listing and return item to inventory."""
        user_id = self.chatid
        session = Database().Session()
        try:
            listing = session.get(MarketListing, listing_id)
            if not listing or not listing.is_active:
                self.bot.answer_callback_query(call.id, "Offerta non trovata.")
                self.handle_mercato_manage(call)
                return
            
            if listing.seller_id != user_id:
                self.bot.answer_callback_query(call.id, "Non puoi rimuovere questa offerta.")
                return

            # Return Item
            returned_item = Collezionabili(
                id_telegram=str(user_id),
                oggetto=listing.item_name,
                data_acquisizione=datetime.datetime.now(),
                quantita=1
            )
            session.add(returned_item)
            
            # Delete Listing
            session.delete(listing)
            session.commit()
            
            self.bot.answer_callback_query(call.id, "✅ Offerta ritirata. Oggetto tornato nell'inventario.")
            self.handle_mercato_manage(call)
            
        except Exception as e:
            print(f"Error removing listing: {e}")
            self.bot.answer_callback_query(call.id, "Errore durante la rimozione.")
        finally:
            session.close()

    # --- Missing Admin Handlers Restoration ---

    def handle_add_livello(self):
        # /addLivello <user_id> <amount>
        try:
            parts = self.message.text.split()
            if len(parts) < 3:
                self.bot.reply_to(self.message, "Usage: /addLivello <user_id> <amount>")
                return
            
            target_id = int(parts[1])
            amount = int(parts[2])
            
            session = Database().Session()
            user = session.query(Utente).filter_by(id_telegram=target_id).first()
            if user:
                user.livello += amount
                session.commit()
                self.bot.reply_to(self.message, f"Aggiunti {amount} livelli a {user.nome}.")
            else:
                self.bot.reply_to(self.message, "Utente non trovato.")
            session.close()
        except Exception as e:
            self.bot.reply_to(self.message, f"Error: {e}")

    def handle_restore(self):
        """Fully restores the user's life and aura."""
        session = Database().Session()
        try:
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if utente:
                max_vita = 50 + ((utente.stat_vita or 0) * 10)
                max_aura = 60 + ((utente.stat_aura or 0) * 5)
                utente.vita = max_vita
                utente.aura = max_aura
                session.commit()
                self.bot.reply_to(self.message, f"✅ Statistiche ripristinate per {utente.nome}!")
        except Exception as e:
            print(f"Error handle_restore: {e}")
            self.bot.reply_to(self.message, "❌ Errore durante il ripristino.")
        finally:
            session.close()

    
    # --- Other Missing Handlers (Placeholder/Basic Impl) ---
    
    def handle_set_adult_img(self):
        # /set_adult_img <boss_id> <url>
        utente = Utente().getUtente(self.chatid)
        if not Utente().isAdmin(utente):
            self.bot.reply_to(self.message, "⚠️ Solo l'Admin può farlo!")
            return

        parts = self.message.text.split()
        cmd = parts[0]
        if len(parts) < 3:
            self.bot.reply_to(self.message, f"⚠️ Uso: `{cmd} <ID_Livello> <URL>`", parse_mode='Markdown')
            return
        
        try:
            char_id = int(parts[1])
            url = parts[2]
        except:
            self.bot.reply_to(self.message, "⚠️ ID non valido.")
            return

        session = Database().Session()
        try:
            from model import Livello
            char_level = session.get(Livello, char_id)
            if not char_level:
                self.bot.reply_to(self.message, "⚠️ Personaggio (Livello) non trovato.")
                return
            
            char_level.link_img = url
            session.commit()
            self.bot.reply_to(self.message, f"🖼️ Immagine per **{char_level.nome}** aggiornata!")
        except Exception as e:
            print(f"Error set_adult_img: {e}")
            self.bot.reply_to(self.message, "❌ Errore durante l'aggiornamento.")
        finally:
            session.close()

    def handle_set_img(self):
        # /set_img <boss_id> <url>
        self.handle_set_adult_img()


    # --- Generic Handlers ---

    def handle_dona(self):
        # /dona <amount> (in reply) OR /dona <username> <amount>
        try:
            args = self.message.text.split()
            if len(args) < 2:
                self.bot.reply_to(self.message, "Usa: `/dona [quantità]` rispondendo a un messaggio, oppure `/dona @username [quantità]`", parse_mode='Markdown')
                return

            target = None
            amount = 0

            # Case A: Reply
            if self.message.reply_to_message:
                if len(args) >= 2:
                    if args[1].isdigit():
                        amount = int(args[1])
                        target_id = self.message.reply_to_message.from_user.id
                        target = Utente().getUtente(target_id)
                    else:
                        self.bot.reply_to(self.message, "La quantità deve essere un numero.")
                        return
            
            # Case B: Username argument
            else:
                if len(args) >= 3:
                    target_name = args[1]
                    if args[2].isdigit():
                        amount = int(args[2])
                        target = Utente().getUtente(target_name)
                    else:
                        self.bot.reply_to(self.message, "La quantità deve essere un numero.")
                        return
                else:
                    self.bot.reply_to(self.message, "Specificare utente e quantità.")
                    return

            if not target:
                self.bot.reply_to(self.message, "Utente non trovato.")
                return

            if amount <= 0:
                self.bot.reply_to(self.message, "La quantità deve essere positiva.")
                return

            # Execute
            sorgente = Utente().getUtente(self.chatid)
            msg = Database().donaPoints(sorgente, target, amount)
            self.bot.reply_to(self.message, msg)

        except Exception as e:
            self.bot.reply_to(self.message, f"Errore: {e}")

    def handle_me(self, call=None):
        # /me check personal status
        self.handle_status(call=call)

    def handle_livell(self):
        # !livell -> Shows level info?
        pass

    def handle_cresci(self):
        """Processes the growth transition from Child to Adult."""
        session = Database().Session()
        try:
            utente = session.query(Utente).filter_by(id_telegram=self.chatid).first()
            if not utente:
                self.bot.reply_to(self.message, "Utente non trovato.")
                return

            can_grow, msg_err = utente.verifica_crescita()
            if not can_grow:
                self.bot.reply_to(self.message, f"❌ {msg_err}")
                return

            if utente.applica_crescita(session):
                session.commit()
                msg = "🌟 **COMPLIMENTI! SEI CRESCIUTO!** 🌟\n\n"
                msg += f"**{utente.nome}** ha raggiunto la maturità ed è ora un guerriero **ADULTO**!\n\n"
                msg += "📈 **Bonus Crescita Ricevuti**:\n"
                msg += "❤️ +100 HP Massimi\n"
                msg += "💙 +25 Aura Massima\n"
                msg += "⚔️ +4 Danno Base\n\n"
                msg += "Ora puoi sbloccare trasformazioni più potenti!"
                
                img_vittoria = "https://static.wikia.nocookie.net/dragonball/images/5/5b/GokuAdultTag.png"
                try:
                    self.bot.send_photo(self.target_id, img_vittoria, caption=msg, parse_mode='Markdown')
                except:
                    self.bot.send_message(self.target_id, msg, parse_mode='Markdown')
            else:
                self.bot.reply_to(self.message, "❌ Si è verificato un errore durante la crescita.")

        except Exception as e:
            print(f"Error in handle_cresci: {e}")
            self.bot.reply_to(self.message, "❌ Erre durante la crescita.")
        finally:
            session.close()

    def handle_reset_me(self):
        # /reset_me (Danger zone)
        try:
            # Check confirmation? Or just do it. Code says "ELIMINA...".
            chatid = self.chatid
            Database().delete_user_complete(chatid)
            self.bot.reply_to(self.message, "☢️ **ACCOUNT RESETTATO** ☢️\n\nIl tuo personaggio è stato cancellato.\nDigita /start per ricominciare una nuova avventura!")
        except Exception as e:
            self.bot.reply_to(self.message, f"Errore durante il reset: {e}")

    def handle_evoca(self):
        # /evoca (Shenron?)
        self.bot.reply_to(self.message, "Usa il Radar per trovare le sfere!")

    def handle_plus_minus(self):
        """Adds or removes points/exp for admins."""
        try:
            from Points import Points
            self.bot.reply_to(self.message, Points().addPointsToUsers(Utente().getUtente(self.chatid), self.message))
        except Exception as e:
            self.bot.reply_to(self.message, f"❌ Errore: {e}")

    def handle_backup(self):
        """Trigger a manual database backup."""
        try:
            from main import backup
            backup()
            self.bot.reply_to(self.message, "✅ Backup completato.")
        except Exception as e:
            self.bot.reply_to(self.message, f"❌ Errore backup: {e}")

    def handle_backup_all(self):
        """Alias for backup."""
        self.handle_backup()

    def handle_checkScadenzaPremiumToAll(self):
        """Placeholder for removed premium system check."""
        self.bot.reply_to(self.message, "Sistema Premium rimosso (Saga Pass attivo).")

    def handle_compatta(self):
        """Placeholder for database maintenance."""
        self.bot.reply_to(self.message, "Compattamento DB non necessario al momento.")

    def handle_all_commands(self):
        """Entry point for all bot commands, checking permissions and routing."""
        message = self.message

        # 1. Check for Channel Download (Forward or Link)
        downloader = ChannelDownloader(self.bot, message)
        link_channel, _ = downloader.extract_link_info(message)
        
        if message.forward_from_chat or link_channel:
            if downloader.handle_forward():
                return

        # 2. Safety Fix: Ignore messages without text or caption
        if not message.text and not message.caption:
            return

        utente = Utente().getUtente(self.chatid)
        
        if message.chat.type == "private":
            self.handle_private_command()
            
        if utente and Utente().isAdmin(utente):
            self.handle_admin_command()
        
        self.handle_generic_command()


    
    # ----------------------------------------


def check_season_expiry():
    """Checks if the active season has reached its end date."""
    session = Database().Session()
    active_season_id = None
    try:
        active_season = session.query(Season).filter_by(active=True).first()
        if active_season and active_season.data_fine:
            if datetime.date.today() >= active_season.data_fine:
                active_season_id = active_season.id
    except Exception as e:
        print(f"Error checking season expiry: {e}")
    finally:
        session.close()
        
    if active_season_id:
        print(f"Season {active_season_id} expired. Ending it...")
        process_season_end(active_season_id)

def process_season_end(season_id):
    """Calculates top players and announces end of season."""
    session = Database().Session()
    try:
        season = session.query(Season).filter_by(id=season_id).first()
        if not season:
            return
        
        # 1. Fetch Top 3
        top_players = session.query(UserSeasonProgress).filter_by(season_id=season.id).order_by(UserSeasonProgress.season_exp.desc()).limit(3).all()
        
        msg = f"🏆 **FINE STAGIONE: {season.nome}** 🏆\n\n"
        msg += "Il tempo è scaduto! Ecco i guerrieri più valorosi di questa stagione che ricevono i premi automatici:\n\n"
        
        medals = ["🥇", "🥈", "🥉"]
        rewards = [5000, 2500, 1000] # Standard rewards
        
        for i, prog in enumerate(top_players):
            user = session.query(Utente).filter_by(id_telegram=prog.user_id).first()
            if user:
                premio = rewards[i] if i < len(rewards) else 0
                user.points += premio
                msg += f"{medals[i]} **{user.nome}** - {prog.season_exp} XP (+{premio} {PointsName})\n"
            else:
                msg += f"{medals[i]} **Guerriero {prog.user_id}** - {prog.season_exp} XP\n"
        
        if not top_players:
            msg += "Nessun gurreiro ha partecipato a questa stagione... che peccato!\n"
            
        msg += "\n🎉 Complimenti ai vincitori! I premi sono stati accreditati automaticamente sui vostri account."
        msg += "\n\nLa stagione è ora **CHIUSA**. \n♻️ **IL CICLO RICOMINCIA!** Una nuova stagione sta per iniziare..."
        
        bot.send_message(Tecnologia_GRUPPO, msg, parse_mode='Markdown')
        
        # 2. Deactivate Old Season
        season.active = False
        session.add(season)
        
        # 3. AUTO-RESTART: Advance to Next Season or Create New One
        today = datetime.date.today()
        next_month = today + datetime.timedelta(days=30)
        next_num = season.numero + 1
        
        # Check if the next season already exists in the database
        next_season = session.query(Season).filter_by(numero=next_num).first()
        
        if next_season:
            print(f"Found existing Season {next_num}: {next_season.nome}. Activating...")
            next_season.active = True
            next_season.data_inizio = today
            next_season.data_fine = next_month
            # We don't need to add it to session if it was returned by query
        else:
            print(f"Next Season {next_num} not found. Creating generic one...")
            next_season = Season(
                numero=next_num,
                nome=f"Stagione {next_num} - Ciclo Temporale",
                data_inizio=today,
                data_fine=next_month,
                active=True
            )
            session.add(next_season)
        
        session.flush() # Ensure ID is available
        
        # Clone Tiers from previous season ONLY IF next_season has no tiers
        tiers_count = session.query(SeasonTier).filter_by(season_id=next_season.id).count()
        if tiers_count == 0:
            print(f"Cloning tiers from Season {season.id} to Season {next_season.id}")
            old_tiers = session.query(SeasonTier).filter_by(season_id=season.id).all()
            for t in old_tiers:
                new_tier = SeasonTier(
                    season_id=next_season.id,
                    livello=t.livello,
                    exp_richiesta=t.exp_richiesta,
                    ricompensa_free_valore=t.ricompensa_free_valore,
                    ricompensa_premium_valore=t.ricompensa_premium_valore
                )
                session.add(new_tier)
        
        session.commit()
        
        # Announce New Season
        welcome_msg = f"🌟 **NUOVA STAGIONE INIZIATA!** 🌟\n\n"
        welcome_msg += f"Benvenuti nella **{next_season.nome}**!\n"
        welcome_msg += f"📅 Scadenza: {next_season.data_fine}\n\n"
        welcome_msg += "Tutti i Pass Saga sono stati resettati. Riuscirete a completare tutte le Saghe di nuovo?\n"
        welcome_msg += "Combattete, livellate e conquistate i premi!"
        
        bot.send_message(Tecnologia_GRUPPO, welcome_msg, parse_mode='Markdown')
        
    except Exception as e:
        print(f"Error processing season end: {e}")
    finally:
        session.close()

@bot.message_handler(content_types=['audio', 'photo', 'voice', 'video', 'document', 'text', 'location', 'contact', 'sticker'])
def handle_all_messages(message):

    punti_check = Points.Points().checkBeforeAll(message)
    if punti_check[0] is None:
        return
    
    bothandler = BotCommands(message,bot)
    
    # Update last_active
    session = Database().Session()
    try:
        from datetime import datetime
        u = session.query(Utente).filter_by(id_telegram=bothandler.chatid).first()
        if u:
            u.last_active = datetime.now()
            session.commit()
    except:
        session.rollback()
    finally:
        session.close()

    bothandler.handle_all_commands()

# Gestione delle query inline
@bot.callback_query_handler(func=lambda call: True)
def handle_inline_buttons(call):
    user_id = call.from_user.id
    utente = Utente().getUtente(user_id)
    
    #remove_namegame_{giocoutente.id_telegram}_{giocoutente.piattaforma}_{giocoutente.nome}
    #add_namegame
    
    if call.data == "web_panel_open":
        BotCommands(call.message, bot, user_id=user_id).handle_web_panel_notice(call=call)
        return
    
    elif call.data == "web_pozioni":
        BotCommands(call.message, bot, user_id=user_id).handle_quick_potions(call=call)
        return

    elif call.data.startswith("drink_"):
        p_key = call.data.replace("drink_", "")
        BotCommands(call.message, bot, user_id=user_id).handle_quick_drink(p_key, call=call)
        return

    elif call.data.startswith("buy_"):
        p_key = call.data.replace("buy_", "")
        BotCommands(call.message, bot, user_id=user_id).handle_quick_buy(p_key, call=call)
        return

    elif call.data.startswith("start_solo_dungeon_"):
        dungeon_id = call.data.replace("start_solo_dungeon_", "")
        from web_panel.auth import get_permanent_user_token
        tok = get_permanent_user_token(user_id)
        base_url = getattr(settings, "WEB_BASE_URL", "http://localhost:5000")
        arena_url = f"{base_url}/panel?user_id={user_id}&token={tok}&tab=arena&dungeon={dungeon_id}"

        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("▶️ Avvia Dungeon", url=arena_url))
        try:
            bot.answer_callback_query(call.id, "▶️ Dungeon avviato!")
            bot.send_message(call.message.chat.id, "🏰 Dungeon pronto! Clicca per combattere nell'Arena:", reply_markup=markup)
        except Exception:
            pass
        return
        
    elif call.data == "web_riposa":
        session = Database().Session()
        try:
            u = session.query(Utente).filter_by(id_telegram=user_id).first()
            if u:
                u.is_resting = not bool(u.is_resting)
                session.commit()
                status_txt = "in riposo alla Kame House! 💤" if u.is_resting else "uscito dalla Kame House."
                bot.answer_callback_query(call.id, f"Ora sei {status_txt}", show_alert=True)
                BotCommands(call.message, bot, user_id=user_id).handle_info(call=call)
        finally:
            session.close()
        return
        
    elif call.data in ["web_refresh", "profilo_refresh"]:
        BotCommands(call.message, bot, user_id=user_id).handle_info(call=call)
        try: bot.answer_callback_query(call.id, "Profilo aggiornato! 🔄")
        except: pass
        return
        
    elif call.data == "web_equip":
        BotCommands(call.message, bot, user_id=user_id).handle_equip()
        try: bot.answer_callback_query(call.id)
        except: pass
        return
        
    elif call.data == "web_close":
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass
        return
        
    elif call.data == "web_titoli":
        u = Utente().getUtente(user_id)
        rank = Points.Points().getRank(u) if u else 999
        if rank == 1: t = "👑 Maestro del Livello"
        elif rank <= 3: t = "🥇 Gran Maestro"
        elif rank <= 10: t = "🥈 Campione Mondiale"
        else: t = "🥉 Combattente Z"
        bot.answer_callback_query(call.id, f"Titolo: {t}\nPosizione in classifica: #{rank}", show_alert=True)
        return
        
    elif call.data == "web_skin":
        BotCommands(call.message, bot, user_id=user_id).handle_choose_character_v2()
        try: bot.answer_callback_query(call.id)
        except: pass
        return

    elif call.data == "faz_crea_info":
        bot.answer_callback_query(call.id, "Per creare una fazione scrivi in chat: /crea_fazione [NomeDellaTuaFazione]", show_alert=True)
        return
    
    elif call.data == "faz_lista":
        BotCommands(call.message, bot, user_id=user_id).handle_fazioni()
        try: bot.answer_callback_query(call.id)
        except: pass
        return
    
    elif call.data == "faz_classifica":
        BotCommands(call.message, bot, user_id=user_id).handle_classifica_fazioni()
        try: bot.answer_callback_query(call.id)
        except: pass
        return

    elif call.data == "faz_settings":
        BotCommands(call.message, bot, user_id=user_id).handle_impostazioni_fazione()
        try: bot.answer_callback_query(call.id)
        except: pass
        return
    
    elif call.data == "faz_gestione_info":
        try: bot.answer_callback_query(call.id)
        except: pass
        gest_msg = "🛠️ **COMANDI DI GESTIONE** 🛠️\n\n"
        gest_msg += "• `/kick_fazione @utente`: Caccia un membro.\n"
        gest_msg += "• `/desc_fazione Testo`: Cambia la descrizione.\n"
        gest_msg += "• `/set_img_fazione URL`: Cambia l'immagine.\n"
        gest_msg += "• `/set_fazione_livello LV`: Imposta livello minimo.\n\n"
        gest_msg += "Scrivili direttamente in chat!"
        bot.send_message(call.message.chat.id, gest_msg, parse_mode='Markdown')
        return

    elif call.data == "faz_abbandona_info":
        try: bot.answer_callback_query(call.id)
        except: pass
        bot.send_message(call.message.chat.id, "🚩 Per lasciare la fazione, scrivi in chat: `/abbandona_fazione`", parse_mode='Markdown')
        return


    action = call.data

    if action == "leave_kamehouse":
        Database().update_user(user_id, {'is_resting': False})
        bot.answer_callback_query(call.id, "Hai lasciato la Kame House!")
        msg_l = "Hai lasciato la Kame House! Sei pronto a tornare all'avventura."
        if call.message.content_type == 'photo':
            bot.edit_message_caption(msg_l, call.message.chat.id, call.message.message_id)
        else:
            bot.edit_message_text(msg_l, call.message.chat.id, call.message.message_id)
        return
    elif action.startswith("join_fazione_"):
        fazione_id = int(action.replace("join_fazione_", ""))
        session = Database().Session()
        try:
            from model import Fazione
            db_utente = session.query(Utente).filter_by(id_telegram=user_id).first()
            if not db_utente: return
            
            if db_utente.id_fazione is not None:
                bot.answer_callback_query(call.id, "Appartieni già a una fazione!")
                return
                
            fazione = session.get(Fazione, fazione_id)
            if fazione:
                # 1. Capacity Check
                count = session.query(Utente).filter_by(id_fazione=fazione.id).count()
                if count >= fazione.max_members:
                    bot.answer_callback_query(call.id, "⚠️ Questa fazione è al completo!", show_alert=True)
                    return
                
                # 2. Level Check
                if db_utente.livello < fazione.req_livello:
                    bot.answer_callback_query(call.id, f"⚠️ Requisito non rispettato: serve il livello {fazione.req_livello}!", show_alert=True)
                    return
                
                # 3. Privacy Check (is_open)
                if not fazione.is_open and fazione.is_custom:
                     # Only allow if the leader invited them? For now, just block and say it's private.
                     bot.answer_callback_query(call.id, "⚠️ Questa fazione è privata. Chiedi un invito al leader.", show_alert=True)
                     return

                db_utente.id_fazione = fazione.id
                session.commit()
                bot.answer_callback_query(call.id, f"Ti sei unito a: {fazione.nome}!")
                
                # Refresh UI
                BotCommands(call.message, bot, user_id=user_id).handle_fazione()
            else:
                bot.answer_callback_query(call.id, "Fazione non trovata.")
        except Exception as e:
            print(f"Error joining fazione: {e}")
            session.rollback()
            bot.answer_callback_query(call.id, "Errore durante l'iscrizione.")
        finally:
            session.close()

    elif action.startswith("dg_"):
        parts = action.split("_")
        dg_cmd = parts[1]
        
        # Early answer to prevent timeout
        try:
            bot.answer_callback_query(call.id)
        except:
            pass
        
        session = Database().Session()
        try:
            # BUG FIX: Re-fetch user in active session to ensure stats synchronization
            utente = session.query(Utente).filter_by(id_telegram=user_id).first()
            if not utente:
                session.close()
                try: bot.answer_callback_query(call.id, "Errore: utente non trovato.")
                except: pass
                return

            if dg_cmd == "spawn":
                # dg_spawn_id_{dungeon_id}
                d_id = int(parts[3])
                template = session.get(Dungeon, d_id)
                # Logic to spawn initial enemy
                hp = int(200 * template.difficolta) # Base 200 HP for groups
                new_dg = ActiveDungeon(
                    dungeon_id=d_id,
                    stanza_attuale=1,
                    enemy_name="Guardiano Iniziale",
                    enemy_hp=hp,
                    enemy_max_hp=hp
                )
                session.add(new_dg)
                session.commit()
                bot.answer_callback_query(call.id, f"🏰 Dungeon {template.nome} APERTO!")
                
                msg_open = f"🏰 **IL PORTALE SI È APERTO!** 🏰\n\nL'admin {call.from_user.first_name} ha attivato il Dungeon: **{template.nome}**.\n\n⚠️ Entrare costa 1 **Chiave del Dungeon**.\n\nPreparatevi alla sfida!"
                markup_join = types.InlineKeyboardMarkup()
                markup_join.add(types.InlineKeyboardButton("🎮 ENTRA NEL DUNGEON", callback_data=f"dg_join_{new_dg.id}"))
                
                if template.image_url:
                    try: bot.send_photo(call.message.chat.id, template.image_url, caption=msg_open, reply_markup=markup_join, parse_mode='Markdown')
                    except: bot.send_message(call.message.chat.id, msg_open, reply_markup=markup_join, parse_mode='Markdown')
                else:
                    bot.send_message(call.message.chat.id, msg_open, reply_markup=markup_join, parse_mode='Markdown')

            elif dg_cmd == "join":
                dg_id = int(parts[2])
                active_dg = session.get(ActiveDungeon, dg_id)
                if not active_dg or not active_dg.is_open:
                    bot.answer_callback_query(call.id, "Iscrizioni chiuse.")
                    return

                # Check Key
                key = Collezionabili().getItemByUser(user_id, "Chiave del Dungeon")
                if not key or key.quantita <= 0:
                    bot.answer_callback_query(call.id, "❌ Serve una Chiave del Dungeon!", show_alert=True)
                    return

                # Consume Key
                Collezionabili().usaOggetto(user_id, "Chiave del Dungeon")
                
                # Participant setup
                # BUG FIX: Use user's CURRENT HP/Aura instead of max
                participant = DungeonParticipant(
                    active_dungeon_id=active_dg.id,
                    user_id=user_id,
                    hp_attuale=utente.vita,
                    aura_attuale=utente.aura
                )
                session.add(participant)
                
                # Update Action Log
                active_dg.last_log = f"🚀 {utente.nome} è entrato nel Dungeon!"
                session.commit()
                
                bot.answer_callback_query(call.id, "🚀 Sei entrato nel Dungeon!")
                # Refresh Battle Message for everyone
                BotCommands(call.message, bot, user_id=user_id)._show_group_dungeon_battle(active_dg, session, call, participant_viewing=participant)

            elif dg_cmd in ["atk", "spc"]:
                dg_id = int(parts[2])
                active_dg = session.get(ActiveDungeon, dg_id)
                participant = session.query(DungeonParticipant).filter_by(active_dungeon_id=dg_id, user_id=user_id).first()
                dungeon = session.get(Dungeon, active_dg.dungeon_id) if active_dg else None
                
                if not active_dg or not participant or not active_dg.is_active or not participant.is_alive or not dungeon:
                    bot.answer_callback_query(call.id, "Dungeon terminato o sei morto.")
                    return

                # Attack logic
                dmg_base = 10 + (utente.stat_danno * 2)
                
                # Oozaru Multiplier
                curr_lv = session.query(Livello).filter_by(id=utente.livello_selezionato).first()
                if curr_lv and "Oozaru" in curr_lv.nome:
                    dmg_base *= 10

                if dg_cmd == "spc":
                    costo_aura = 40
                    if participant.aura_attuale < costo_aura:
                        bot.answer_callback_query(call.id, "Aura insufficiente.")
                        return
                    participant.aura_attuale -= costo_aura
                    
                    # --- SYNC AURA ---
                    utente.aura = participant.aura_attuale
                    # -----------------
                    
                    dmg_base *= 2.5
                
                final_dmg = int(dmg_base * random.uniform(0.9, 1.1))
                active_dg.enemy_hp = max(0, active_dg.enemy_hp - final_dmg)
                participant.dmg_done += final_dmg
                
                log = f"⚔️ Hai inflitto {final_dmg} danni!"
                
                if active_dg.enemy_hp <= 0:
                    # Stanza completata
                    if active_dg.stanza_attuale >= dungeon.num_stanze:
                        # Victory!
                        active_dg.is_active = False
                        bot.answer_callback_query(call.id, "🏆 VITTORIA!")
                        # Rewards
                        # Rewards
                        all_pts = session.query(DungeonParticipant).filter_by(active_dungeon_id=active_dg.id).all()
                        reward_list = ""
                        from model import Fazione # Import Fazione for points
                        for p in all_pts:
                            u = session.query(Utente).filter_by(id_telegram=p.user_id).first()
                            if u:
                                contribution_bonus = int(p.dmg_done / 10)
                                total_points = dungeon.ricompensa_wumpa + contribution_bonus
                                total_exp = dungeon.ricompensa_exp
                                
                                u.points += total_points
                                u.exp += total_exp
                                
                                reward_str = f"👤 {u.nome}: {p.dmg_done} dmg -> {total_exp} XP, {total_points} Fagioli Zen 🫘"
                                
                                # Faction points
                                if u.id_fazione:
                                    fazione = session.get(Fazione, u.id_fazione)
                                    if fazione:
                                        faction_points = 500 + int(contribution_bonus / 2)
                                        fazione.punteggio += faction_points
                                        reward_str += f", +{faction_points} Punti Fazione 🚩"
                                
                                reward_list += reward_str + "\n"

                        session.commit()
                        bot.send_message(call.message.chat.id, f"🏆 **DUNGEON COMPLETATO!** 🏆\n\nHai sbaragliato: {dungeon.nome}\n\n💰 **Ricompense**:\n{reward_list}")
                        return
                    else:
                        # Next Room
                        active_dg.stanza_attuale += 1
                        active_dg.is_open = False # Close entry after room 1
                        new_hp = int(200 * dungeon.difficolta * (1 + 0.5 * active_dg.stanza_attuale))
                        active_dg.enemy_hp = new_hp
                        active_dg.enemy_max_hp = new_hp
                        active_dg.enemy_name = "Boss Finale" if active_dg.stanza_attuale == dungeon.num_stanze else "Guardiano d'élite"
                        log += f"\n➡️ Stanza {active_dg.stanza_attuale}!"
                # Counter attack
                enemy_dmg = int(random.randint(5, 12) * dungeon.difficolta)
                mitigation = (utente.stat_resistenza or 0) / 100.0
                enemy_dmg = int(enemy_dmg * (1 - mitigation))
                participant.hp_attuale = max(0, participant.hp_attuale - enemy_dmg)
                
                # --- SYNC WITH REAL HP ---
                utente.vita = participant.hp_attuale
                # -------------------------
                
                # Update Action Log
                user_action = "Attacco" if dg_cmd == "atk" else "Speciale"
                active_dg.last_log = f"⚔️ {utente.nome} usa {user_action} (-{final_dmg} HP)\n👾 Il Boss contrattacca {utente.nome} (-{enemy_dmg} HP)"
                
                if participant.hp_attuale <= 0:
                    participant.is_alive = False
                    active_dg.last_log += f"\n💀 {utente.nome} è svenuto!"
                
                # --- CHECK FOR GLOBAL FAILURE ---
                alive_count = session.query(DungeonParticipant).filter_by(active_dungeon_id=active_dg.id, is_alive=True).count()
                if alive_count == 0:
                    active_dg.is_active = False
                    active_dg.last_log += "\n\n❌ **FALLIMENTO!** Tutti gli eroi sono stati sconfitti."
                    bot.send_message(call.message.chat.id, f"💀 **DUNGEON FALLITO!** 💀\n\nNon ci sono più eroi in grado di combattere contro {active_dg.enemy_name}.\nIl portale si è chiuso.")
                # --------------------------------
                
                session.commit()
                # bot.answer_callback_query(call.id, log) # Moved to start of dg_ block
                BotCommands(call.message, bot, user_id=user_id)._show_group_dungeon_battle(active_dg, session, call, participant_viewing=participant)

            elif dg_cmd == "refresh":
                dg_id = int(parts[2])
                active_dg = session.get(ActiveDungeon, dg_id)
                participant = session.query(DungeonParticipant).filter_by(active_dungeon_id=dg_id, user_id=user_id).first()
                
                # --- SYNC LOGIC (MINIMUM VALUE) ---
                if participant and utente:
                    synced_hp = min(utente.vita if utente.vita is not None else 9999, participant.hp_attuale)
                    synced_aura = min(utente.aura if utente.aura is not None else 9999, participant.aura_attuale)
                    
                    utente.vita = synced_hp
                    participant.hp_attuale = synced_hp
                    
                    utente.aura = synced_aura
                    participant.aura_attuale = synced_aura
                    
                    session.commit()
                    try:
                        bot.answer_callback_query(call.id, "🔄 Stats Sincronizzate!")
                    except: pass
                # ----------------------------------

                BotCommands(call.message, bot, user_id=user_id)._show_group_dungeon_battle(active_dg, session, call, participant_viewing=participant)

            elif dg_cmd == "items":
                dg_id = int(parts[2])
                # Show usable potions from inventory
                items = session.query(Collezionabili).filter(
                    Collezionabili.id_telegram == str(user_id),
                    Collezionabili.data_utilizzo == None,
                    Collezionabili.oggetto.like("Pozione%")
                ).all()

                if not items:
                    bot.answer_callback_query(call.id, "Non hai pozioni nell'inventario!", show_alert=True)
                    return

                markup = types.InlineKeyboardMarkup()
                for item in items:
                    markup.add(types.InlineKeyboardButton(f"🧪 {item.oggetto}", callback_data=f"dg_use_id_{dg_id}_{item.id}"))
                markup.add(types.InlineKeyboardButton("⬅️ Indietro", callback_data=f"dg_refresh_{dg_id}"))

                try:
                    bot.edit_message_text("🧪 **SELEZIONA UNA POZIONE**\nUsa un oggetto per recuperare HP o Aura:", 
                                         call.message.chat.id, call.message.message_id, 
                                         parse_mode='Markdown', reply_markup=markup)
                except Exception as e:
                    if "message is not modified" not in str(e):
                        print(f"Error in dg_items edit: {e}")

            elif dg_cmd == "use":
                # dg_use_id_{dg_id}_{item_id}
                dg_id = int(parts[3])
                item_id = int(parts[4])
                
                item = session.get(Collezionabili, item_id)
                participant = session.query(DungeonParticipant).filter_by(active_dungeon_id=dg_id, user_id=user_id).first()
                active_dg = session.get(ActiveDungeon, dg_id)

                if not item or item.id_telegram != str(user_id) or item.data_utilizzo:
                    bot.answer_callback_query(call.id, "Oggetto non valido.")
                    return
                
                if not participant or not participant.is_alive:
                    bot.answer_callback_query(call.id, "Non puoi usare oggetti ora.")
                    return

                # Apply Effect
                eff_msg = ""
                if "Rigenerante" in item.oggetto:
                    max_hp = 50 + utente.stat_vita * 10
                    if "Piccola" in item.oggetto: heal = int(max_hp * 0.25)
                    elif "Media" in item.oggetto: heal = int(max_hp * 0.50)
                    elif "Grande" in item.oggetto: heal = int(max_hp * 0.75)
                    else: heal = max_hp # Enorme
                    participant.hp_attuale = min(max_hp, participant.hp_attuale + heal)
                    utente.vita = participant.hp_attuale # Sync
                    eff_msg = f"❤️ Hai recuperato {heal} HP!"
                elif "Aura" in item.oggetto:
                    max_aura = 60 + utente.stat_aura * 5
                    if "Piccola" in item.oggetto: reg = int(max_aura * 0.25)
                    elif "Grande" in item.oggetto: reg = int(max_aura * 0.75)
                    else: reg = max_aura # Enorme
                    participant.aura_attuale = min(max_aura, participant.aura_attuale + reg)
                    utente.aura = participant.aura_attuale # Sync
                    eff_msg = f"💙 Hai recuperato {reg} Aura!"

                # Consume Item
                item.data_utilizzo = datetime.datetime.now()
                active_dg.last_log = f"🧪 {utente.nome} ha usato {item.oggetto}!"
                session.commit()
                
                bot.answer_callback_query(call.id, f"✅ Usato {item.oggetto}!\n{eff_msg}")
                BotCommands(call.message, bot, user_id=user_id)._show_group_dungeon_battle(active_dg, session, call, participant_viewing=participant)

            elif dg_cmd == "surrender":
                dg_id = int(parts[2])
                active_dg = session.get(ActiveDungeon, dg_id)
                participant = session.query(DungeonParticipant).filter_by(active_dungeon_id=dg_id, user_id=user_id).first()
                
                if not active_dg or not participant:
                    return

                participant.is_alive = False
                active_dg.last_log = f"🏳️ {utente.nome} si è arreso ed è fuggito dal dungeon."
                
                # Check if anyone is left
                alive_count = session.query(DungeonParticipant).filter_by(active_dungeon_id=active_dg.id, is_alive=True).count()
                if alive_count == 0:
                    active_dg.is_active = False
                    bot.send_message(call.message.chat.id, "🔚 **DUNGEON TERMINATO**\nTutti i partecipanti si sono ritirati o sono svenuti.")
                
                session.commit()
                bot.answer_callback_query(call.id, "🏳️ Ti sei arreso!")
                BotCommands(call.message, bot, user_id=user_id)._show_group_dungeon_battle(active_dg, session, call, participant_viewing=participant)

        except Exception as e:
            print(f"Error in dungeon group callback: {e}")
        finally:
            session.close()
        return

    elif action == "market_menu":
        markup = types.InlineKeyboardMarkup()
        markup.row(types.InlineKeyboardButton("💰 Vendi Oggetto", callback_data="market_sell_start"))
        markup.row(types.InlineKeyboardButton("📉 Vedi Offerte (Compra)", callback_data="market_buy_list"))
        markup.row(types.InlineKeyboardButton("📦 Le Mie Vendite", callback_data="market_manage"))
        
        msg = "🏪 **MERCATO GLOBALE** 🏪\n\n"
        msg += "Benvenuto al mercato! Qui puoi vendere i tuoi oggetti o fare affari comprando da altri giocatori.\n"
        msg += "Scegli cosa vuoi fare:"
        
        if call.message.content_type == 'photo':
            bot.edit_message_caption(msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown', reply_markup=markup)
        else:
            bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown', reply_markup=markup)
        return

    elif action == "market_sell_start":
        BotCommands(call.message, bot, user_id=user_id).handle_mercato_sell_start(call)
        return

    elif action == "market_buy_list":
        BotCommands(call.message, bot, user_id=user_id).handle_mercato_buy_list(call)
        return

    elif action == "market_manage":
        BotCommands(call.message, bot, user_id=user_id).handle_mercato_manage(call)
        return

    elif action.startswith("mkt_sell_sel|"):
        item_name = action.split("|")[1]
        msg = bot.edit_message_text(f"💰 **VENDITA: {item_name}**\n\nScrivi il prezzo in Fagioli (es: 100):", 
                                  call.message.chat.id, call.message.message_id, parse_mode='Markdown')
        bot.register_next_step_handler(msg, lambda m: BotCommands(m, bot, user_id=user_id).handle_mercato_sell_price(m, item_name))
        return

    elif action.startswith("mkt_buy_confirm|"):
        listing_id = int(action.split("|")[1])
        BotCommands(call.message, bot, user_id=user_id).handle_mercato_buy_confirm(call, listing_id)
        return

    elif action.startswith("mkt_remove|"):
        listing_id = int(action.split("|")[1])
        BotCommands(call.message, bot, user_id=user_id).handle_mercato_remove(call, listing_id)
        return

    elif action == "main_menu":
        bot.delete_message(call.message.chat.id, call.message.message_id)
        return

    elif action.startswith("tr_den"):
        # tr_den|optional_partner_id|optional_reason_code
        # reason codes: 1=no_items, 0=manual_cancel
        parts = action.split("|")
        partner_id = parts[1] if len(parts) > 1 else None
        reason = parts[2] if len(parts) > 2 else "0"

        msg_d = "❌ Scambio annullato."
        if call.message.content_type == 'photo':
            bot.edit_message_caption(msg_d, call.message.chat.id, call.message.message_id)
        else:
            bot.edit_message_text(msg_d, call.message.chat.id, call.message.message_id)
        if partner_id:
            msg = "❌ Lo scambio è stato annullato."
            if reason == "1":
                msg = "❌ Lo scambio è stato annullato perché l'utente non ha doppioni da scambiare."
            try: bot.send_message(partner_id, msg)
            except: pass
        return

    elif action == "trade_start":
        # Initial trigger from button
        msg = bot.send_message(call.message.chat.id, "🤝 Con chi vuoi scambiare? Scrivi il suo @username:")
        bot.register_next_step_handler(msg, lambda m: BotCommands(m, bot).handle_scambia(target_username=m.text))
        return

    elif action.startswith("tr_sel|"):
        # tr_sel|codeA|targetId (Initiator offered Sphere A)
        _, codeA, targetId = action.split("|")
        target_user = Utente().getUtente(targetId)
        
        if not target_user or not target_user.is_resting:
            bot.answer_callback_query(call.id, "⚠️ L'utente non è più nella Kame House!")
            return

        nameA = ("La Sfera del Drago Shenron " if codeA.startswith("SH") else "La Sfera del Drago Porunga ") + codeA[-1]
        
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🎁 OFFRI SFERA IN CAMBIO", callback_data=f"tr_off|{codeA}|{user_id}"))
        markup.add(types.InlineKeyboardButton("❌ RIFIUTA", callback_data=f"tr_den|{user_id}"))
        
        try:
            bot.send_message(targetId, f"🤝 **PROPOSTA DI SCAMBIO**\n\n{utente.username} ti offre:\n✨ **{nameA}**\n\nCosa vorresti dargli in cambio?", parse_mode='Markdown', reply_markup=markup)
            msg_s = f"⏳ Proposta inviata a {target_user.username}. In attesa della sua scelta..."
            if call.message.content_type == 'photo':
                bot.edit_message_caption(msg_s, call.message.chat.id, call.message.message_id)
            else:
                bot.edit_message_text(msg_s, call.message.chat.id, call.message.message_id)
        except:
            bot.answer_callback_query(call.id, "❌ Impossibile contattare l'utente.")
        return

    elif action.startswith("tr_off|"):
        # tr_off|codeA|initiatorId (Recipient deciding what to offer back)
        _, codeA, initiatorId = action.split("|")
        
        session = Database().Session()
        spheres = session.query(Collezionabili).filter(
            Collezionabili.id_telegram == str(user_id),
            Collezionabili.oggetto.like('La Sfera del Drago%'),
            Collezionabili.data_utilizzo == None
        ).all()
        session.close()

        if not spheres:
            bot.answer_callback_query(call.id, "❌ Non hai sfere da scambiare!")
            return

        markup = types.InlineKeyboardMarkup()
        unique_spheres = {}
        for s in spheres: unique_spheres[s.oggetto] = unique_spheres.get(s.oggetto, 0) + 1
        
        tradeable_found = False
        for s_name, count in unique_spheres.items():
            if count >= 2:
                tradeable_found = True
                codeB = ("SH" if "Shenron" in s_name else "PO") + s_name[-1]
                short_name = s_name.replace("La Sfera del Drago ", "")
                markup.add(types.InlineKeyboardButton(f"🎁 {short_name} (doppia x{count})", callback_data=f"tr_rev|{codeA}|{codeB}|{initiatorId}"))
        
        if not tradeable_found:
            msg_tf = "❌ Non hai **doppioni** di sfere da dare in cambio. Scambio annullato."
            if call.message.content_type == 'photo':
                bot.edit_message_caption(msg_tf, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
            else:
                bot.edit_message_text(msg_tf, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
            try: bot.send_message(initiatorId, f"❌ {utente.username} non ha doppioni da scambiare. Scambio annullato.")
            except: pass
            return

        markup.add(types.InlineKeyboardButton("❌ Annulla", callback_data=f"tr_den|{initiatorId}"))
        msg_sel = "✨ Scegli il **doppione** da dare in cambio:"
        if call.message.content_type == 'photo':
            bot.edit_message_caption(msg_sel, call.message.chat.id, call.message.message_id, reply_markup=markup)
        else:
            bot.edit_message_text(msg_sel, call.message.chat.id, call.message.message_id, reply_markup=markup)
        return

    elif action.startswith("tr_rev|"):
        # tr_rev|codeA|codeB|initiatorId (Recipient selection done, Initiator must confirm)
        _, codeA, codeB, initiatorId = action.split("|")
        initiator = Utente().getUtente(initiatorId)

        if not initiator or not initiator.is_resting:
            bot.answer_callback_query(call.id, "⚠️ L'utente non è più nella Kame House!")
            return

        nameA = ("La Sfera del Drago Shenron " if codeA.startswith("SH") else "La Sfera del Drago Porunga ") + codeA[-1]
        nameB = ("La Sfera del Drago Shenron " if codeB.startswith("SH") else "La Sfera del Drago Porunga ") + codeB[-1]

        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("✅ ACCETTA SCAMBIO", callback_data=f"tr_fin|{codeA}|{codeB}|{user_id}"))
        markup.add(types.InlineKeyboardButton("❌ RIFIUTA", callback_data=f"tr_den|{user_id}"))

        try:
            bot.send_message(initiatorId, f"🤝 **CONTROFFERTA DI SCAMBIO**\n\n{utente.username} propone questo scambio:\n\nTu dai: **{nameA}**\nRicevi: **{nameB}**\n\nAccetti?", parse_mode='Markdown', reply_markup=markup)
            msg_conf = f"⏳ Proposta inviata a {initiator.username}. In attesa di conferma finale..."
            if call.message.content_type == 'photo':
                bot.edit_message_caption(msg_conf, call.message.chat.id, call.message.message_id)
            else:
                bot.edit_message_text(msg_conf, call.message.chat.id, call.message.message_id)
        except:
            bot.answer_callback_query(call.id, "❌ Impossibile contattare l'utente.")
        return

    elif action.startswith("tr_fin|"):
        # tr_fin|codeA|codeB|recipientId (Final step: Execution)
        _, codeA, codeB, recipientId = action.split("|")
        recipient = Utente().getUtente(recipientId)
        
        if not utente.is_resting or not recipient or not recipient.is_resting:
            bot.answer_callback_query(call.id, "⚠️ Entrambi dovete essere nella Kame House!")
            return

        nameA = ("La Sfera del Drago Shenron " if codeA.startswith("SH") else "La Sfera del Drago Porunga ") + codeA[-1]
        nameB = ("La Sfera del Drago Shenron " if codeB.startswith("SH") else "La Sfera del Drago Porunga ") + codeB[-1]

        session = Database().Session()
        try:
            # Get sphere A from initiator (user_id)
            sphereA = session.query(Collezionabili).filter_by(id_telegram=str(user_id), oggetto=nameA, data_utilizzo=None).first()
            # Get sphere B from recipient (recipientId)
            sphereB = session.query(Collezionabili).filter_by(id_telegram=str(recipientId), oggetto=nameB, data_utilizzo=None).first()
            
            if sphereA and sphereB:
                # Execute Swap
                sphereA.id_telegram = str(recipientId)
                sphereB.id_telegram = str(user_id)
                session.commit()
                
                msg_f = f"✅ Scambio completato!\nHai dato: **{nameA}**\nHai ricevuto: **{nameB}**"
                if call.message.content_type == 'photo':
                    bot.edit_message_caption(msg_f, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
                else:
                    bot.edit_message_text(msg_f, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
                try:
                    bot.send_message(recipientId, f"✅ Scambio completato con {utente.username}!\nHai dato: **{nameB}**\nHai ricevuto: **{nameA}**", parse_mode='Markdown')
                except: pass
            else:
                msg_err = "❌ Errore: una o entrambe le sfere non sono più disponibili."
                if call.message.content_type == 'photo':
                    bot.edit_message_caption(msg_err, call.message.chat.id, call.message.message_id)
                else:
                    bot.edit_message_text(msg_err, call.message.chat.id, call.message.message_id)
        except Exception as e:
            session.rollback()
            bot.answer_callback_query(call.id, f"Errore: {e}")
        finally:
            session.close()
        return

    elif action.startswith("saga_detail_"):
        cat_id = int(action.replace("saga_detail_", ""))
        BotCommands(call.message, bot, user_id=user_id).handle_saga_detail(call, cat_id)
        return

    elif action.startswith("saga_set_active_"):
        cat_id = int(action.replace("saga_set_active_", ""))
        BotCommands(call.message, bot, user_id=user_id).handle_set_saga_active(call, cat_id)
        return

    elif action.startswith("saga_cat_"):
        cat_id = int(action.replace("saga_cat_", ""))
        session = Database().Session()
        try:
            category = session.get(AchievementCategory, cat_id)
            if not category:
                bot.answer_callback_query(call.id, "Categoria non trovata.")
                return

            achievements = session.query(Achievement).filter_by(category_id=cat_id).order_by(Achievement.n_ordine.asc()).all()
            user_achievements = {ua.achievement_id: ua for ua in session.query(UserAchievement).filter_by(user_id=user_id).all()}

            msg = f"{category.icona or '🏆'} **{category.nome.upper()}**\n"
            msg += f"{category.descrizione}\n\n"

            def get_bar(current, total):
                blocks = 10
                filled = int(round(blocks * min(current / total, 1.0)))
                return "■" * filled + "□" * (blocks - filled)

            # Get user for live stats
            utente = Utente().getUtente(user_id)

            for ach in achievements:
                ua = user_achievements.get(ach.id)
                
                # Check for Level Reach Updates (Lazy Load)
                if ach.tipo == "level_reach":
                        req_lv = int(ach.requisito_valore) if ach.requisito_valore.isdigit() else 0
                        if req_lv > 0:
                            current_lv = utente.livello
                            is_completed = current_lv >= req_lv
                            current_prog = 100.0 if is_completed else (current_lv / req_lv) * 100.0
                            
                            if is_completed:
                                if not ua:
                                    ua = UserAchievement(user_id=user_id, achievement_id=ach.id, completato=True, progresso_attuale=100.0)
                                    session.add(ua)
                                    session.commit()
                                    user_achievements[ach.id] = ua
                                elif not ua.completato:
                                    ua.completato = True
                                    ua.progresso_attuale = 100.0
                                    session.commit()
                            else:
                                if not ua:
                                    ua = UserAchievement(user_id=user_id, achievement_id=ach.id, completato=False, progresso_attuale=current_prog)
                                    session.add(ua)
                                    session.commit()
                                    user_achievements[ach.id] = ua
                                elif abs((ua.progresso_attuale or 0.0) - current_prog) > 1.0:
                                    ua.progresso_attuale = current_prog
                                    session.commit()

                # --- NEW: Lazy Load for Character Collection & Boss Kills ---
                if not ua or not ua.completato:
                    if ach.tipo == "collect_pg":
                        char_to_find = ach.requisito_valore
                        has_char = session.query(UserCharacter).filter_by(user_id=user_id, character_name=char_to_find).first()
                        if has_char:
                            if not ua:
                                ua = UserAchievement(user_id=user_id, achievement_id=ach.id, completato=True, progresso_attuale=100.0)
                                session.add(ua)
                            else:
                                ua.completato = True
                                ua.progresso_attuale = 100.0
                            session.commit()
                            user_achievements[ach.id] = ua
                    
                    elif ach.tipo == "boss_kill":
                        # For boss kills, we can't easily check history if it wasn't tracked,
                        # but we can at least ensure future logic works or manually credit if suspected.
                        # For now, just ensure the UI reflects the requirement clearly.
                        pass

                status_icon = "✅" if ua and ua.completato else "🔒"
                msg += f"{status_icon} **{ach.nome}**\n"
                msg += f"_{ach.descrizione}_\n"
                
                # Progress bar if not completed
                if not ua or not ua.completato:
                    prog_percent = ua.progresso_attuale if ua else 0.0
                    msg += f" {get_bar(prog_percent, 100.0)} {int(prog_percent)}%\n"
                    
                    if ach.tipo == "level_reach":
                        req_lv = int(ach.requisito_valore) if ach.requisito_valore.isdigit() else 0
                        msg += f" 📈 Progresso: {utente.livello}/{req_lv}\n"
                    elif ach.tipo == "collect_pg":
                        msg += f" 👤 Obiettivo: Sblocca {ach.requisito_valore}\n"
                    elif ach.tipo == "boss_kill":
                        msg += f" ⚔️ Obiettivo: Sconfiggi {ach.requisito_valore}\n"
                else:
                    msg += " ✨ *Completato!*\n"
                
                # Reward claim button or status
                msg += "\n"

            markup = types.InlineKeyboardMarkup()
            # Check for claimable rewards
            for ach in achievements:
                ua = user_achievements.get(ach.id)
                if ua and ua.completato and not ua.data_completamento: # Needs logic for data_completamento as "claimed"
                    markup.add(types.InlineKeyboardButton(f"🎁 Riscatta: {ach.nome}", callback_data=f"saga_claim_{ach.id}"))
            
            markup.add(types.InlineKeyboardButton("⬅️ Torna alle Saghe", callback_data="saga_back"))

            bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown', reply_markup=markup)

        except Exception as e:
            print(f"Error in saga_cat: {e}")
            bot.answer_callback_query(call.id, "Errore caricamento obiettivi.")
        finally:
            session.close()
        return

    elif action == "saga_back":
        BotCommands(call.message, bot, user_id=user_id).handle_saga(call=call)
        return

    elif action.startswith("saga_claim_"):
        ach_id = int(action.replace("saga_claim_", ""))
        session = Database().Session()
        utente = Utente().getUtente(user_id) # Fix: define utente
        try:
            ach = session.get(Achievement, ach_id)
            ua = session.query(UserAchievement).filter_by(user_id=user_id, achievement_id=ach_id).first()

            if ua and ua.completato and not ua.data_completamento:
                # Grant Reward
                reward_msg = ""
                if ach.premio_tipo == "fagioli":
                    pts = int(ach.premio_valore)
                    utente.points += pts
                    reward_msg = f"{pts} Fagioli"
                elif ach.premio_tipo == "exp":
                    xp = int(ach.premio_valore)
                    utente.exp += xp
                    reward_msg = f"{xp} XP"
                elif ach.premio_tipo == "pg":
                    char_name = ach.premio_valore
                    Utente().sblocca_pg(char_name, session, user_id)
                    reward_msg = f"Personaggio: {char_name}"

                ua.data_completamento = datetime.datetime.now()
                Database().update_user(user_id, {'points': utente.points, 'exp': utente.exp})
                session.commit()

                bot.answer_callback_query(call.id, f"✅ Ricompensa riscattata: {reward_msg}!", show_alert=True)
                # Refresh UI
                call.data = f"saga_cat_{ach.category_id}"
                handle_inline_buttons(call)
            else:
                bot.answer_callback_query(call.id, "Ricompensa non disponibile.")
        except Exception as e:
            print(f"Error claiming achievement: {e}")
            bot.answer_callback_query(call.id, "Errore nel riscatto.")
        finally:
            session.close()
        return

    if action == "stat_menu":
        bot.answer_callback_query(call.id)
        BotCommands(call.message, bot, user_id=user_id).handle_stats_menu(call=call)
        return

    elif action == "trigger_growth":
        BotCommands(call.message, bot, user_id=user_id).handle_cresci()

    # --- TRANSFORMATION SYSTEM ---
    elif action == "trans_menu":
        session = Database().Session()
        try:
            # 1. Identify Character
            # Current Level
            curr_lv_obj = Livello().infoLivelloByID(utente.livello_selezionato)
            
            char_name_for_query = ""
            if curr_lv_obj.is_transformation:
                base_obj = Livello().infoLivelloByID(curr_lv_obj.base_form_id)
                if base_obj:
                    char_name_for_query = base_obj.nome
            else:
                char_name_for_query = curr_lv_obj.nome
            
            # Name Normalization: Clean up titles to find base character transformations
            char_name_for_query = char_name_for_query.replace(" Bambino", "").replace(" Adulto", "").replace(" Ragazzo", "")
            
            # Determination of current Saga ID for filtering
            saga_thresholds = {
                "Saga di Pilaf": 1, "Saga del 21° Torneo Tenkaichi": 5, "Saga del Red Ribbon": 10,
                "Saga di Karin": 15, "Saga del 22° Torneo Tenkaichi": 20, "Saga del Grande Mago Piccolo": 25,
                "Saga del 23° Torneo Tenkaichi": 30, "Saga dei Saiyan": 35, "Saga di Freezer": 45,
                "Saga di Garlic Jr.": 50, "Saga degli Androidi": 55, "Saga di Cell": 60,
                "Saga del Torneo delle Quattro Galassie": 65, "Saga della High School": 70, "Saga di Majin Bu": 75,
                "Saga delle Sfere Nere": 85, "Saga di Baby": 90, "Saga di Super 17": 95, "Saga dei Draghi Malvagi": 100,
                "Saga della Battaglia degli Dei": 105, "Saga della Resurrezione di 'F'": 110, "Saga dell'Universo 6": 115,
                "Saga di Trunks del Futuro": 120, "Saga della Sopravvivenza dell'Universo": 125, "Saga di Broly": 130,
                "Saga dei Prigionieri della Pattuglia Galattica": 135, "Saga di Granolah, il sopravvissuto": 140, "Saga dei Supereroi": 145
            }
            
            current_saga_id = 1
            # Find the highest unlocked saga based on level
            for s_name, threshold in saga_thresholds.items():
                if utente.livello >= threshold:
                    # Get ID from DB
                    s_cat = session.query(AchievementCategory).filter_by(nome=s_name).first()
                    if s_cat:
                        current_saga_id = max(current_saga_id, s_cat.id)
            
            available_trans = session.query(Transformation).filter_by(character_name=char_name_for_query).all()
            
            msg = f"🔥 **MENU TRASFORMAZIONI** 🔥\n"
            msg += f"Personaggio: {char_name_for_query}\n"
            msg += f"Stadio: {utente.stadio_crescita.capitalize()}\n\n"
            
            if not available_trans:
                msg += "_Nessuna trasformazione disponibile per questo personaggio._"
            
            markup = types.InlineKeyboardMarkup()
            
            for tr in available_trans:
                if tr.min_stadio != 'any' and tr.min_stadio != utente.stadio_crescita:
                    continue
                
                # Saga Requirment Check
                if tr.min_saga_id and tr.min_saga_id > current_saga_id:
                    continue
                    
                # Check User Status
                user_trans = session.query(UserTransformation).filter_by(user_id=user_id, transformation_id=tr.id).first()
                is_owned = False
                is_active_rental = False
                expiry_str = ""
                
                if user_trans and user_trans.end_time > datetime.datetime.now():
                    is_owned = True
                    is_active_rental = True
                    remaining = user_trans.end_time - datetime.datetime.now()
                    hours = int(remaining.total_seconds() / 3600)
                    expiry_str = f"(Scade tra {hours}h)"
                    
                # Button Logic
                btn_text = f"{tr.name} "
                callback = "ignore"
                
                # Oozaru special handling
                is_oozaru = tr.name == "Oozaru"
                
                if is_active_rental:
                    if utente.livello_selezionato == tr.target_livello_id:
                        btn_text += "✅ (Attivo)"
                        callback = "trans_unequip"
                    else:
                        if is_oozaru:
                            now_hour = datetime.datetime.now().hour
                            is_night = (now_hour >= 18 or now_hour < 3)
                            is_full_moon = (get_moon_phase_info() == "Full Moon")
                            is_artificial = utente.artificial_moon_expiry and utente.artificial_moon_expiry > datetime.datetime.now()
                            
                            if (is_night and is_full_moon) or is_artificial:
                                btn_text += "🔄 Equipaggia"
                                callback = f"trans_equip_{tr.id}"
                            else:
                                reason = []
                                if not is_night: reason.append("Giorno")
                                if not is_full_moon: reason.append("No Luna")
                                btn_text += f"🌑 Bloccato ({'/'.join(reason)})"
                                callback = "ignore_oozaru_time"
                        else:
                            btn_text += f"🔄 Equipaggia {expiry_str}"
                            callback = f"trans_equip_{tr.id}"
                else:
                    price = tr.price
                    if is_oozaru and price == 0:
                        btn_text += "🔓 Sblocca Gratis"
                    else:
                        btn_text += f"🔒 Compra ({price} Fagioli - {tr.duration_hours}h)"
                    callback = f"trans_buy_{tr.id}"
                    
                markup.add(types.InlineKeyboardButton(btn_text, callback_data=callback))
                
            markup.add(types.InlineKeyboardButton("🔙 Torna al Profilo", callback_data="profilo_menu"))
                
            try:
                if call.message.content_type == 'photo':
                    bot.edit_message_caption(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
                else:
                    bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
            except Exception as e:
                print(f"Error editing in trans_menu: {e}")
                bot.send_message(call.message.chat.id, msg, reply_markup=markup, parse_mode='Markdown')
        finally:
            session.close()

    elif action.startswith("trans_buy_"):
        session = Database().Session()
        try:
            tr_id = int(action.replace("trans_buy_", ""))
            trans = session.get(Transformation, tr_id)
            
            if not trans:
                bot.answer_callback_query(call.id, "Trasformazione non trovata.")
                return

            if utente.points < trans.price:
                bot.answer_callback_query(call.id, f"Non hai abbastanza Fagioli! Te ne servono {trans.price}.", show_alert=True)
                return
                
            # Buy!
            # Re-fetch user attached to session to update points
            u_sess = session.query(Utente).filter_by(id_telegram=user_id).first()
            if u_sess:
                u_sess.points -= trans.price
            
            # Add/Update UserTransformation
            user_trans = session.query(UserTransformation).filter_by(user_id=user_id, transformation_id=tr_id).first()
            duration = datetime.timedelta(hours=trans.duration_hours)
            
            if not user_trans:
                user_trans = UserTransformation(
                    user_id=user_id,
                    transformation_id=tr_id,
                    end_time=datetime.datetime.now() + duration,
                    is_active=False
                )
                session.add(user_trans)
            else:
                if user_trans.end_time > datetime.datetime.now():
                    user_trans.end_time += duration
                else:
                    user_trans.end_time = datetime.datetime.now() + duration
            
            session.commit()
            bot.answer_callback_query(call.id, f"✅ Acquistato! Durata: {trans.duration_hours} ore.")
            
            # Refresh
            call.data = "trans_menu"
            handle_inline_buttons(call)
        finally:
            session.close()

    elif action.startswith("trans_equip_"):
        session = Database().Session()
        try:
            tr_id = int(action.replace("trans_equip_", ""))
            trans = session.get(Transformation, tr_id)
            user_trans = session.query(UserTransformation).filter_by(user_id=user_id, transformation_id=tr_id).first()
            
            if not user_trans or user_trans.end_time < datetime.datetime.now():
                bot.answer_callback_query(call.id, "Scaduto o non posseduto!", show_alert=True)
                call.data = "trans_menu"
                handle_inline_buttons(call)
                return

            # Aura Check
            cost = trans.aura_cost
            if utente.aura < cost: 
                bot.answer_callback_query(call.id, f"Non hai abbastanza Aura! ({cost} richiesti)", show_alert=True)
                return
                
            # Deduct Aura and Equip
            u_sess = session.query(Utente).filter_by(id_telegram=user_id).first()
            if u_sess:
                # Oozaru specific check for equip
                if trans.name == "Oozaru":
                    now_hour = datetime.datetime.now().hour
                    is_night = (now_hour >= 18 or now_hour < 3)
                    is_full_moon = (get_moon_phase_info() == "Full Moon")
                    is_artificial = u_sess.artificial_moon_expiry and u_sess.artificial_moon_expiry > datetime.datetime.now()

                    if not ((is_night and is_full_moon) or is_artificial):
                        bot.answer_callback_query(call.id, "🌕 Puoi trasformarti solo di notte con la Luna Piena o usando una Luna Artificiale!", show_alert=True)
                        session.close()
                        return
                    
                    costo_extra = 100 # Deduct 100 aura on equip
                    if u_sess.aura < costo_extra:
                        bot.answer_callback_query(call.id, f"⚡ Aura insufficiente! Richiesti {costo_extra}.", show_alert=True)
                        session.close()
                        return
                    u_sess.aura -= costo_extra

                u_sess.livello_selezionato = trans.target_livello_id
                session.commit()
            
            bot.answer_callback_query(call.id, f"🔥 TRASFORMAZIONE: {trans.name}!")
            
            # Refresh
            call.data = "trans_menu"
            handle_inline_buttons(call)
        finally:
            session.close()

    elif action == "trans_unequip":
        session = Database().Session()
        try:
            # Revert to base form
            curr_lv = Livello().infoLivelloByID(utente.livello_selezionato)
            if curr_lv and curr_lv.is_transformation and curr_lv.base_form_id:
                u_sess = session.query(Utente).filter_by(id_telegram=user_id).first()
                if u_sess:
                    u_sess.livello_selezionato = curr_lv.base_form_id
                    session.commit()
                bot.answer_callback_query(call.id, "Trasformazione annullata.")
            else:
                bot.answer_callback_query(call.id, "Non sei trasformato o base form non trovata.")
                
            call.data = "trans_menu"
            handle_inline_buttons(call)
        finally:
            session.close()
        
    elif action.startswith("stat_add_"):
        stat_name = action.replace("stat_add_", "")
        
        # Calculate Points
        total_points = utente.livello * 2
        used_points = (utente.stat_vita + utente.stat_aura + utente.stat_danno + 
                       utente.stat_velocita + utente.stat_resistenza + utente.stat_crit_rate)
        available_points = total_points - used_points
        
        if available_points > 0:
            if stat_name == "bilanciato":
                # Auto-balance remaining points
                stats_keys = ["vita", "aura", "danno", "velocita", "resistenza", "crit_rate"]
                
                # Fetch current values dict to manipulate them during distribution
                current_stats = {k: getattr(utente, f"stat_{k}") for k in stats_keys}
                
                points_to_assign = available_points
                while points_to_assign > 0:
                    # Filter out crit_rate if it reached the cap (75)
                    valid_keys = [k for k in stats_keys if not (k == "crit_rate" and current_stats["crit_rate"] >= 75)]
                    
                    if not valid_keys:
                        # If somehow everything is capped (impossible with current limits but safe), break
                        break
                        
                    # Find the minimum stat value among valid keys
                    min_val = min(current_stats[k] for k in valid_keys)
                    
                    # Find all stats that have this minimum value
                    min_keys = [k for k in valid_keys if current_stats[k] == min_val]
                    
                    # Pick one pseudo-randomly or deterministically (e.g., first in list) to increment
                    chosen_key = min_keys[0]
                    current_stats[chosen_key] += 1
                    points_to_assign -= 1
                
                # Update DB with all the calculated final values
                updates = {f"stat_{k}": current_stats[k] for k in stats_keys}
                Database().update_user(user_id, updates)
                
                bot.answer_callback_query(call.id, f"✅ {available_points} Punti distribuiti in modo bilanciato!")
                BotCommands(call.message, bot, user_id=user_id).handle_stats_menu(call=call)
                return

            # Normal single stat allocation
            # Check Crit Rate Cap
            if stat_name == "crit_rate" and getattr(utente, f"stat_{stat_name}") >= 75:
                bot.answer_callback_query(call.id, "Hai raggiunto il limite massimo per Crit Rate (75%)!")
                return
                
            # Update DB
            new_val = getattr(utente, f"stat_{stat_name}") + 1
            updates = {f"stat_{stat_name}": new_val}
            
            Database().update_user(user_id, updates)
            
            # Refresh User Data
            utente = Utente().getUtente(user_id)
            used_points += 1
            available_points -= 1
            
            # Refresh UI
            bot.answer_callback_query(call.id, "Punto allocato!")
            BotCommands(call.message, bot, user_id=user_id).handle_stats_menu(call=call)
        else:
            bot.answer_callback_query(call.id, "Non hai punti disponibili!")

    elif action == "stat_reset":
        costo_reset = 500
        if utente.points >= costo_reset:
            # Reset Stats
            Database().update_user(user_id, {
                'points': utente.points - costo_reset,
                'stat_vita': 0, 'stat_aura': 0, 'stat_danno': 0,
                'stat_velocita': 0, 'stat_resistenza': 0, 'stat_crit_rate': 0
            })
            
            # Refresh User Data
            utente = Utente().getUtente(user_id)
            bot.answer_callback_query(call.id, "Statistiche resettate!")
            
            # Reconstruct Message (Fresh Reset)
            total_points = utente.livello * 2
            used_points = 0
            available_points = total_points

            # Refresh UI
            bot.answer_callback_query(call.id, "Statistiche resettate!")
            BotCommands(call.message, bot, user_id=user_id).handle_stats_menu(call=call)
        else:
            bot.answer_callback_query(call.id, f"Non hai abbastanza Fagioli! Te ne servono {costo_reset}.")

    elif action == "evoca_shenron":
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("💰 Fagioli Zen (300-500)", callback_data="shenron_fagioli"))
        markup.add(types.InlineKeyboardButton("💪 EXP (300-500)", callback_data="shenron_xp"))
        msg_shenron = "🐉 Chiedimi un desiderio, e io te lo esaudirò! Scegline UNO:"
        if call.message.content_type == 'photo':
            bot.edit_message_caption(msg_shenron, call.message.chat.id, call.message.message_id, reply_markup=markup)
        else:
            bot.edit_message_text(msg_shenron, call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif action == "shenron_fagioli":
        try:
            use_dragon_balls_logic(user_id, 'Shenron')
            regalo = random.randint(300, 500)
            Database().update_user(user_id, {'points': utente.points + regalo})
            msg_f = f"🐉 Il tuo desiderio è stato esaudito! Hai ricevuto {regalo} Fagioli Zen. Addio!"
            if call.message.content_type == 'photo':
                bot.edit_message_caption(msg_f, call.message.chat.id, call.message.message_id)
            else:
                bot.edit_message_text(msg_f, call.message.chat.id, call.message.message_id)
        except Exception as e:
            print(f"Error in shenron_fagioli: {e}")
            bot.send_message(call.message.chat.id, f"Errore: {e}")

    elif action == "shenron_xp":
        try:
            use_dragon_balls_logic(user_id, 'Shenron')
            regalo = random.randint(300, 500)
            Database().update_user(user_id, {'exp': utente.exp + regalo})
            msg_x = f"🐉 Il tuo desiderio è stato esaudito! Hai ricevuto {regalo} XP. Addio!"
            if call.message.content_type == 'photo':
                bot.edit_message_caption(msg_x, call.message.chat.id, call.message.message_id)
            else:
                bot.edit_message_text(msg_x, call.message.chat.id, call.message.message_id)
        except Exception as e:
            print(f"Error in shenron_xp: {e}")
            bot.send_message(call.message.chat.id, f"Errore: {e}")

    elif action == "evoca_porunga":
        markup = types.InlineKeyboardMarkup()
        markup.row(types.InlineKeyboardButton("💰 5000 Fagioli Zen", callback_data="porunga_step1_fagioli"))
        markup.row(types.InlineKeyboardButton("💪 2500 XP", callback_data="porunga_step1_xp"))
        msg_p = "🐲 IO SONO PORUNGA! POSSO ESAUDIRE 3 DESIDERI!\n\n1° Desiderio: Scegli tra Fagioli o XP."
        if call.message.content_type == 'photo':
            bot.edit_message_caption(msg_p, call.message.chat.id, call.message.message_id, reply_markup=markup)
        else:
            bot.edit_message_text(msg_p, call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif action.startswith("porunga_step1_"):
        scelta = action.split("_")[2]
        if scelta == "fagioli":
            Database().update_user(user_id, {'points': utente.points + 5000})
            msg_conf = "Hai scelto i Fagioli!"
        else:
            Database().update_user(user_id, {'exp': utente.exp + 2500})
            msg_conf = "Hai scelto l'XP!"
        
        markup = types.InlineKeyboardMarkup()
        markup.row(types.InlineKeyboardButton("🧨 Piazza Cassa TNT", callback_data="porunga_step2_tnt"))
        markup.row(types.InlineKeyboardButton("💥 Piazza Nitro (x2)", callback_data="porunga_step2_nitro"))
        
        msg_p2 = f"🐲 {msg_conf} TI RIMANGONO 2 DESIDERI!\n\n2° Desiderio: Scegli cosa piazzare."
        if call.message.content_type == 'photo':
            bot.edit_message_caption(msg_p2, call.message.chat.id, call.message.message_id, reply_markup=markup)
        else:
            bot.edit_message_text(msg_p2, call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif action.startswith("porunga_step2_"):
        scelta = action.split("_")[2]
        if scelta == "tnt":
            # Piazza TNT nel gruppo - invia lo sticker e avvia il timer
            try:
                sti = open('Stickers/TNT.webp', 'rb')
                bot.send_sticker(Tecnologia_GRUPPO, sti)
                sti.close()
                bot.send_message(Tecnologia_GRUPPO, f"💣 Qualcuno ha piazzato una Cassa TNT tramite Porunga! Il prossimo che scrive la calpesterà!")
                Collezionabili().armaTrappola(Tecnologia_GRUPPO, 'TNT', user_id)
                msg_conf = "Hai piazzato una Cassa TNT nel gruppo!"
            except Exception as e:
                print(f"Errore piazzamento TNT: {e}")
                msg_conf = "Errore nel piazzare la TNT!"
        else:
            # Piazza 2 Nitro nel gruppo
            try:
                for i in range(2):
                    sti = open('Stickers/Nitro.webp', 'rb')
                    bot.send_sticker(Tecnologia_GRUPPO, sti)
                    sti.close()
                bot.send_message(Tecnologia_GRUPPO, f"💥 Qualcuno ha piazzato 2 Casse Nitro tramite Porunga! I prossimi 2 che scrivono le calpesteranno!")
                Collezionabili().armaTrappola(Tecnologia_GRUPPO, 'Nitro', user_id)
                Collezionabili().armaTrappola(Tecnologia_GRUPPO, 'Nitro', user_id)
                msg_conf = "Hai piazzato 2 Nitro nel gruppo!"
            except Exception as e:
                print(f"Errore piazzamento Nitro: {e}")
                msg_conf = "Errore nel piazzare le Nitro!"

        markup = types.InlineKeyboardMarkup()
        markup.row(types.InlineKeyboardButton("🎁 Cassa Wumpa (1-1000 Fagioli)", callback_data="porunga_step3_wumpa"))
        markup.row(types.InlineKeyboardButton("💥 3 Casse Nitro (Inventario)", callback_data="porunga_step3_nitro"))
        
        bot.edit_message_text(f"🐲 {msg_conf} TI RIMANE 1 DESIDERIO!\n\n3° Desiderio: Scegli la tua ricompensa finale.", call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif action.startswith("porunga_step3_"):
        scelta = action.split("_")[2]
        try:
            if scelta == "wumpa":
                regalo = random.randint(1, 1000)
                Database().update_user(user_id, {'points': utente.points + regalo})
                msg_final = f"🐲 Hai scelto la Cassa Wumpa e hai trovato {regalo} {PointsName}! I TUOI DESIDERI SONO STATI ESAUDITI! ADDIO!"
            else:
                Collezionabili().CreateCollezionabile(user_id, 'Nitro', 3)
                msg_final = "🐲 Hai scelto 3 Nitro! Sono state aggiunte al tuo inventario. I TUOI DESIDERI SONO STATI ESAUDITI! ADDIO!"
            
            use_dragon_balls_logic(user_id, 'Porunga')
            bot.edit_message_text(msg_final, call.message.chat.id, call.message.message_id)
        except Exception as e:
            print(f"Errore nel 3° desiderio: {e}")
            bot.edit_message_text(f"🐲 Errore nell'esaudire il desiderio: {e}", call.message.chat.id, call.message.message_id)

    elif action == "use_item_list":
        inventario = Collezionabili().getInventarioUtente(user_id)
        if not inventario:
            bot.answer_callback_query(call.id, "Il tuo inventario è vuoto.")
            return
            
        markup = types.InlineKeyboardMarkup()
        for oggetto in inventario:
            # Only allow using certain items for now
            if oggetto.oggetto in ['Nitro', 'Cassa', 'TNT', 'Radar Cercasfere'] or 'Pozione' in oggetto.oggetto:
                markup.add(types.InlineKeyboardButton(f"🎁 Usa {oggetto.oggetto} ({int(oggetto.quantita)})", callback_data=f"use_item_{oggetto.oggetto}"))
        
        if len(markup.keyboard) == 0:
            bot.answer_callback_query(call.id, "Non hai oggetti utilizzabili al momento.")
            return

        bot.edit_message_text("Seleziona l'oggetto da usare:", call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif action.startswith("use_item_"):
        item_name = action.replace("use_item_", "")
        try:
            # Verifica se l'utente ha ancora l'oggetto
            item = Collezionabili().getItemByUser(user_id, item_name)
            if not item or item.quantita <= 0:
                bot.answer_callback_query(call.id, "Non hai più questo oggetto.")
                return

            # Effetto dell'oggetto nel gruppo principale
            chat_to_send = Tecnologia_GRUPPO
            
            if item_name == 'Nitro':
                sti = open('Stickers/Nitro.webp', 'rb')
                bot.send_sticker(chat_to_send, sti)
                sti.close()
                bot.send_message(chat_to_send, f"💥 Qualcuno ha piazzato una Cassa Nitro dall'inventario! Attenti!")
                Collezionabili().armaTrappola(chat_to_send, 'Nitro', user_id)
            elif item_name == 'Cassa':
                sti = open('Stickers/Wumpa_create.webp', 'rb')
                bot.send_sticker(chat_to_send, sti)
                sti.close()
                bot.send_message(chat_to_send, f"📦 {utente.nome} ha piazzato una Cassa Wumpa dall'inventario! Chi la prenderà?")
                Collezionabili().armaTrappola(chat_to_send, 'Cassa', user_id)
            elif item_name == 'TNT':
                sti = open('Stickers/TNT.webp', 'rb')
                bot.send_sticker(chat_to_send, sti)
                sti.close()
                bot.send_message(chat_to_send, f"💣 Qualcuno ha piazzato una Cassa TNT dall'inventario! Scappate!")
                Collezionabili().armaTrappola(chat_to_send, 'TNT', user_id)
            elif item_name == 'Radar Cercasfere':
                # Fetch full item to get charges
                session = Database().Session()
                radar = session.query(Collezionabili).filter_by(id_telegram=str(user_id), oggetto=item_name, data_utilizzo=None).first()
                
                if not radar:
                    bot.answer_callback_query(call.id, "Oggetto non trovato.")
                    session.close()
                    return

                if radar.cariche <= 0:
                    bot.answer_callback_query(call.id, "Il Radar è scarico! Ricaricalo al negozio.")
                    session.close()
                    return

                # Consume 1 charge
                radar.cariche -= 1
                cariche_rimanenti = radar.cariche
                
                # Roll for Success (60% chance)
                found = random.randint(1, 100) <= 60
                
                # Determine Active Saga for Drops
                # Logic: If user selected a specific saga -> Only that saga logic applies
                # Default: Current Max Saga
                import json
                active_saga_name = None
                if utente.misc_data:
                    try:
                        misc = json.loads(utente.misc_data)
                        active_saga_name = misc.get("active_saga_override") # e.g. "Saga di Freezer"
                    except: pass
                
                # --- CUSTOM DROP LOGIC BASED ON SAGA ---
                # Default Drop list (Earth Balls)
                drop_filter = "Shenron"
                
                # If Active Saga is Namek/Frieza -> Porunga
                if active_saga_name == "Saga di Freezer" or active_saga_name == "Saga di Garlic Jr.": 
                    drop_filter = "Porunga"
                
                # TODO: Add more specific logic for other sagas if needed
                # For now: Earth = Shenron, Namek = Porunga

                if found:
                    # Logic same as automatic radar: pick a sphere and set state
                    try:
                        with open('items.csv', 'r', encoding='latin-1') as f:
                            lines = [l.strip() for l in f.readlines() if l.strip() and not l.startswith('nome,')]
                            items_list = [l.split(',') for l in lines]
                            # Filter by Saga Type
                            spheres = [it[0] for it in items_list if it[0].startswith("La Sfera del Drago") and drop_filter in it[0]]
                            
                            # Fallback if list empty (e.g. no Porunga balls defined yet)
                            if not spheres:
                                spheres = [it[0] for it in items_list if it[0].startswith("La Sfera del Drago")]

                            if spheres:
                                target_sphere = random.choice(spheres)
                                # The drop is still global, but the ALERT is private!
                                Collezionabili.pending_radar_drop[Tecnologia_GRUPPO] = target_sphere
                                # bot.send_message(Tecnologia_GRUPPO, ...) # BRO: Private only!
                                bot.edit_message_text(f"📟 **Radar ({drop_filter})**: Segnale rilevato! Corri nel gruppo!\n🔋 Batterie residue: {cariche_rimanenti}", call.message.chat.id, call.message.message_id)
                    except:
                            bot.edit_message_text(f"📟 **Radar**: Errore durante la scansione.", call.message.chat.id, call.message.message_id)
                    else:
                        bot.edit_message_text(f"📟 **Radar**: Nessun segnale rilevato in quest'area...\n🔋 Batterie residue: {cariche_rimanenti}", call.message.chat.id, call.message.message_id)

                # Update or delete (REMOVED: Radar is permanent)
                if radar.cariche <= 0:
                    bot.send_message(user_id, "🪫 Il tuo Radar si è scaricato! Vai al negozio per ricaricarlo.")
                
                session.commit()
                session.close()
                bot.answer_callback_query(call.id, "Radar utilizzato!")
                return
            elif 'La Sfera del Drago' in item_name:
                bot.answer_callback_query(call.id, "Usa il comando 'Sfera' o evoca il Drago dall'inventario se le hai tutte!")
                return

            elif 'Pozione' in item_name:
                # Calculate Heal Amount
                percentage = 0
                if 'Piccola' in item_name: percentage = 0.25
                elif 'Media' in item_name: percentage = 0.50
                elif 'Grande' in item_name: percentage = 0.75
                elif 'Enorme' in item_name: percentage = 1.0
                
                if 'Aura' in item_name:
                    # Logic for Aura
                    MAX_AURA = 60 + (utente.stat_aura * 5)
                    current_aura = utente.aura if utente.aura is not None else MAX_AURA 
                    
                    if current_aura >= MAX_AURA:
                        bot.answer_callback_query(call.id, "Hai già l'aura al massimo!")
                        return

                    heal_amount = int(MAX_AURA * percentage)
                    new_aura = min(MAX_AURA, current_aura + heal_amount)
                    Database().update_user(user_id, {'aura': new_aura})
                    msg_text = f"🧪 Hai bevuto {item_name}!\n💙 Aura ripristinata: {new_aura}/{MAX_AURA}"
                else:
                    # Logic for Health (Default/Rigenerante)
                    MAX_VITA = 50 + (utente.stat_vita * 10)
                    current_vita = utente.vita if utente.vita is not None else MAX_VITA
                    
                    if current_vita >= MAX_VITA:
                        bot.answer_callback_query(call.id, "Hai già la vita al massimo!")
                        return

                    heal_amount = int(MAX_VITA * percentage)
                    new_vita = min(MAX_VITA, current_vita + heal_amount)
                    Database().update_user(user_id, {'vita': new_vita})
                    msg_text = f"🧪 Hai bevuto {item_name}!\n❤️ Vita ripristinata: {new_vita}/{MAX_VITA}"
                
                Collezionabili().usaOggetto(user_id, item_name)
                bot.edit_message_text(msg_text, call.message.chat.id, call.message.message_id)
                bot.answer_callback_query(call.id, "Slurp!")
                return
            
            # Consuma l'oggetto (Solo per oggetti di gruppo che arrivano qui)
            Collezionabili().usaOggetto(user_id, item_name)
            bot.edit_message_text(f"Hai usato {item_name}! L'effetto è stato attivato nel gruppo.", call.message.chat.id, call.message.message_id)
            bot.answer_callback_query(call.id, f"{item_name} usato!")
            
        except Exception as e:
            print(f"Errore nell'uso dell'oggetto: {e}")
            bot.answer_callback_query(call.id, "Errore durante l'uso dell'oggetto.")

    elif action == "pass_claim":
        SagaPassHandler(bot, call.message, user_id=user_id).handle_claim(call)
        return

    elif action == "pass_buy_premium":
        SagaPassHandler(bot, call.message, user_id=user_id).handle_buy_premium(call)
        return

    elif action == "pass_history":
        SagaPassHandler(bot, call.message, user_id=user_id).handle_pass_history(call)
        return

    elif action == "saga_pass_menu":
        SagaPassHandler(bot, call.message, user_id=user_id).handle_pass()
        return

    elif action.startswith("raid_join_"):
        raid_id = int(action.split("_")[2])
        session = Database().Session()
        try:
            raid = session.get(ActiveRaid, raid_id)
            if not raid or not raid.active:
                bot.answer_callback_query(call.id, "Raid scaduto o terminato.")
                return
            
            if raid.status != 'RECRUITING':
                bot.answer_callback_query(call.id, "Le iscrizioni sono chiuse! La battaglia è iniziata.")
                return

            existing = session.query(RaidParticipant).filter_by(raid_id=raid_id, user_id=user_id).first()
            if existing:
                bot.answer_callback_query(call.id, "Sei già iscritto!")
                return
            
            # Join logic
            p = RaidParticipant(raid_id=raid_id, user_id=user_id, last_attack_time=datetime.datetime.min)
            session.add(p)
            session.commit()
            
            count = session.query(RaidParticipant).filter_by(raid_id=raid_id).count()
            
            # Update Button with count
            markup = types.InlineKeyboardMarkup()
            markup.row(types.InlineKeyboardButton(f"✍️ Iscriviti ({count} Partecipanti)", callback_data=f"raid_join_{raid.id}"))
            
            try:
                bot.edit_message_reply_markup(raid.chat_id, raid.message_id, reply_markup=markup)
            except: pass
            
            bot.answer_callback_query(call.id, "✅ Iscrizione confermata! Preparati.", show_alert=True)
            
        except Exception as e:
            print(f"Error raid join: {e}")
        finally:
            session.close()

    elif action.startswith("raid_"):
        # raid_atk_{id} or raid_spc_{id}
        parts = action.split("_")
        mode = parts[1] # atk or spc
        raid_id = int(parts[2])

        session = Database().Session()
        try:
            raid = session.get(ActiveRaid, raid_id)
            if not raid or not raid.active:
                bot.answer_callback_query(call.id, "Il Raid è terminato o non esiste.")
                return

            boss = session.get(BossTemplate, raid.boss_id)
            
            # Fetch live user object from the SAME session
            utente_live = session.query(Utente).filter_by(id_telegram=user_id).first()
            if not utente_live:
                bot.answer_callback_query(call.id, "Errore: utente non trovato.")
                return

            # 0. Health Check
            if (utente_live.vita or 0) <= 0:
                bot.answer_callback_query(call.id, "💀 Sei K.O.! Devi recuperare vita per combattere.", show_alert=True)
                return
                
            # 0.1 Kame House Check
            if utente_live.is_resting:
                bot.answer_callback_query(call.id, "🐢 Sei nella Kame House! Devi uscire per combattere.", show_alert=True)
                return

            # 1. Cooldown Check
            participant = session.query(RaidParticipant).filter_by(raid_id=raid_id, user_id=user_id).first()
            now = datetime.datetime.now()
            
            if not participant:
                participant = RaidParticipant(raid_id=raid_id, user_id=user_id, last_attack_time=datetime.datetime.min)
                session.add(participant)
                session.flush()

            if (now - participant.last_attack_time).total_seconds() < 60:
                remaining = 60 - int((now - participant.last_attack_time).total_seconds())
                bot.answer_callback_query(call.id, f"💤 Devi riposare! Aspetta {remaining}s.")
                return

            # 2. Attack Cost & Dmg
            stat_danno = utente_live.stat_danno or 0
            stat_aura = utente_live.stat_aura or 0
            stat_crit = utente_live.stat_crit_rate or 0
            
            # Fetch Skill info from selected level
            selected_lv = session.query(Livello).filter_by(id=utente_live.livello_selezionato).first()
            
            skill_name = selected_lv.skill_name if selected_lv else "Attacco Speciale"
            multiplier = selected_lv.skill_multiplier if selected_lv else 3.0
            costo_aura = selected_lv.skill_aura_cost if selected_lv else 60
            
            dmg_base = 10 + (stat_danno * 2) # Base dmg calc (10 + stat*2)
            
            # Oozaru Multiplier
            if selected_lv and "Oozaru" in selected_lv.nome:
                dmg_base *= 10
            attack_name = "Attacco"
            crit = False
            
            if mode == "spc":
                current_aura = utente_live.aura if utente_live.aura is not None else (60 + stat_aura * 5)
                if current_aura < costo_aura:
                    bot.answer_callback_query(call.id, f"❌ Aura insufficiente! Serve {costo_aura}.")
                    return
                # Consume Aura
                utente_live.aura = (utente_live.aura if utente_live.aura is not None else (60 + stat_aura * 5)) - costo_aura
                
                # Special Multiplier scales with Aura stat
                aura_multiplier = multiplier + (stat_aura * 0.05)
                dmg_base *= aura_multiplier
                attack_name = skill_name
            
            elif mode == "spc2":
                # Level Check
                unlock_lv = selected_lv.skill2_unlock_lv or 30
                if utente_live.livello < unlock_lv:
                    bot.answer_callback_query(call.id, f"🔒 Ti serve il livello {unlock_lv} per questa mossa!", show_alert=True)
                    return
                
                s2_cost = selected_lv.skill2_aura_cost or 100
                current_aura = utente_live.aura if utente_live.aura is not None else (60 + stat_aura * 5)
                if current_aura < s2_cost:
                    bot.answer_callback_query(call.id, f"❌ Aura insufficiente! Serve {s2_cost}.")
                    return
                
                # Consume Aura
                utente_live.aura = (utente_live.aura if utente_live.aura is not None else (60 + stat_aura * 5)) - s2_cost
                
                # Skill 2 Multiplier + Aura Stat bonus
                s2_base_mult = selected_lv.skill2_multiplier or 4.5
                s2_mult = s2_base_mult + (stat_aura * 0.05)
                
                if utente_live.stadio_crescita == 'adulto':
                    s2_mult *= 1.5
                
                dmg_base *= s2_mult
                attack_name = selected_lv.skill2_name or "Mossa Finale"

            # Crit Check
            crit_chance = stat_crit # e.g. 50 = 50%
            if random.randint(1, 100) <= crit_chance:
                dmg_base *= 2
                crit = True
                attack_name += " CRITICO"

            final_dmg = int(dmg_base)
            
            # 3. Apply Damage
            raid.hp_current = max(0, raid.hp_current - final_dmg)
            participant.dmg_total += final_dmg
            participant.last_attack_time = now
            
            log_msg = f"⚔️ {utente_live.nome} ha usato {attack_name}!\n💥 Danni: {final_dmg}"
            
            # 4. Check Death & Loot
            is_boss_dead = False
            if raid.hp_current <= 0:
                is_boss_dead = True
                raid.active = False
                raid.hp_current = 0
                
                total_raid_dmg = sum(p.dmg_total for p in session.query(RaidParticipant).filter_by(raid_id=raid.id).all())
                loot_msg = f"💀 **{boss.nome} è stato SCONFITTO!** 💀\n\n💰 Ricompense:\n"
                
                participants = session.query(RaidParticipant).filter_by(raid_id=raid.id).all()
                for p in participants:
                    share = p.dmg_total / total_raid_dmg if total_raid_dmg > 0 else 0
                    xp_gain = int(boss.xp_reward_total * share)
                    pts_gain = int(boss.points_reward_total * share)
                    
                    p_user = session.query(Utente).filter_by(id_telegram=p.user_id).first()
                    if p_user:
                        p_user.exp += xp_gain
                        p_user.points += pts_gain
                        loot_msg += f"👤 {p_user.nome}: {p.dmg_total} dmg -> {xp_gain} XP, {pts_gain} {PointsName}\n"
                        
                        active_season = session.query(Season).filter_by(active=True).first()
                        if active_season:
                            prog = session.query(UserSeasonProgress).filter_by(user_id=p.user_id, season_id=active_season.id).first()
                            if not prog:
                                prog = UserSeasonProgress(user_id=p.user_id, season_id=active_season.id, season_exp=0, season_level=1)
                                session.add(prog)
                                session.flush()
                            prog.season_exp += xp_gain

                        # --- NEW: Dungeon Key Drop (50% chance for seasonal bosses) ---
                        if active_season and boss.season_id == active_season.id:
                            if random.randint(1, 100) <= 50:
                                new_key = Collezionabili(
                                    id_telegram=str(p.user_id),
                                    oggetto="Chiave del Dungeon",
                                    data_acquisizione=datetime.datetime.now(),
                                    quantita=1
                                )
                                session.add(new_key)
                                loot_msg += f"🗝 **{p_user.nome}** ha trovato una **Chiave del Dungeon** rara!\n"

                        # --- Drop Semi di Fagiolo per l'Orto (60% chance) ---
                        if random.randint(1, 100) <= 60:
                            seed_drop = random.choice(["Seme di Balzar", "Seme Senzu Puro", "Seme Dorato"])
                            session.add(Collezionabili(
                                id_telegram=str(p.user_id),
                                oggetto=seed_drop,
                                data_acquisizione=datetime.datetime.now(),
                                quantita=1
                            ))
                            loot_msg += f"🌱 **{p_user.nome}** ha trovato un **{seed_drop}** per il Giardino!\n"
                
                # --- NEW: Achievement Boss Kill Check (Solo Fight Requirement) ---
                # Find achievements related to this boss
                target_achievements = session.query(Achievement).filter_by(tipo="boss_kill", requisito_valore=boss.nome).all()
                if target_achievements and len(participants) == 1:
                    p = participants[0] # The only participant
                    for ach in target_achievements:
                        ua = session.query(UserAchievement).filter_by(user_id=p.user_id, achievement_id=ach.id).first()
                        if not ua:
                            ua = UserAchievement(user_id=p.user_id, achievement_id=ach.id)
                            session.add(ua)
                        if not ua.completato:
                            ua.completato = True
                            ua.progresso_attuale = 1.0
                session.commit()
                
                # loot_msg stored to be sent after UI update
                pass
            
            # 5. Boss Retaliation (20% chance) - ONLY if boss still alive
            elif random.randint(1, 100) <= 20:
                # 5.1 Calculate Advanced Retaliation (Consistent with auto-attack)
                is_special = random.randint(1, 100) <= 15
                is_crit = random.randint(1, 100) <= 10
                
                boss_attack_name = "un colpo fisico"
                dmg_mult = 1.0
                
                if is_special:
                    boss_attack_name = random.choice([
                        "un'onda energetica", "un attacco d'aura", 
                        "un colpo brutale", "una tecnica rapida"
                    ])
                    dmg_mult = 1.5
                    
                final_boss_dmg = int(boss.atk * dmg_mult)
                
                if is_crit:
                    final_boss_dmg *= 2
                    boss_attack_name += " **CRITICO**"

                # --- NEWBIE PROTECTION (LV < 10) ---
                if utente_live.livello < 10:
                    max_hp = 50 + ((utente_live.stat_vita or 0) * 10)
                    damage_cap = int(max_hp * 0.33)
                    if final_boss_dmg > damage_cap:
                        final_boss_dmg = damage_cap

                utente_live.vita = max(0, utente_live.vita - final_boss_dmg)
                log_msg += f"\n⚠️ Il Boss ha contrattaccato con {boss_attack_name}! -{final_boss_dmg} HP a {utente_live.nome}"
            
            # Persist changes BEFORE updating UI
            session.commit()
            bot.answer_callback_query(call.id, f"Hai inflitto {final_dmg} danni!")
                
            # 6. Update UI (Delete Old, Send New)
            raid.last_log = log_msg
            
            # --- 6.1 Delete Old Message ---
            try:
                bot.delete_message(raid.chat_id, raid.message_id)
            except Exception as e_del:
                if "message to delete not found" not in str(e_del):
                    print(f"Raid Delete Error: {e_del}")

            # --- 6.2 Construct New Message ---
            blocks = 10
            filled = int(round(blocks * raid.hp_current / raid.hp_max))
            bar = "🟥" * filled + "⬜️" * (blocks - filled)
            
            msg_text = f"⚠️ **BOSS RAID: {boss.nome}** ⚠️\n"
            msg_text += f"❤️ Vita: [{bar}] {raid.hp_current}/{raid.hp_max}\n"
            msg_text += f"\n📜 **Ultima Azione**:\n{raid.last_log}"
            
            if is_boss_dead:
                msg_text += "\n\n❌ **SCONFITTO**"

            # --- 6.3 Send New & Update ID ---
            try:
                is_boss_dead = raid.hp_current <= 0 # Re-check status for message sequencing
                markup = None
                if not is_boss_dead:
                    markup = types.InlineKeyboardMarkup()
                    markup.row(
                        types.InlineKeyboardButton("⚔️ Attacca", callback_data=f"raid_atk_{raid.id}"),
                        types.InlineKeyboardButton("✨ Attacco Speciale", callback_data=f"raid_spc_{raid.id}")
                    )
                
                if boss.image_url:
                    try:
                        sent = bot.send_photo(raid.chat_id, boss.image_url, caption=msg_text, parse_mode='Markdown', reply_markup=markup)
                    except:
                        sent = bot.send_message(raid.chat_id, msg_text, parse_mode='Markdown', reply_markup=markup)
                else:
                    sent = bot.send_message(raid.chat_id, msg_text, parse_mode='Markdown', reply_markup=markup)
                
                raid.message_id = sent.message_id

                # --- 6.4 Send Loot Message LAST (if boss defeated) ---
                if is_boss_dead and 'loot_msg' in locals():
                    bot.send_message(raid.chat_id, loot_msg)

            except Exception as e_send:
                print(f"Raid Repost Error: {e_send}")

            session.commit()

        except Exception as e:
            print(f"Error in raid action: {e}")
            bot.answer_callback_query(call.id, "Errore generico raid")
        finally:
            session.close()
        return

    elif action in ["main_menu", "profilo_menu"]:
        try:
            bot.answer_callback_query(call.id)
            BotCommands(call.message, bot, user_id=user_id).handle_info(call=call)
        except Exception as e:
            print(f"Error in profile_menu callback: {e}")
            try: bot.answer_callback_query(call.id, "Errore nel caricamento del profilo.")
            except: pass
        return

    elif action == "ignore_oozaru_time":
        bot.answer_callback_query(call.id, "🌕 L'Oozaru appare solo di notte (18-03) con la Luna Piena!", show_alert=True)
        return

    elif action.startswith("set_char_"):
        char_id = int(action.replace("set_char_", ""))
        session = Database().Session()
        try:
            char = session.get(Livello, char_id)
            utente = session.query(Utente).filter_by(id_telegram=user_id).first()
            
            if char and utente:
                if utente.livello_selezionato == char_id:
                    # User re-selected the SAME character: Redirect to profile
                    bot.answer_callback_query(call.id, "Personaggio già attivo! Torno al profilo...")
                    BotCommands(call.message, bot, user_id=user_id).handle_info(call=call)
                else:
                    # New character selection
                    # Oozaru Transformation Logic
                    if char.nome == "Goku (Oozaru)":
                        now_hour = datetime.datetime.now().hour
                        # Allowed: 18:00 to 03:00
                        if not (now_hour >= 18 or now_hour < 3):
                            bot.answer_callback_query(call.id, "🌕 L'Oozaru può apparire solo di notte (18:00 - 03:00)!", show_alert=True)
                            session.close()
                            return
                        
                        if get_moon_phase_info() != "Full Moon":
                            bot.answer_callback_query(call.id, "🌑 Serve la Luna Piena per trasformarsi in Oozaru!", show_alert=True)
                            session.close()
                            return
                        
                        costo_aura = 100
                        if (utente.aura or 0) < costo_aura:
                            bot.answer_callback_query(call.id, f"⚡ Aura insufficiente! Ti servono {costo_aura} punti aura.", show_alert=True)
                            session.close()
                            return
                        
                        # Apply cost
                        utente.aura -= costo_aura
                        bot.answer_callback_query(call.id, "🌕 RRRRAAAAAARRRRGHHHHH!!! Ti sei trasformato!")
                    else:
                        bot.answer_callback_query(call.id, f"Hai selezionato: {char.nome}!")

                    Database().update_user(user_id, {'livello_selezionato': char_id, 'aura': utente.aura})
                    # Refresh Menu
                    BotCommands(call.message, bot, user_id=user_id).handle_choose_character_v2(call=call)
            else:
                bot.answer_callback_query(call.id, "Personaggio o utente non trovato.")
        except Exception as e:
            print(f"Error setting character: {e}")
            bot.answer_callback_query(call.id, "Errore nella selezione.")
        finally:
            session.close()
        return

def get_moon_phase_info():
    """
    Calculates lunar phase based on a 29.53 day cycle.
    Returns: 'Full Moon', 'Other'
    """
    # Known full moon: 2024-02-24 (approx)
    ref_date = datetime.datetime(2024, 2, 24, 18, 0)
    now = datetime.datetime.now()
    diff = now - ref_date
    cycle_days = 29.53059
    
    # Days since reference full moon
    days_passed = diff.total_seconds() / (24 * 3600)
    position = days_passed % cycle_days
    
    # Full moon window (+/- 1.5 days from peak for a 3-day window)
    if position < 1.5 or position > (cycle_days - 1.5):
        return "Full Moon"
    return "Other"

def aura_drain_job():

    """Background job to drain aura from transformed players."""
    session = Database().Session()
    try:
        # Fetch all users who are currently in a transformation
        transformed_users = session.query(Utente).join(
            Livello, Utente.livello_selezionato == Livello.id
        ).filter(Livello.is_transformation == True).all()

        for u in transformed_users:
            char = session.get(Livello, u.livello_selezionato)
            if not char: continue

            drain = char.aura_drain_rate or 1 # Default 1 if somehow 0
            curr_aura = u.aura if u.aura is not None else 60
            
            u.aura = max(0, curr_aura - drain)
            
            # Specific Oozaru Time Reversion (03:00 - 18:00)
            if char.nome == "Goku (Oozaru)":
                now_hour = datetime.datetime.now().hour
                is_artificial = u.artificial_moon_expiry and u.artificial_moon_expiry > datetime.datetime.now()
                
                if (now_hour >= 3 and now_hour < 18) and not is_artificial:
                    u.livello_selezionato = char.base_form_id or 11
                    try:
                        bot.send_message(u.id_telegram, "☀️ **IL SOLE SORGE!**\nLa luna è sparita e sei tornato normale.")
                    except: pass
                    continue # Skip aura check as we already reverted

            # Check for reversion
            if u.aura == 0:
                base_char_id = char.base_form_id or 11 # Revert to Goku Bambino as safe fallback
                u.livello_selezionato = base_char_id
                
                # Fetch base name for message
                base_char = session.get(Livello, base_char_id)
                base_name = base_char.nome if base_char else "Forma Base"
                
                try:
                    bot.send_message(u.id_telegram, f"⚠️ **AURA ESAURITA!**\nLa trasformazione **{char.nome}** si è sciolta. Sei tornato a **{base_name}**.")
                except: pass
        
        session.commit()
    except Exception as e:
        print(f"Error in aura_drain_job: {e}")
        session.rollback()
    finally:
        session.close()

def kamehouse_regen_job():
    """Background job to heal players in Kame House."""
    session = Database().Session()
    try:
        resting_users = session.query(Utente).filter_by(is_resting=True).all()
        for u in resting_users:
            eq_items = session.query(UserEquipment).filter_by(user_id=u.id_telegram, is_equipped=True).all()
            eq_vita = sum((e.bonus_vita or 0) for e in eq_items)
            eq_aura = sum((e.bonus_aura or 0) for e in eq_items)
            max_vita = 50 + (((u.stat_vita or 0) + eq_vita) * 10)
            max_aura = 60 + (((u.stat_aura or 0) + eq_aura) * 5)
            
            # Use explicit current values or defaults
            curr_vita = u.vita if u.vita is not None else 50
            curr_aura = u.aura if u.aura is not None else 60
            
            # Apply regen based on Kame House Level (Lv 1: +2, Lv 2: +4, Lv 3: +6, Lv 4: +8, Lv 5: +10)
            kh_level = 1
            if u.id_fazione:
                faz = session.query(Fazione).filter_by(id=u.id_fazione).first()
                if faz:
                    kh_level = getattr(faz, "kamehouse_level", 1) or 1
            regen_amt = min(10, max(2, kh_level * 2))

            if curr_vita < max_vita:
                u.vita = min(max_vita, curr_vita + regen_amt)
            
            if curr_aura < max_aura:
                u.aura = min(max_aura, curr_aura + regen_amt)
            
            # If full, kick out
            if (u.vita or 0) >= max_vita and (u.aura or 0) >= max_aura:
                u.is_resting = False
                try:
                    bot.send_message(u.id_telegram, "☀️ **Ti sei riposato a sufficienza!**\nSei tornato in piena forma e hai lasciato la Kame House. Buona fortuna!")
                except: pass
            
            # Notification every 10 minutes (only if still resting)
            elif datetime.datetime.now().minute % 10 == 0:
                 try:
                    msg_upd = f"🏠 **Aggiornamento Kame House**\n"
                    msg_upd += f"Stai riposando...\n\n"
                    msg_upd += f"❤️ **Vita**: {int(u.vita)}/{max_vita}\n"
                    msg_upd += f"💙 **Aura**: {int(u.aura)}/{max_aura}"
                    bot.send_message(u.id_telegram, msg_upd, parse_mode='Markdown')
                 except Exception as e_notify:
                     print(f"Error notifying kame house user: {e_notify}")
            
        session.commit()
    except Exception as e:
        print(f"Error in kamehouse_regen: {e}")
        session.rollback()
    finally:
        session.close()

def backup():
    doc = open('dbz.db', 'rb')
    bot.send_document(CANALE_LOG, doc, caption="Arseniolupin #database #backup")
    doc.close()

# Funzione per avviare il programma di promemoria
def start_reminder_program():
    # Imposta l'orario di esecuzione del promemoria
    schedule.every().day.at("09:00").do(backup)
    # Compattazione mensile degli ID (check interno per il primo del mese)
    schedule.every().day.at("00:00").do(compact_db_job)
    
    # Spawn Boss ogni 4 ore per ravvivare il gruppo (solo Boss di saga)
    schedule.every(4).hours.do(spawn_random_seasonal_boss, only_boss=True)
    
    # Contrattacco Boss ogni 60 secondi
    schedule.every(60).seconds.do(boss_auto_attack_job)
    
    # Rigenerazione Kame House ogni 60 secondi
    schedule.every(60).seconds.do(kamehouse_regen_job)
    
    # Check Inizio Raid (Iscrizioni) ogni 1 minuto
    schedule.every(1).minutes.do(check_raid_start_job)

    # Consumo Aura Trasformazioni ogni 60 secondi
    schedule.every(60).seconds.do(aura_drain_job)
    
    #schedule.every().day.at("20:00").do(inviaLivelli, 40)
    #schedule.every().monday.at("12:00").do(inviaUtentiPremium)

    # Avvia il loop per eseguire il programma di promemoria
    while True:
        schedule.run_pending()
        time.sleep(1)

# Thread per il polling del bot
def bot_polling_thread():
    bot.infinity_polling()

# Avvio del programma
if __name__ == "__main__":
    try:
        # Avvio del server web per il pannello utente
        web_host = getattr(settings, "WEB_HOST", "0.0.0.0")
        web_port = getattr(settings, "WEB_PORT", 5000)
        start_web_server_thread(host=web_host, port=web_port)

        # Creazione e avvio del thread per il polling del bot
        polling_thread = threading.Thread(target=bot_polling_thread)
        polling_thread.daemon = True # Make it a daemon so it dies with the main thread
        polling_thread.start()

        # Avvio del programma di promemoria nel thread principale
        start_reminder_program()
    except KeyboardInterrupt:
        print("\n🛑 Bot fermato manualmente (Ctrl+C).")
    except Exception as e:
        print(f"\n❌ Errore fatale all'avvio: {e}")
