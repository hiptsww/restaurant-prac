import sqlite3
from werkzeug.security import generate_password_hash

DB_NAME = "restaurant.db"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

-- ==========================
-- РЕСТОРАНЫ
-- ==========================
CREATE TABLE IF NOT EXISTS Restaurants (
    RestaurantID     INTEGER PRIMARY KEY AUTOINCREMENT,
    Name             TEXT NOT NULL,
    City             TEXT,
    Address          TEXT,
    Phone            TEXT,
    OpeningHours     TEXT
);

-- ==========================
-- СТОЛЫ В РЕСТОРАНЕ
-- ==========================
CREATE TABLE IF NOT EXISTS Tables (
    TableID          INTEGER PRIMARY KEY AUTOINCREMENT,
    RestaurantID     INTEGER NOT NULL,
    TableNumber      INTEGER NOT NULL,
    Seats            INTEGER NOT NULL,
    IsActive         INTEGER NOT NULL DEFAULT 1, -- 1 = активен, 0 = не используется
    FOREIGN KEY (RestaurantID) REFERENCES Restaurants(RestaurantID)
        ON UPDATE CASCADE ON DELETE CASCADE
);

-- ==========================
-- СОТРУДНИКИ
-- ==========================
CREATE TABLE IF NOT EXISTS Employees (
    EmployeeID       INTEGER PRIMARY KEY AUTOINCREMENT,
    RestaurantID     INTEGER NOT NULL,
    FullName         TEXT NOT NULL,
    Position         TEXT NOT NULL,       -- официант, повар, админ и т.д.
    Phone            TEXT,
    HireDate         TEXT,                -- формат YYYY-MM-DD
    Salary           REAL,
    FOREIGN KEY (RestaurantID) REFERENCES Restaurants(RestaurantID)
        ON UPDATE CASCADE ON DELETE CASCADE
);

-- ==========================
-- КЛИЕНТЫ
-- ==========================
CREATE TABLE IF NOT EXISTS Clients (
    ClientID         INTEGER PRIMARY KEY AUTOINCREMENT,
    FullName         TEXT,
    Phone            TEXT,
    Email            TEXT
);

-- ==========================
-- БЛЮДА (МЕНЮ)
-- ==========================
CREATE TABLE IF NOT EXISTS Dishes (
    DishID           INTEGER PRIMARY KEY AUTOINCREMENT,
    RestaurantID     INTEGER NOT NULL,
    Name             TEXT NOT NULL,
    Category         TEXT,                -- салат, суп, десерт и т.д.
    Price            REAL NOT NULL,
    IsAvailable      INTEGER NOT NULL DEFAULT 1, -- 1 = в наличии, 0 = нет
    FOREIGN KEY (RestaurantID) REFERENCES Restaurants(RestaurantID)
        ON UPDATE CASCADE ON DELETE CASCADE
);

-- ==========================
-- ЗАКАЗЫ
-- ==========================
CREATE TABLE IF NOT EXISTS Orders (
    OrderID          INTEGER PRIMARY KEY AUTOINCREMENT,
    RestaurantID     INTEGER NOT NULL,
    ClientID         INTEGER,             -- может быть NULL (гость без регистрации)
    TableID          INTEGER,             -- может быть NULL (доставка/самовывоз)
    OrderDateTime    TEXT NOT NULL,       -- формат YYYY-MM-DD HH:MM
    TotalAmount      REAL NOT NULL DEFAULT 0,
    Status           TEXT NOT NULL DEFAULT 'Новый',  -- Новый, В работе, Оплачен, Отменён
    FOREIGN KEY (RestaurantID) REFERENCES Restaurants(RestaurantID)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (ClientID) REFERENCES Clients(ClientID)
        ON UPDATE CASCADE ON DELETE SET NULL,
    FOREIGN KEY (TableID) REFERENCES Tables(TableID)
        ON UPDATE CASCADE ON DELETE SET NULL
);

-- ==========================
-- ПОЗИЦИИ ЗАКАЗА
-- ==========================
CREATE TABLE IF NOT EXISTS OrderItems (
    OrderItemID      INTEGER PRIMARY KEY AUTOINCREMENT,
    OrderID          INTEGER NOT NULL,
    DishID           INTEGER NOT NULL,
    Quantity         INTEGER NOT NULL DEFAULT 1,
    Price            REAL NOT NULL,       -- цена за единицу на момент заказа
    FOREIGN KEY (OrderID) REFERENCES Orders(OrderID)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (DishID) REFERENCES Dishes(DishID)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- ==========================
-- БРОНИРОВАНИЕ СТОЛИКОВ
-- ==========================
CREATE TABLE IF NOT EXISTS Reservations (
    ReservationID    INTEGER PRIMARY KEY AUTOINCREMENT,
    RestaurantID     INTEGER NOT NULL,
    ClientID         INTEGER,
    TableID          INTEGER,
    StartDateTime    TEXT NOT NULL,       -- начало брони
    EndDateTime      TEXT NOT NULL,       -- конец брони
    Persons          INTEGER NOT NULL,
    Status           TEXT NOT NULL DEFAULT 'Активна',  -- Активна, Отменена, Завершена
    FOREIGN KEY (RestaurantID) REFERENCES Restaurants(RestaurantID)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (ClientID) REFERENCES Clients(ClientID)
        ON UPDATE CASCADE ON DELETE SET NULL,
    FOREIGN KEY (TableID) REFERENCES Tables(TableID)
        ON UPDATE CASCADE ON DELETE SET NULL
);
"""


def create_db():
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()
        # Включаем поддержку внешних ключей
        cursor.execute("PRAGMA foreign_keys = ON;")
        # Создаём основные таблицы
        cursor.executescript(SCHEMA_SQL)

        # ------------------------------
        # Таблица пользователей (Users)
        # ------------------------------
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS Users (
            UserID INTEGER PRIMARY KEY AUTOINCREMENT,
            Username TEXT NOT NULL UNIQUE,
            PasswordHash TEXT NOT NULL,
            Role TEXT NOT NULL DEFAULT 'admin'
        );
        """)

        # создаём админа admin / 1234, если его ещё нет
        admin_username = "admin"
        admin_password = "1234"

        password_hash = generate_password_hash(admin_password)

        cursor.execute("""
            INSERT OR IGNORE INTO Users (Username, PasswordHash, Role)
            VALUES (?, ?, 'admin')
        """, (admin_username, password_hash))

        conn.commit()
        print("База данных и таблицы успешно созданы в файле:", DB_NAME)
        print("Пользователь admin/1234 готов.")
    finally:
        conn.close()


if __name__ == "__main__":
    create_db()
