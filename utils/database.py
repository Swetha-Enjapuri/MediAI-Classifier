import pymysql
import hashlib
import json
from datetime import datetime
import os
import uuid

# MySQL Configuration
MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "root")
MYSQL_DB = "medical_app"

def _get_server_conn():
    return pymysql.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )

def _get_conn():
    return pymysql.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DB,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )

def init_db():
    conn = _get_server_conn()
    with conn.cursor() as c:
        c.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_DB}")
    conn.close()

    conn = _get_conn()
    with conn.cursor() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id          INT AUTO_INCREMENT PRIMARY KEY,
                name        VARCHAR(255) NOT NULL,
                email       VARCHAR(255) UNIQUE NOT NULL,
                password    VARCHAR(255) NOT NULL,
                age         INT,
                gender      VARCHAR(50),
                emergency_contact_name  VARCHAR(255),
                emergency_contact_email VARCHAR(255),
                gmail       VARCHAR(255),
                apppass     VARCHAR(255),
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id          INT AUTO_INCREMENT PRIMARY KEY,
                user_id     INT NOT NULL,
                timestamp   VARCHAR(255) NOT NULL,
                inputs      TEXT NOT NULL,
                rf_prob     FLOAT,
                dt_prob     FLOAT,
                svm_prob    FLOAT,
                consensus   VARCHAR(50),
                risk_level  VARCHAR(50),
                confidence  FLOAT,
                top_factors TEXT,
                recommendations TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        c.execute("""
            CREATE TABLE IF NOT EXISTS password_resets (
                id          INT AUTO_INCREMENT PRIMARY KEY,
                email       VARCHAR(255) NOT NULL,
                token       VARCHAR(255) NOT NULL,
                expires_at  TIMESTAMP NOT NULL
            )
        """)
    conn.close()


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# ── Auth ──────────────────────────────────────────────────────────────────────
def register_user(name, email, password, age, gender,
                  ec_name, ec_email, gmail="", apppass=""):
    conn = _get_conn()
    try:
        with conn.cursor() as c:
            c.execute(
                """INSERT INTO users
                   (name, email, password, age, gender,
                    emergency_contact_name, emergency_contact_email, gmail, apppass)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (name, email, _hash(password), age, gender, ec_name, ec_email, gmail, apppass)
            )
        return True, "Registration successful!"
    except pymysql.err.IntegrityError:
        return False, "Email already registered."
    finally:
        conn.close()


def login_user(email, password):
    conn = _get_conn()
    row = None
    try:
        with conn.cursor() as c:
            c.execute(
                "SELECT * FROM users WHERE email=%s AND password=%s",
                (email, _hash(password))
            )
            row = c.fetchone()
    finally:
        conn.close()
    
    if row:
        return True, row
    return False, None


def get_user_by_id(user_id):
    conn = _get_conn()
    row = None
    try:
        with conn.cursor() as c:
            c.execute("SELECT * FROM users WHERE id=%s", (user_id,))
            row = c.fetchone()
    finally:
        conn.close()
    return row

def get_user_by_email(email):
    conn = _get_conn()
    row = None
    try:
        with conn.cursor() as c:
            c.execute("SELECT * FROM users WHERE email=%s", (email,))
            row = c.fetchone()
    finally:
        conn.close()
    return row


# ── Password Reset ────────────────────────────────────────────────────────────
def create_reset_token(email):
    token = str(uuid.uuid4())
    # Expires in 1 hour
    expires_at = datetime.fromtimestamp(datetime.now().timestamp() + 3600).strftime('%Y-%m-%d %H:%M:%S')
    conn = _get_conn()
    try:
        with conn.cursor() as c:
            c.execute(
                "INSERT INTO password_resets (email, token, expires_at) VALUES (%s, %s, %s)",
                (email, token, expires_at)
            )
    finally:
        conn.close()
    return token

def verify_and_delete_reset_token(token):
    conn = _get_conn()
    row = None
    try:
        with conn.cursor() as c:
            c.execute(
                "SELECT email FROM password_resets WHERE token=%s AND expires_at > CURRENT_TIMESTAMP ORDER BY id DESC LIMIT 1",
                (token,)
            )
            row = c.fetchone()
            if row:
                c.execute("DELETE FROM password_resets WHERE token=%s", (token,))
    finally:
        conn.close()
    return row['email'] if row else None

def update_password(email, new_password):
    conn = _get_conn()
    try:
        with conn.cursor() as c:
            c.execute(
                "UPDATE users SET password=%s WHERE email=%s",
                (_hash(new_password), email)
            )
    finally:
        conn.close()


# ── Predictions ───────────────────────────────────────────────────────────────
def save_prediction(user_id, inputs: dict, rf_prob, dt_prob, svm_prob,
                    consensus, risk_level, confidence, top_factors: list,
                    recommendations: list):
    conn = _get_conn()
    try:
        with conn.cursor() as c:
            c.execute(
                """INSERT INTO predictions
                   (user_id, timestamp, inputs, rf_prob, dt_prob, svm_prob,
                    consensus, risk_level, confidence, top_factors, recommendations)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    user_id,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    json.dumps(inputs),
                    rf_prob, dt_prob, svm_prob,
                    consensus, risk_level, confidence,
                    json.dumps(top_factors),
                    json.dumps(recommendations),
                )
            )
    finally:
        conn.close()


def get_user_predictions(user_id):
    conn = _get_conn()
    rows = []
    try:
        with conn.cursor() as c:
            c.execute(
                "SELECT * FROM predictions WHERE user_id=%s ORDER BY id DESC",
                (user_id,)
            )
            rows = c.fetchall()
    finally:
        conn.close()
        
    results = []
    for d in rows:
        d["inputs"]           = json.loads(d["inputs"])
        d["top_factors"]      = json.loads(d["top_factors"])
        d["recommendations"]  = json.loads(d["recommendations"])
        results.append(d)
    return results
