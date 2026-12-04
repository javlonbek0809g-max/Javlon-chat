
from flask import Flask, request, jsonify, session, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

DB = "javlon_chat.db"


def database():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    con = database()

    con.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            text TEXT NOT NULL
        )
    """)

    con.commit()
    con.close()


HTML = """
<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JAVLON CHAT</title>

<style>
* {
    box-sizing: border-box;
}

body {
    background: #0b1120;
    color: #f1f5f9;
    font-family: Arial, sans-serif;
    text-align: center;
    padding: 20px;
}

h1 {
    color: #38bdf8;
    font-size: 32px;
}

.box {
    max-width: 420px;
    margin: 30px auto;
    background: #172033;
    padding: 28px;
    border: 1px solid #26354d;
    border-radius: 18px;
    box-shadow: 0 10px 35px #0008;
}

input {
    width: 90%;
    padding: 14px;
    margin: 10px;
    border: 1px solid #334155;
    border-radius: 10px;
    background: #0f172a;
    color: white;
    outline: none;
}

input:focus {
    border-color: #38bdf8;
}

button {
    background: #0284c7;
    color: white;
    padding: 13px 24px;
    border: none;
    border-radius: 10px;
    cursor: pointer;
    font-weight: bold;
}

button:hover {
    background: #0369a1;
}
</style>
</head>

<body>

<h1>JAVLON CHAT</h1>
<h3>Do'stlaringiz bilan suhbatlashing</h3>

<div class="box" id="auth">
    <h2>Akkauntga kirish</h2>

    <input id="username" placeholder="Login">
    <input id="password" type="password" placeholder="Parol">

    <br>

    <button onclick="login()">Kirish</button>
    <button onclick="register()">Ro'yxatdan o'tish</button>

    <p id="status"></p>
</div>

<div class="box hidden" id="chat">

    <h2 id="welcome"></h2>

    <button onclick="logout()">Chiqish</button>

    <hr>

    <div id="messages"></div>

    <input id="message" placeholder="Xabar yozing...">

    <button onclick="sendMessage()">Yuborish</button>

</div>

<script>

async function api(url, data) {
    return fetch(url, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(data)
    });
}

async function register() {
    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;

    const r = await api("/register", {username, password});
    const d = await r.json();

    document.getElementById("status").textContent = d.message;

    if (r.ok) showChat(d.username);
}

async function login() {
    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;

    const r = await api("/login", {username, password});
    const d = await r.json();

    document.getElementById("status").textContent = d.message;

    if (r.ok) showChat(d.username);
}

function showChat(username) {
    document.getElementById("auth").classList.add("hidden");
    document.getElementById("chat").classList.remove("hidden");

    document.getElementById("welcome").textContent =
        "Xush kelibsiz, " + username;

    loadMessages();
}

async function logout() {
    await api("/logout", {});
    location.reload();
}

async function loadMessages() {
    const r = await fetch("/messages");

    if (!r.ok) return;

    const data = await r.json();
    const box = document.getElementById("messages");

    box.replaceChildren();

    data.forEach(m => {
        const item = document.createElement("div");
        item.className = "msg";

        const author = document.createElement("b");
        author.textContent = m.username;

        const content = document.createElement("p");
        content.textContent = m.text;

        item.append(author, content);
        box.appendChild(item);
    });
}

async function sendMessage() {
    const input = document.getElementById("message");
    const text = input.value.trim();

    if (!text) return;

    const r = await api("/send", {text});

    if (r.ok) {
        input.value = "";
        loadMessages();
    }
}

async function checkUser() {
    const r = await fetch("/me");
    const d = await r.json();

    if (d.username) showChat(d.username);
}

document.getElementById("message").addEventListener(
    "keydown", e => {
        if (e.key === "Enter") sendMessage();
    }
);

checkUser();
setInterval(() => {
    if (!document.getElementById("chat").classList.contains("hidden")) {
        loadMessages();
    }
}, 3000);

</script>

</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json() or {}

    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))

    if len(username) < 3 or len(username) > 30:
        return jsonify(message="Login 3-30 belgidan iborat bo'lsin."), 400

    if not username.replace("_", "").isalnum():
        return jsonify(message="Login faqat harf, raqam va _ ishlatsin."), 400

    if len(password) < 8:
        return jsonify(message="Parol kamida 8 belgidan iborat bo'lsin."), 400

    con = database()

    try:
        cur = con.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, generate_password_hash(password))
        )

        con.commit()
        session.clear()
        session["user_id"] = cur.lastrowid

        return jsonify(message="Akkaunt yaratildi!", username=username)

    except sqlite3.IntegrityError:
        return jsonify(message="Bu login band!"), 409

    finally:
        con.close()


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}

    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))

    con = database()

    user = con.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    con.close()

    if user is None or not check_password_hash(user["password"], password):
        return jsonify(message="Login yoki parol noto'g'ri!"), 401

    session.clear()
    session["user_id"] = user["id"]

    return jsonify(message="Kirish muvaffaqiyatli!", username=username)


@app.route("/me")
def me():
    if "user_id" not in session:
        return jsonify(username=None)

    con = database()

    user = con.execute(
        "SELECT username FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    con.close()

    return jsonify(username=user["username"] if user else None)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify(message="Chiqildi")


@app.route("/messages")
def get_messages():
    if "user_id" not in session:
        return jsonify(message="Kirish kerak"), 401

    con = database()

    rows = con.execute("""
        SELECT users.username, messages.text
        FROM messages
        JOIN users ON users.id = messages.user_id
        ORDER BY messages.id
        LIMIT 100
    """).fetchall()

    con.close()

    return jsonify([dict(row) for row in rows])


@app.route("/send", methods=["POST"])
def send():
    if "user_id" not in session:
        return jsonify(message="Kirish kerak"), 401

    data = request.get_json() or {}
    text = str(data.get("text", "")).strip()

    if not text or len(text) > 1000:
        return jsonify(message="Xabar 1-1000 belgi bo'lsin"), 400

    con = database()

    con.execute(
        "INSERT INTO messages (user_id, text) VALUES (?, ?)",
        (session["user_id"], text)
    )

    con.commit()
    con.close()

    return jsonify(message="Yuborildi")
@app.route("/search_users")
def search_users():
    if "user_id" not in session:
        return jsonify(message="Kirish kerak"), 401

    q = request.args.get("q", "").strip()

    if not q:
        return jsonify(users=[])

    con = database()

    rows = con.execute(
        "SELECT id, username FROM users WHERE username LIKE ? AND id != ? LIMIT 20",
        (f"%{q}%", session["user_id"])
    ).fetchall()

    con.close()

    users = [
        {"id": row[0], "username": row[1]}
        for row in rows
    ]

    return jsonify(users=users)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
