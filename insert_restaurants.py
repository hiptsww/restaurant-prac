import sqlite3

data = [
    ('Skyline Grill', 'Astana', 'ул. Кабанбай Батыра 12', '+7 701 123 45 67', '10:00–23:00'),
    ('Nomad Steak House', 'Astana', 'пр. Туран 25', '+7 702 555 21 11', '11:00–00:00'),
    ('Altyn Garden', 'Almaty', 'ул. Абая 88', '+7 777 111 00 55', '09:00–22:00'),
    ('Ocean Breeze Sushi', 'Almaty', 'ул. Сейфуллина 144', '+7 700 222 33 44', '12:00–23:30'),
    ('Desert Rose Cafe', 'Shymkent', 'ул. Байтурсынова 55', '+7 701 987 65 43', '08:00–23:00'),
    ('KazFusion Gastro Bar', 'Astana', 'пр. Мәңгілік Ел 21', '+7 705 121 21 21', '12:00–02:00'),
    ('Golden Spoon Family Restaurant', 'Karaganda', 'ул. Ермекова 77', '+7 708 334 12 22', '10:00–22:00'),
    ('Silk Road Diner', 'Taraz', 'ул. Толе би 18', '+7 706 888 77 66', '09:00–21:00'),
    ('Mountain Flame Grill', 'Oskemen', 'пр. Назарбаева 9', '+7 707 333 99 00', '11:00–23:00'),
    ('Caspian Breeze Seafood', 'Aktau', 'ул. 15 мкр, дом 22', '+7 701 222 55 88', '12:00–22:00'),
]

conn = sqlite3.connect("restaurant.db")
cursor = conn.cursor()

cursor.executemany("""
    INSERT INTO Restaurants (Name, City, Address, Phone, OpeningHours)
    VALUES (?, ?, ?, ?, ?)
""", data)

conn.commit()
conn.close()

print("Готово! 10 ресторанов добавлены.")
