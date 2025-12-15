import sqlite3
import random
from datetime import datetime, timedelta

conn = sqlite3.connect("restaurant.db")
cursor = conn.cursor()

# Получаем блюд
dishes = cursor.execute("SELECT DishID, Price, RestaurantID FROM Dishes").fetchall()

orders = []
order_items = []

def random_date():
    return (datetime.now() - timedelta(days=random.randint(0, 7))).strftime("%Y-%m-%d %H:%M")

order_id = 1

for _ in range(100):  # 100 заказов
    restaurant_id = random.randint(1, 10)
    client_id = None
    table_id = random.randint((restaurant_id - 1) * 20 + 1, restaurant_id * 20)
    date_time = random_date()
    status = random.choice(["Новый", "В работе", "Оплачен", "Отменён"])

    orders.append((restaurant_id, client_id, table_id, date_time, 0, status))
    order_id += 1

cursor.executemany("""
    INSERT INTO Orders (RestaurantID, ClientID, TableID, OrderDateTime, TotalAmount, Status)
    VALUES (?, ?, ?, ?, ?, ?)
""", orders)

# Получаем ID заказов
order_ids = cursor.execute("SELECT OrderID FROM Orders").fetchall()
order_ids = [o[0] for o in order_ids]

# создаем позиции
for oid in order_ids:
    items_count = random.randint(1, 5)
    chosen = random.choices(dishes, k=items_count)

    for d in chosen:
        dish_id = d[0]
        price = d[1]
        quantity = random.randint(1, 3)
        order_items.append((oid, dish_id, quantity, price))

cursor.executemany("""
    INSERT INTO OrderItems (OrderID, DishID, Quantity, Price)
    VALUES (?, ?, ?, ?)
""", order_items)

# обновляем суммы
cursor.execute("""
UPDATE Orders 
SET TotalAmount = (
    SELECT SUM(Quantity * Price) 
    FROM OrderItems 
    WHERE OrderItems.OrderID = Orders.OrderID
)
""")

conn.commit()
conn.close()

print("✔ Добавлено 100 заказов и 300 позиций")
