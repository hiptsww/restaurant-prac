from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from functools import wraps
import sqlite3

DB_NAME = "restaurant.db"

app = Flask(__name__)
app.secret_key = "my_super_secret_key_12345"  # поменяй на любой текст


# ===============================
#      БАЗА ДАННЫХ
# ===============================

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


# ===============================
#     ПРОВЕРКА АВТОРИЗАЦИИ
# ===============================

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return wrapper


# ===============================
#     ПРОВЕРКА РОЛЕЙ (admin/user)
# ===============================

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            user_role = session.get("role")
            if not user_role:
                return redirect(url_for("login"))

            if user_role not in roles:
                flash("У вас нет прав доступа", "danger")
                return redirect(url_for("index"))

            return f(*args, **kwargs)
        return wrapper
    return decorator



# ===============================
#         АВТОРИЗАЦИЯ
# ===============================

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM Users WHERE Username = ?", (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["PasswordHash"], password):

            session["user_id"] = user["UserID"]
            session["username"] = user["Username"]
            session["role"] = user["Role"]

            flash("Добро пожаловать!", "success")

            next_url = request.args.get("next")
            return redirect(next_url or url_for("index"))

        flash("Неверный логин или пароль", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("login"))
@app.route("/guest")
def guest_login():
    session["user_id"] = -1          # фейковый ID гостя
    session["username"] = "Гость"    # отображаемое имя
    session["role"] = "user"         # роль user

    flash("Вы вошли как гость", "info")
    return redirect(url_for("index"))


# ===============================
#            ГЛАВНАЯ
# ===============================

@app.route("/")
@login_required
def index():
    return render_template("index.html")

# ===============================
#          РЕСТОРАНЫ
# ===============================

@app.route("/restaurants")
@login_required
def restaurants_list():
    conn = get_db()
    restaurants = conn.execute("SELECT * FROM Restaurants ORDER BY Name").fetchall()
    conn.close()
    return render_template("restaurants_list.html", restaurants=restaurants)


@app.route("/restaurants/create", methods=["GET", "POST"])
@login_required
@role_required("admin")
def restaurant_create():
    if request.method == "POST":
        name = request.form.get("name")
        city = request.form.get("city")
        address = request.form.get("address")
        phone = request.form.get("phone")
        opening_hours = request.form.get("opening_hours")

        conn = get_db()
        conn.execute("""
            INSERT INTO Restaurants (Name, City, Address, Phone, OpeningHours)
            VALUES (?, ?, ?, ?, ?)
        """, (name, city, address, phone, opening_hours))
        conn.commit()
        conn.close()

        return redirect(url_for("restaurants_list"))

    return render_template("restaurant_form.html", action="create", restaurant=None)


@app.route("/restaurants/<int:restaurant_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def restaurant_edit(restaurant_id):
    conn = get_db()

    if request.method == "POST":
        data = (
            request.form.get("name"),
            request.form.get("city"),
            request.form.get("address"),
            request.form.get("phone"),
            request.form.get("opening_hours"),
            restaurant_id
        )

        conn.execute("""
            UPDATE Restaurants
            SET Name=?, City=?, Address=?, Phone=?, OpeningHours=?
            WHERE RestaurantID=?
        """, data)
        conn.commit()
        conn.close()

        return redirect(url_for("restaurants_list"))

    restaurant = conn.execute("SELECT * FROM Restaurants WHERE RestaurantID=?", (restaurant_id,)).fetchone()
    conn.close()
    return render_template("restaurant_form.html", action="edit", restaurant=restaurant)


@app.route("/restaurants/<int:restaurant_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def restaurant_delete(restaurant_id):
    conn = get_db()
    conn.execute("DELETE FROM Restaurants WHERE RestaurantID=?", (restaurant_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("restaurants_list"))


# ===============================
#             БЛЮДА
# ===============================

@app.route("/dishes")
@login_required
def dishes_list():
    restaurant_id = request.args.get("restaurant_id")
    conn = get_db()

    restaurants = conn.execute("SELECT RestaurantID, Name FROM Restaurants ORDER BY Name").fetchall()

    if restaurant_id:
        dishes = conn.execute("""
            SELECT D.*, R.Name AS RestaurantName
            FROM Dishes D
            JOIN Restaurants R ON D.RestaurantID = R.RestaurantID
            WHERE D.RestaurantID = ?
            ORDER BY D.Name
        """, (restaurant_id,)).fetchall()
    else:
        dishes = conn.execute("""
            SELECT D.*, R.Name AS RestaurantName
            FROM Dishes D
            JOIN Restaurants R ON D.RestaurantID = R.RestaurantID
            ORDER BY R.Name, D.Name
        """).fetchall()

    conn.close()
    return render_template("dishes_list.html", dishes=dishes, restaurants=restaurants, selected_restaurant_id=restaurant_id)


@app.route("/dishes/create", methods=["GET", "POST"])
@login_required
@role_required("admin")
def dish_create():
    conn = get_db()
    restaurants = conn.execute("SELECT RestaurantID, Name FROM Restaurants ORDER BY Name").fetchall()

    if request.method == "POST":
        data = (
            request.form.get("restaurant_id"),
            request.form.get("name"),
            request.form.get("category"),
            request.form.get("price"),
            1 if request.form.get("is_available") == "on" else 0
        )

        conn.execute("""
            INSERT INTO Dishes (RestaurantID, Name, Category, Price, IsAvailable)
            VALUES (?, ?, ?, ?, ?)
        """, data)
        conn.commit()
        conn.close()

        return redirect(url_for("dishes_list"))

    conn.close()
    return render_template("dish_form.html", action="create", dish=None, restaurants=restaurants)


@app.route("/dishes/<int:dish_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def dish_edit(dish_id):
    conn = get_db()
    restaurants = conn.execute("SELECT RestaurantID, Name FROM Restaurants ORDER BY Name").fetchall()

    if request.method == "POST":
        data = (
            request.form.get("restaurant_id"),
            request.form.get("name"),
            request.form.get("category"),
            request.form.get("price"),
            1 if request.form.get("is_available") == "on" else 0,
            dish_id
        )

        conn.execute("""
            UPDATE Dishes
            SET RestaurantID=?, Name=?, Category=?, Price=?, IsAvailable=?
            WHERE DishID=?
        """, data)
        conn.commit()
        conn.close()

        return redirect(url_for("dishes_list"))

    dish = conn.execute("SELECT * FROM Dishes WHERE DishID=?", (dish_id,)).fetchone()
    conn.close()

    return render_template("dish_form.html", action="edit", dish=dish, restaurants=restaurants)


@app.route("/dishes/<int:dish_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def dish_delete(dish_id):
    conn = get_db()
    conn.execute("DELETE FROM Dishes WHERE DishID=?", (dish_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("dishes_list"))


# ===============================
#          СОТРУДНИКИ
# ===============================

@app.route("/employees")
@login_required
def employees_list():
    restaurant_id = request.args.get("restaurant_id")
    conn = get_db()

    restaurants = conn.execute("SELECT * FROM Restaurants ORDER BY Name").fetchall()

    if restaurant_id:
        employees = conn.execute("""
            SELECT E.*, R.Name AS RestaurantName
            FROM Employees E
            JOIN Restaurants R ON E.RestaurantID = R.RestaurantID
            WHERE E.RestaurantID=?
            ORDER BY E.FullName
        """, (restaurant_id,)).fetchall()
    else:
        employees = conn.execute("""
            SELECT E.*, R.Name AS RestaurantName
            FROM Employees E
            JOIN Restaurants R ON E.RestaurantID = R.RestaurantID
            ORDER BY R.Name, E.FullName
        """).fetchall()

    conn.close()
    return render_template("employees_list.html", employees=employees,
                           restaurants=restaurants, selected_restaurant_id=restaurant_id)


@app.route("/employees/create", methods=["GET", "POST"])
@login_required
@role_required("admin")
def employee_create():
    conn = get_db()
    restaurants = conn.execute("SELECT RestaurantID, Name FROM Restaurants ORDER BY Name").fetchall()

    if request.method == "POST":
        data = (
            request.form.get("restaurant_id"),
            request.form.get("fullname"),
            request.form.get("position"),
            request.form.get("phone"),
            request.form.get("hire_date"),
            request.form.get("salary")
        )

        conn.execute("""
            INSERT INTO Employees (RestaurantID, FullName, Position, Phone, HireDate, Salary)
            VALUES (?, ?, ?, ?, ?, ?)
        """, data)
        conn.commit()
        conn.close()

        return redirect(url_for("employees_list"))

    conn.close()
    return render_template("employee_form.html", action="create", employee=None, restaurants=restaurants)


@app.route("/employees/<int:employee_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def employee_edit(employee_id):
    conn = get_db()
    restaurants = conn.execute("SELECT RestaurantID, Name FROM Restaurants ORDER BY Name").fetchall()

    if request.method == "POST":
        data = (
            request.form.get("restaurant_id"),
            request.form.get("fullname"),
            request.form.get("position"),
            request.form.get("phone"),
            request.form.get("hire_date"),
            request.form.get("salary"),
            employee_id
        )

        conn.execute("""
            UPDATE Employees
            SET RestaurantID=?, FullName=?, Position=?, Phone=?, HireDate=?, Salary=?
            WHERE EmployeeID=?
        """, data)
        conn.commit()
        conn.close()

        return redirect(url_for("employees_list"))

    employee = conn.execute("SELECT * FROM Employees WHERE EmployeeID=?", (employee_id,)).fetchone()
    conn.close()

    return render_template("employee_form.html", action="edit", employee=employee, restaurants=restaurants)


@app.route("/employees/<int:employee_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def employee_delete(employee_id):
    conn = get_db()
    conn.execute("DELETE FROM Employees WHERE EmployeeID=?", (employee_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("employees_list"))

# ===============================
#           СТОЛИКИ
# ===============================

@app.route("/tables")
@login_required
def tables_list():
    restaurant_id = request.args.get("restaurant_id")
    conn = get_db()

    restaurants = conn.execute("SELECT * FROM Restaurants ORDER BY Name").fetchall()

    if restaurant_id:
        tables = conn.execute("""
            SELECT T.*, R.Name AS RestaurantName
            FROM Tables T
            JOIN Restaurants R ON T.RestaurantID = R.RestaurantID
            WHERE T.RestaurantID = ?
            ORDER BY T.TableNumber
        """, (restaurant_id,)).fetchall()
    else:
        tables = conn.execute("""
            SELECT T.*, R.Name AS RestaurantName
            FROM Tables T
            JOIN Restaurants R ON T.RestaurantID = R.RestaurantID
            ORDER BY R.Name, T.TableNumber
        """).fetchall()

    conn.close()
    return render_template("tables_list.html", tables=tables,
                           restaurants=restaurants, selected_restaurant_id=restaurant_id)


@app.route("/tables/create", methods=["GET", "POST"])
@login_required
@role_required("admin")
def table_create():
    conn = get_db()
    restaurants = conn.execute("SELECT RestaurantID, Name FROM Restaurants ORDER BY Name").fetchall()

    if request.method == "POST":
        data = (
            request.form.get("restaurant_id"),
            request.form.get("table_number"),
            request.form.get("seats"),
            1 if request.form.get("is_active") == "on" else 0
        )

        conn.execute("""
            INSERT INTO Tables (RestaurantID, TableNumber, Seats, IsActive)
            VALUES (?, ?, ?, ?)
        """, data)
        conn.commit()
        conn.close()

        return redirect(url_for("tables_list"))

    conn.close()
    return render_template("table_form.html", action="create", table=None, restaurants=restaurants)


@app.route("/tables/<int:table_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def table_edit(table_id):
    conn = get_db()
    restaurants = conn.execute("SELECT RestaurantID, Name FROM Restaurants ORDER BY Name").fetchall()

    if request.method == "POST":
        data = (
            request.form.get("restaurant_id"),
            request.form.get("table_number"),
            request.form.get("seats"),
            1 if request.form.get("is_active") == "on" else 0,
            table_id
        )

        conn.execute("""
            UPDATE Tables
            SET RestaurantID=?, TableNumber=?, Seats=?, IsActive=?
            WHERE TableID=?
        """, data)
        conn.commit()
        conn.close()

        return redirect(url_for("tables_list"))

    table = conn.execute("SELECT * FROM Tables WHERE TableID=?", (table_id,)).fetchone()
    conn.close()
    return render_template("table_form.html", action="edit", table=table, restaurants=restaurants)


@app.route("/tables/<int:table_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def table_delete(table_id):
    conn = get_db()
    conn.execute("DELETE FROM Tables WHERE TableID=?", (table_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("tables_list"))


# ===============================
#        БРОНИРОВАНИЯ
# ===============================

@app.route("/reservations")
@login_required
@role_required("admin")
def reservations_list():
    restaurant_id = request.args.get("restaurant_id")
    conn = get_db()

    restaurants = conn.execute("SELECT * FROM Restaurants ORDER BY Name").fetchall()

    if restaurant_id:
        reservations = conn.execute("""
            SELECT Rv.*, 
                   C.FullName AS ClientName,
                   T.TableNumber,
                   Rt.Name AS RestaurantName
            FROM Reservations Rv
            JOIN Restaurants Rt ON Rv.RestaurantID = Rt.RestaurantID
            LEFT JOIN Clients C ON Rv.ClientID = C.ClientID
            LEFT JOIN Tables T ON Rv.TableID = T.TableID
            WHERE Rv.RestaurantID = ?
            ORDER BY Rv.StartDateTime DESC
        """, (restaurant_id,)).fetchall()
    else:
        reservations = conn.execute("""
            SELECT Rv.*, 
                   C.FullName AS ClientName,
                   T.TableNumber,
                   Rt.Name AS RestaurantName
            FROM Reservations Rv
            JOIN Restaurants Rt ON Rv.RestaurantID = Rt.RestaurantID
            LEFT JOIN Clients C ON Rv.ClientID = C.ClientID
            LEFT JOIN Tables T ON Rv.TableID = T.TableID
            ORDER BY Rv.StartDateTime DESC
        """).fetchall()

    conn.close()
    return render_template("reservations_list.html", reservations=reservations,
                           restaurants=restaurants, selected_restaurant_id=restaurant_id)


@app.route("/reservations/create", methods=["GET", "POST"])
@login_required
@role_required("admin")
def reservation_create():
    conn = get_db()

    restaurants = conn.execute("SELECT * FROM Restaurants ORDER BY Name").fetchall()
    tables = conn.execute("SELECT * FROM Tables ORDER BY TableNumber").fetchall()
    clients = conn.execute("SELECT * FROM Clients ORDER BY FullName").fetchall()

    if request.method == "POST":
        data = (
            request.form.get("restaurant_id"),
            request.form.get("client_id") or None,
            request.form.get("table_id"),
            request.form.get("start"),
            request.form.get("end"),
            request.form.get("persons"),
            request.form.get("status")
        )

        conn.execute("""
            INSERT INTO Reservations 
            (RestaurantID, ClientID, TableID, StartDateTime, EndDateTime, Persons, Status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, data)
        conn.commit()
        conn.close()

        return redirect(url_for("reservations_list"))

    conn.close()
    return render_template("reservation_form.html",
                           action="create",
                           reservation=None,
                           restaurants=restaurants,
                           tables=tables,
                           clients=clients)


@app.route("/reservations/<int:reservation_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def reservation_edit(reservation_id):
    conn = get_db()

    restaurants = conn.execute("SELECT * FROM Restaurants ORDER BY Name").fetchall()
    tables = conn.execute("SELECT * FROM Tables ORDER BY TableNumber").fetchall()
    clients = conn.execute("SELECT * FROM Clients ORDER BY FullName").fetchall()

    reservation = conn.execute("SELECT * FROM Reservations WHERE ReservationID=?", (reservation_id,)).fetchone()

    if request.method == "POST":
        data = (
            request.form.get("restaurant_id"),
            request.form.get("client_id") or None,
            request.form.get("table_id"),
            request.form.get("start"),
            request.form.get("end"),
            request.form.get("persons"),
            request.form.get("status"),
            reservation_id
        )

        conn.execute("""
            UPDATE Reservations
            SET RestaurantID=?, ClientID=?, TableID=?, StartDateTime=?, EndDateTime=?, Persons=?, Status=?
            WHERE ReservationID=?
        """, data)
        conn.commit()
        conn.close()

        return redirect(url_for("reservations_list"))

    conn.close()
    return render_template("reservation_form.html",
                           action="edit",
                           reservation=reservation,
                           restaurants=restaurants,
                           tables=tables,
                           clients=clients)


@app.route("/reservations/<int:reservation_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def reservation_delete(reservation_id):
    conn = get_db()
    conn.execute("DELETE FROM Reservations WHERE ReservationID = ?", (reservation_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("reservations_list"))

# ===============================
#            ЗАКАЗЫ
# ===============================

@app.route("/orders")
@login_required
@role_required("admin", "user")
def orders_list():
    conn = get_db()
    orders = conn.execute("""
        SELECT O.OrderID, O.OrderDateTime, O.TotalAmount, O.Status,
               C.FullName AS ClientName,
               R.Name AS RestaurantName,
               T.TableNumber
        FROM Orders O
        JOIN Restaurants R ON O.RestaurantID = R.RestaurantID
        LEFT JOIN Clients C ON O.ClientID = C.ClientID
        LEFT JOIN Tables T ON O.TableID = T.TableID
        ORDER BY O.OrderID DESC
    """).fetchall()
    conn.close()
    return render_template("orders_list.html", orders=orders)


@app.route("/orders/create", methods=["GET", "POST"])
@login_required
@role_required("admin", "user")
def order_create():
    conn = get_db()

    restaurants = conn.execute("SELECT * FROM Restaurants ORDER BY Name").fetchall()
    clients = conn.execute("SELECT * FROM Clients ORDER BY FullName").fetchall()
    tables = conn.execute("SELECT * FROM Tables ORDER BY TableNumber").fetchall()

    if request.method == "POST":
        restaurant_id = request.form.get("restaurant_id")
        client_id = request.form.get("client_id") or None
        table_id = request.form.get("table_id") or None

        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO Orders (RestaurantID, ClientID, TableID, OrderDateTime, TotalAmount, Status)
            VALUES (?, ?, ?, datetime('now'), 0, 'Новый')
        """, (restaurant_id, client_id, table_id))

        order_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return redirect(url_for("order_edit", order_id=order_id))

    conn.close()
    return render_template("order_form.html",
                           action="create",
                           order=None,
                           restaurants=restaurants,
                           clients=clients,
                           tables=tables)


@app.route("/orders/<int:order_id>/edit")
@login_required
@role_required("admin", "user")
def order_edit(order_id):
    conn = get_db()

    order = conn.execute("SELECT * FROM Orders WHERE OrderID = ?", (order_id,)).fetchone()
    items = conn.execute("""
        SELECT OI.OrderItemID, OI.Quantity, OI.Price,
               D.Name AS DishName
        FROM OrderItems OI
        JOIN Dishes D ON OI.DishID = D.DishID
        WHERE OI.OrderID = ?
    """, (order_id,)).fetchall()

    dishes = conn.execute("SELECT DishID, Name, Price FROM Dishes ORDER BY Name").fetchall()

    conn.close()

    return render_template("order_edit.html",
                           order=order,
                           items=items,
                           dishes=dishes)


@app.route("/orders/<int:order_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def order_delete(order_id):
    conn = get_db()
    conn.execute("DELETE FROM OrderItems WHERE OrderID = ?", (order_id,))
    conn.execute("DELETE FROM Orders WHERE OrderID = ?", (order_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("orders_list"))

@app.route("/orders/<int:order_id>/add-item", methods=["POST"])
@login_required
@role_required("admin", "user")
def order_add_item(order_id):
    dish_id = request.form.get("dish_id")
    quantity = int(request.form.get("quantity"))
    price = float(request.form.get("price"))

    conn = get_db()

    conn.execute("""
        INSERT INTO OrderItems (OrderID, DishID, Quantity, Price)
        VALUES (?, ?, ?, ?)
    """, (order_id, dish_id, quantity, price))

    conn.execute("""
        UPDATE Orders
        SET TotalAmount = (
            SELECT SUM(Quantity * Price)
            FROM OrderItems WHERE OrderID = ?
        )
        WHERE OrderID = ?
    """, (order_id, order_id))

    conn.commit()
    conn.close()

    return redirect(url_for("order_edit", order_id=order_id))


@app.route("/orders/item/<int:item_id>/delete", methods=["POST"])
@login_required
@role_required("admin", "user")
def order_delete_item(item_id):
    conn = get_db()

    row = conn.execute("SELECT OrderID FROM OrderItems WHERE OrderItemID = ?", (item_id,)).fetchone()

    if not row:
        conn.close()
        return redirect(url_for("orders_list"))

    order_id = row["OrderID"]

    conn.execute("DELETE FROM OrderItems WHERE OrderItemID = ?", (item_id,))

    conn.execute("""
        UPDATE Orders
        SET TotalAmount = (
            SELECT COALESCE(SUM(Quantity * Price), 0)
            FROM OrderItems
            WHERE OrderID = ?
        )
        WHERE OrderID = ?
    """, (order_id, order_id))

    conn.commit()
    conn.close()

    return redirect(url_for("order_edit", order_id=order_id))

if __name__ == "__main__":
    app.run(debug=True)
