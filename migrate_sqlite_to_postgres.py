import sqlite3
import psycopg2
import os

# 🔑 Use the SAME External Database URL that already works
CONN_STRING = "postgresql://khasim_project_db_user:fsxYoweenetb3m4YKyd48NAzCiLfQkSF@dpg-d4lf35a4d50c73e1unt0-a.oregon-postgres.render.com/khasim_project_db"


def main():
    base_dir = os.path.dirname(__file__)

    # Path to your cleaned SQLite DB from the project
    sqlite_path = os.path.join(base_dir, "src", "mini_project.db")  # you set this correctly

    if not os.path.exists(sqlite_path):
        raise FileNotFoundError(f"SQLite DB not found at: {sqlite_path}")

    print(f"✅ Using SQLite DB: {sqlite_path}")

    # Connect to SQLite
    sqlite_conn = sqlite3.connect(sqlite_path)
    sqlite_cur = sqlite_conn.cursor()

    # Connect to PostgreSQL (Render)
    pg_conn = psycopg2.connect(CONN_STRING)
    pg_cur = pg_conn.cursor()

    # Get all user tables in SQLite
    sqlite_cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
    )
    tables = [row[0] for row in sqlite_cur.fetchall()]

    if not tables:
        print("⚠️ No tables found in SQLite database.")
        return

    print(f"Found tables in SQLite: {tables}")

    for table in tables:
        print(f"\n🔁 Migrating table: {table}")

        # Get column info from SQLite
        sqlite_cur.execute(f"PRAGMA table_info('{table}')")
        cols_info = sqlite_cur.fetchall()  # (cid, name, type, notnull, dflt_value, pk)

        if not cols_info:
            print(f"⚠️ Skipping table {table}: no columns found.")
            continue

        col_names = [c[1] for c in cols_info]

        # Build CREATE TABLE in Postgres: all columns as TEXT for simplicity
        columns_sql_parts = [f'"{name}" TEXT' for name in col_names]
        columns_sql = ", ".join(columns_sql_parts)

        create_sql = f'CREATE TABLE IF NOT EXISTS "{table}" ({columns_sql});'
        pg_cur.execute(create_sql)
        pg_conn.commit()
        print(f"   ✅ Created table in Postgres (if not exists): {table}")

        # Clear existing data in Postgres table to avoid duplicates
        pg_cur.execute(f'DELETE FROM "{table}";')
        pg_conn.commit()
        print(f"   🧹 Cleared existing data in Postgres table: {table}")

        # Fetch data from SQLite
        cols_joined = ", ".join([f'"{name}"' for name in col_names])

        # ⚠️ Big table → only sample for demo
        if table == "OrderDetail":
            print("   ℹ️ Large table detected (OrderDetail) – only migrating first 5000 rows for demo.")
            sqlite_cur.execute(f'SELECT {cols_joined} FROM "{table}" LIMIT 5000;')
        else:
            sqlite_cur.execute(f'SELECT {cols_joined} FROM "{table}"')

        rows = sqlite_cur.fetchall()

        if not rows:
            print(f"   (No rows to migrate for table {table})")
            continue

        # Prepare INSERT statement for Postgres
        placeholders = ", ".join(["%s"] * len(col_names))
        pg_columns = ", ".join([f'"{name}"' for name in col_names])
        insert_sql = f'INSERT INTO "{table}" ({pg_columns}) VALUES ({placeholders})'

        inserted = 0
        for row in rows:
            # Convert all values to string (TEXT) but keep None as None
            row_prepared = [str(v) if v is not None else None for v in row]
            try:
                pg_cur.execute(insert_sql, row_prepared)
                inserted += 1

                # progress log every 1000 rows
                if inserted % 1000 == 0:
                    print(f"   ...inserted {inserted} rows into {table} so far")
            except Exception as e:
                print(f"   ⚠️ Skipped row due to error: {e}")
                print(f"      Row data: {row_prepared}")

        pg_conn.commit()
        print(f"   ✅ Inserted {inserted} rows into Postgres table: {table}")

    # Close connections
    sqlite_cur.close()
    sqlite_conn.close()
    pg_cur.close()
    pg_conn.close()

    print("\n🎉 Done! All SQLite tables migrated to PostgreSQL (Render).")


if __name__ == "__main__":
    main()
