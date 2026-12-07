import sqlite3

def run_migration():
    """Migrates the Fazione and Utente tables to support custom user factions."""
    db_path = "dbz.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # Fazione Table
        f_columns = [
            ("is_custom", "BOOLEAN DEFAULT 0"),
            ("creator_id", "INTEGER"),
            ("max_members", "INTEGER DEFAULT 50"),
            ("req_livello", "INTEGER DEFAULT 1"),
            ("is_open", "BOOLEAN DEFAULT 1")
        ]
        
        for col_name, col_type in f_columns:
            try:
                cursor.execute(f"ALTER TABLE fazione ADD COLUMN {col_name} {col_type}")
            except sqlite3.OperationalError:
                pass # Already exists
        
        # Utente Table
        try:
            cursor.execute("ALTER TABLE utente ADD COLUMN last_active DATETIME")
        except sqlite3.OperationalError:
            pass

        # Update base factions
        cursor.execute("UPDATE fazione SET max_members = 5, is_custom = 0 WHERE id IN (1, 2, 3)")
        
        conn.commit()
        print("Migrazione completata con successo! Colonne aggiunte e limiti impostati.")

    except Exception as e:
        print(f"Errore durante la migrazione: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    run_migration()
