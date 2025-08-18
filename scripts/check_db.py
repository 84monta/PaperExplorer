import sqlite3
from pathlib import Path

def check_downloaded_papers():
    db_path = Path(__file__).parent.parent / "data" / "database.db"
    
    if not db_path.exists():
        print(f"Database file not found at: {db_path}")
        return

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        query = "SELECT COUNT(*) FROM papers WHERE pdf_path IS NOT NULL AND pdf_path != ''"
        cursor.execute(query)
        count = cursor.fetchone()[0]
        
        print(f"Found {count} downloaded papers in the database.")
        
        conn.close()
        
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    check_downloaded_papers()
