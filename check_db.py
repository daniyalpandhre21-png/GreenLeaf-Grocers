import sqlite3

# Connect to database
conn = sqlite3.connect("greenleaf.db")

# Create cursor
cursor = conn.cursor()

# Get all table names
cursor.execute("""
SELECT name
FROM sqlite_master
WHERE type = 'table'
""")

tables = cursor.fetchall()

print("Tables in GreenLeaf Database:")

for table in tables:
    print(table[0])

conn.close()