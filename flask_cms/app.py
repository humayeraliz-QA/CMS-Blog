from flask import Flask, request, jsonify, render_template, session
import pymysql
from pymysql.cursors import DictCursor

app = Flask(__name__)
app.secret_key = 'cms_super_secret_key_2026'

# Adatbázis konfiguráció (a meglévő MySQL beállításaid alapján)
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Sandra33.Loren888',
    'database': 'cms',
    'port': 3306,
    'charset': 'utf8mb4',
    'cursorclass': DictCursor,
    'autocommit': True
}

def get_db():
    return pymysql.connect(**DB_CONFIG)

# ==========================================
# WEBOLDAL NÉZETEK (Frontend kiszolgálása)
# ==========================================

@app.route('/')
def index_page():
    return render_template('index.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

@app.route('/admin')
def admin_page():
    return render_template('admin.html')


# ==========================================
# REST API: AUTENTIKÁCIÓ
# ==========================================

@app.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.get_json()
    email = data.get('email', '').strip()
    password = data.get('password', '').strip()

    if not email or not password:
        return jsonify({'error': 'Minden mező kitöltése kötelező!'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, user, fullname, email, enabled FROM users WHERE email = %s AND password = %s",
                (email, password)
            )
            user = cur.fetchone()

            if not user:
                return jsonify({'error': 'Hibás email cím vagy jelszó!'}), 401

            if user['enabled'] != 1:
                return jsonify({'error': 'A fiókod még nincs engedélyezve az adminisztrátor által!'}), 403

            session['user_id'] = user['id']
            session['fullname'] = user['fullname']
            session['user'] = user['user']

            return jsonify({
                'message': 'Sikeres bejelentkezés!',
                'user': user
            }), 200
    finally:
        conn.close()

@app.route('/api/auth/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'message': 'Sikeres kijelentkezés!'}), 200

@app.route('/api/auth/me', methods=['GET'])
def api_me():
    if 'user_id' in session:
        return jsonify({
            'logged_in': True,
            'user_id': session['user_id'],
            'user': session['user'],
            'fullname': session['fullname']
        }), 200
    return jsonify({'logged_in': False}), 200


# ==========================================
# REST API: FELHASZNÁLÓK (CRUD)
# ==========================================

@app.route('/api/users', methods=['GET'])
def get_users():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, user, fullname, email, date, enabled FROM users ORDER BY id DESC")
            users = cur.fetchall()
            return jsonify(users), 200
    finally:
        conn.close()

@app.route('/api/users', methods=['POST'])
def create_user():
    data = request.get_json()
    user = data.get('user', '').strip()
    fullname = data.get('fullname', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '').strip()
    enabled = data.get('enabled', 1) # Alapértelmezetten aktív, vagy 0 ha jóváhagyáshoz kötöd

    if not all([user, fullname, email, password]):
        return jsonify({'error': 'Minden mező kitöltése kötelező!'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (user, fullname, email, password, enabled) VALUES (%s, %s, %s, %s, %s)",
                (user, fullname, email, password, enabled)
            )
            return jsonify({'message': 'Felhasználó sikeresen létrehozva!', 'id': cur.lastrowid}), 201
    except pymysql.err.IntegrityError:
        return jsonify({'error': 'Ez a felhasználónév már foglalt!'}), 409
    finally:
        conn.close()

@app.route('/api/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    data = request.get_json()
    fullname = data.get('fullname')
    email = data.get('email')
    enabled = data.get('enabled')

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET fullname = %s, email = %s, enabled = %s WHERE id = %s",
                (fullname, email, enabled, user_id)
            )
            if cur.rowcount == 0:
                return jsonify({'error': 'Felhasználó nem található!'}), 404
            return jsonify({'message': 'Felhasználó frissítve!'}), 200
    finally:
        conn.close()

@app.route('/api/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
            if cur.rowcount == 0:
                return jsonify({'error': 'Felhasználó nem található!'}), 404
            return jsonify({'message': 'Felhasználó törölve!'}), 200
    finally:
        conn.close()


# ==========================================
# REST API: CIKKEK / BLOGBEJEGYZÉSEK (CRUD)
# ==========================================

@app.route('/api/articles', methods=['GET'])
def get_articles():
    search_query = request.args.get('q', '').strip()
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if search_query:
                like_pattern = f"%{search_query}%"
                cur.execute(
                    "SELECT * FROM articles WHERE article LIKE %s OR fullname LIKE %s ORDER BY date DESC",
                    (like_pattern, like_pattern)
                )
            else:
                cur.execute("SELECT * FROM articles ORDER BY date DESC")
            articles = cur.fetchall()
            return jsonify(articles), 200
    finally:
        conn.close()

@app.route('/api/articles', methods=['POST'])
def create_article():
    data = request.get_json()
    image = data.get('image', '').strip()
    article = data.get('article', '').strip()
    fullname = data.get('fullname', '').strip()

    if not article or not fullname:
        return jsonify({'error': 'A cikk szövege és a szerző neve kötelező!'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO articles (image, article, fullname, date) VALUES (%s, %s, %s, NOW())",
                (image, article, fullname)
            )
            return jsonify({'message': 'Cikk sikeresen közzétéve!', 'id': cur.lastrowid}), 201
    finally:
        conn.close()

@app.route('/api/articles/<int:article_id>', methods=['PUT'])
def update_article(article_id):
    data = request.get_json()
    image = data.get('image', '').strip()
    article = data.get('article', '').strip()
    fullname = data.get('fullname', '').strip()

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE articles SET image = %s, article = %s, fullname = %s WHERE id = %s",
                (image, article, fullname, article_id)
            )
            if cur.rowcount == 0:
                return jsonify({'error': 'Cikk nem található!'}), 404
            return jsonify({'message': 'Cikk sikeresen módosítva!'}), 200
    finally:
        conn.close()

@app.route('/api/articles/<int:article_id>', methods=['DELETE'])
def delete_article(article_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM articles WHERE id = %s", (article_id,))
            if cur.rowcount == 0:
                return jsonify({'error': 'Cikk nem található!'}), 404
            return jsonify({'message': 'Cikk sikeresen törölve!'}), 200
    finally:
        conn.close()

if __name__ == '__main__':
    app.run(debug=True, port=5000)