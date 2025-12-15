import sqlite3
import random
from datetime import datetime, timedelta

conn = sqlite3.connect("restaurant.db")
cursor = conn.cursor()

positions = {
    "Директор": (600000, 700000),
    "Менеджер": (350000, 450000),
    "Администратор": (250000, 300000),
    "Официант": (180000, 220000),
    "Повар": (250000, 350000),
    "Бармен": (200000, 260000),
    "Уборщик": (120000, 150000)
}

first_names = [
    "Алихан", "Ерасыл", "Руслан", "Алдияр", "Нурсултан", "Арсен",
    "Амира", "Диана", "Аружан", "Камила", "София", "Айдана"
]

last_names = [
    "Иманов", "Сериков", "Дайров", "Ахметов", "Тлеубаев", "Жумагалиев",
    "Смагулов", "Султанов", "Касенов", "Жаксылыков", "Абишев", "Исмаилов"
]

def random_date():
    """Случайная дата найма за последние 3 года"""
    start = datetime.now() - timedelta(days=365 * 3)
    days = random.randint(1, 365 * 3)
    return (start + timedelta(days=days)).strftime("%Y-%m-%d")

all_employees = []

for restaurant_id in range(1, 11):
    print(f"Генерация сотрудников для ресторана {restaurant_id}")

    structure = [
        ("Директор", 1),
        ("Менеджер", 3),
        ("Администратор", 6),
        ("Официант", 10),
        ("Повар", 10),
        ("Бармен", 5),
        ("Уборщик", 5)
    ]

    for position, count in structure:
        salary_min, salary_max = positions[position]

        for _ in range(count):
            full_name = f"{random.choice(first_names)} {random.choice(last_names)}"
            hire_date = random_date()
            salary = random.randint(salary_min, salary_max)

            all_employees.append(
                (restaurant_id, full_name, position, None, hire_date, salary)
            )

cursor.executemany("""
    INSERT INTO Employees (RestaurantID, FullName, Position, Phone, HireDate, Salary)
    VALUES (?, ?, ?, ?, ?, ?)
""", all_employees)

conn.commit()
conn.close()

print("✔ Добавлено 400 сотрудников для всех ресторанов.")
