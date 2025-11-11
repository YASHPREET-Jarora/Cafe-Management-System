from flask import Flask, render_template, request, redirect, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
app.secret_key = "your_secret_key"

# ----------------- Signup -----------------
@app.route("/", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        role = request.form["role"]
        hashed_pw = generate_password_hash(password)
        conn = sqlite3.connect("cafe.db")
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO users (username,password,role) VALUES (?,?,?)",
                        (username, hashed_pw, role))
            conn.commit()
        except sqlite3.IntegrityError:
            return "Username already exists"
        finally:
            conn.close()
        return redirect("/login")
    return render_template("signup.html")

# ----------------- Login -----------------
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = sqlite3.connect("cafe.db")
        cur = conn.cursor()
        cur.execute("SELECT password, role FROM users WHERE username=?", (username,))
        result = cur.fetchone()
        conn.close()
        if result and check_password_hash(result[0], password):
            session["username"] = username
            session["role"] = result[1]
            if result[1] == "admin":
                return redirect("/admin")
            else:
                return redirect("/user")
        else:
            return "Invalid credentials"
    return render_template("login.html")

# ----------------- Logout -----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ----------------- Admin Dashboard -----------------
@app.route("/admin", methods=["GET","POST"])
def admin_dashboard():
    if "role" not in session or session["role"] != "admin":
        return redirect("/login")
    conn = sqlite3.connect("cafe.db")
    cur = conn.cursor()

    if request.method == "POST":
        item_name = request.form["item_name"]
        price = request.form["price"]
        category = request.form["category"]
        cur.execute("INSERT INTO menu (item_name, price, category) VALUES (?,?,?)",
                    (item_name, price, category))
        conn.commit()

    cur.execute("SELECT * FROM menu")
    items = cur.fetchall()
    conn.close()
    return render_template("admin_dashboard.html", items=items)

# ----------------- User Dashboard -----------------
@app.route("/user", methods=["GET","POST"])
def user_dashboard():
    if "role" not in session or session["role"] != "user":
        return redirect("/login")
    conn = sqlite3.connect("cafe.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM menu")
    items = cur.fetchall()
    conn.close()
    return render_template("user_dashboard.html", items=items, username=session["username"])

# ----------------- Generate Bill -----------------
@app.route("/generate_bill", methods=["POST"])
def generate_bill():
    if "role" not in session or session["role"] != "user":
        return redirect("/login")

    conn = sqlite3.connect("cafe.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM menu")
    items = cur.fetchall()
    conn.close()

    ordered_items = []
    subtotal = 0
    for item in items:
        qty = int(request.form.get(f"qty_{item[0]}", 0))
        if qty > 0:
            total = item[2] * qty
            ordered_items.append((item[1], item[2], qty, total))
            subtotal += total

    if not ordered_items:
        return "No items selected! Please select at least one item."

    tax = round(subtotal * 0.05, 2)
    total = subtotal + tax

    return render_template("bill.html", ordered_items=ordered_items,
                           subtotal=subtotal, tax=tax, total=total)

# ----------------- New Order -----------------
@app.route("/new_order")
def new_order():
    if "role" not in session or session["role"] != "user":
        return redirect("/login")
    return redirect("/user")

if __name__ == "__main__":
    app.run(debug=True)
