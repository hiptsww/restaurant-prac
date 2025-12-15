import sqlite3

conn = sqlite3.connect("restaurant.db")
cursor = conn.cursor()

all_tables = []

for restaurant_id in range(1, 11):  # всего 10 ресторанов
    table_number = 1
    for _ in range(20):  # 20 столов в ресторане
        seats = 2 if table_number <= 10 else 4  # первые 10 — маленькие, остальные большие
        all_tables.append((restaurant_id, table_number, seats, 1))
        table_number += 1

cursor.executemany("""
    INSERT INTO Tables (RestaurantID, TableNumber, Seats, IsActive)
    VALUES (?, ?, ?, ?)
""", all_tables)

conn.commit()
conn.close()

print("✔ Добавлено 200 столов (20 для каждого ресторана)")
    