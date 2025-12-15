import sqlite3
import random
from datetime import datetime, timedelta

conn = sqlite3.connect("restaurant.db")
cursor = conn.cursor()

def random_datetime():
    start = datetime.now() - timedelta(days=10)
    random_minutes = random.randint(30, 120)
    t_start = start + timedelta(days=random.randint(0, 14), hours=random.randint(10, 22))
    t_end = t_start + timedelta(minutes=random_minutes)
    return t_start.strftime("%Y-%m-%d %H:%M"), t_end.strftime("%Y-%m-%d %H:%M")

reservations = []

# Получаем список клиентов (если они есть)
clients = cursor.execute("SELECT ClientID FROM Clients").fetchall()
client_ids = [c[0] for c in clients] if clients else [None]

for _ in range(80):
    restaurant_id = random.randint(1, 10)
    table_id = random.randint( (restaurant_id - 1) * 20 + 1, restaurant_id * 20 )
    client_id = random.choice(client_ids)
    start, end = random_datetime()
    persons = random.randint(1, 6)
    status = random.choice(["Активна", "Отменена", "Завершена"])

    reservations.append((restaurant_id, client_id, table_id, start, end, persons, status))

cursor.executemany("""
    INSERT INTO Reservations (RestaurantID, ClientID, TableID, StartDateTime, EndDateTime, Persons, Status)
    VALUES (?, ?, ?, ?, ?, ?, ?)
""", reservations)

conn.commit()
conn.close()

print("✔ Добавлено 80 бронирований")
