"""
Database Export Utility
Exports database tables to CSV format for submission
"""
import sqlite3
import csv
import os


def export_table_to_csv(db_path: str, table_name: str, output_file: str):
    """Export a database table to CSV"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    cursor = conn.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    
    if not rows:
        print(f"  ⚠ Table '{table_name}' is empty")
        conn.close()
        return
    
    # Get column names
    columns = rows[0].keys()
    
    # Write to CSV
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        
        for row in rows:
            writer.writerow(dict(row))
    
    print(f"  ✓ Exported {len(rows)} rows to {output_file}")
    conn.close()


def main():
    """Export all tables"""
    db_path = "bank_system.db"
    
    if not os.path.exists(db_path):
        print(f"✗ Database not found: {db_path}")
        print("  Make sure you're running this from the phase2 directory")
        print("  and that the system has been run at least once.")
        return
    
    print("=" * 60)
    print("Database Export Utility")
    print("=" * 60)
    print()
    
    # Create exports directory
    export_dir = "database_exports"
    if not os.path.exists(export_dir):
        os.makedirs(export_dir)
        print(f"Created directory: {export_dir}")
    
    # Export tables
    tables = ['users', 'transfers', 'audit_log']
    
    for table in tables:
        print(f"\nExporting table: {table}")
        output_file = os.path.join(export_dir, f"{table}.csv")
        try:
            export_table_to_csv(db_path, table, output_file)
        except Exception as e:
            print(f"  ✗ Error: {e}")
    
    print("\n" + "=" * 60)
    print(f"Export complete! Files saved in '{export_dir}' directory")
    print("=" * 60)
    
    # Show statistics
    conn = sqlite3.connect(db_path)
    cursor = conn.execute("SELECT COUNT(*) as count FROM users")
    user_count = cursor.fetchone()[0]
    
    cursor = conn.execute("SELECT COUNT(*) as count FROM transfers")
    transfer_count = cursor.fetchone()[0]
    
    cursor = conn.execute("SELECT COUNT(*) as count FROM audit_log")
    log_count = cursor.fetchone()[0]
    
    print(f"\nDatabase Statistics:")
    print(f"  Users: {user_count}")
    print(f"  Transfers: {transfer_count}")
    print(f"  Audit Logs: {log_count}")
    
    conn.close()


if __name__ == "__main__":
    main()
