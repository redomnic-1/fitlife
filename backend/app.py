"""
FitLife - Complete Fitness Tracking Backend
Features: Food tracking, workout logging, step count, food scanning,
          nearby gyms/healthy food, gym products, community connect
"""

from flask import Flask, request, jsonify, send_from_directory
import sqlite3
import json
import os
import hashlib
import base64
import random
import math
from datetime import datetime, date, timedelta

app = Flask(__name__, static_folder='../frontend/static', static_url_path='/static')

DB_PATH = os.path.join(os.path.dirname(__file__), 'fitlife.db')

# ─────────────────────────────────────────────
# DATABASE SETUP
# ─────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            age INTEGER,
            weight REAL,
            height REAL,
            goal TEXT DEFAULT 'maintain',
            avatar TEXT,
            bio TEXT,
            location TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS food_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            food_name TEXT NOT NULL,
            calories REAL,
            protein REAL,
            carbs REAL,
            fat REAL,
            fiber REAL,
            serving_size TEXT,
            meal_type TEXT DEFAULT 'snack',
            logged_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            workout_name TEXT NOT NULL,
            category TEXT,
            duration_mins INTEGER,
            calories_burned REAL,
            exercises TEXT,
            notes TEXT,
            logged_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            step_count INTEGER DEFAULT 0,
            distance_km REAL,
            calories_burned REAL,
            logged_date TEXT DEFAULT CURRENT_DATE,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS community_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT,
            content TEXT NOT NULL,
            post_type TEXT DEFAULT 'general',
            likes INTEGER DEFAULT 0,
            image TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS gym_products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_id INTEGER,
            name TEXT NOT NULL,
            description TEXT,
            price REAL,
            category TEXT,
            condition TEXT DEFAULT 'new',
            image TEXT,
            location TEXT,
            listed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(seller_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            goal_type TEXT,
            target_value REAL,
            current_value REAL DEFAULT 0,
            unit TEXT,
            deadline TEXT,
            achieved INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
    """)

    # Seed some demo users
    users = [
        ("Arjun Kumar", "arjun@fit.com", "pass123", 28, 72, 175, "muscle", "Salem, TN"),
        ("Priya Sharma", "priya@fit.com", "pass123", 25, 58, 163, "lose_weight", "Salem, TN"),
        ("Ravi Mani", "ravi@fit.com", "pass123", 32, 80, 180, "maintain", "Salem, TN"),
        ("Divya Nair", "divya@fit.com", "pass123", 27, 55, 160, "endurance", "Salem, TN"),
    ]
    for u in users:
        try:
            c.execute("INSERT INTO users (name, email, password, age, weight, height, goal, location) VALUES (?,?,?,?,?,?,?,?)", u)
        except: pass

    # Seed gym products
    products = [
        (1, "Adjustable Dumbbell Set", "20kg pair, perfect condition", 3500, "weights", "used", "Salem, TN"),
        (2, "Yoga Mat Premium", "6mm thick, non-slip surface", 850, "yoga", "new", "Salem, TN"),
        (3, "Resistance Bands Set", "5 levels, full body workout", 650, "bands", "new", "Salem, TN"),
        (4, "Protein Shaker Bottle", "700ml BPA free", 350, "accessories", "new", "Salem, TN"),
        (1, "Pull-Up Bar", "Doorway mounted, holds 120kg", 1200, "strength", "used", "Salem, TN"),
        (3, "Jump Rope Speed", "Adjustable steel cable", 450, "cardio", "new", "Salem, TN"),
    ]
    for p in products:
        try:
            c.execute("INSERT INTO gym_products (seller_id, name, description, price, category, condition, location) VALUES (?,?,?,?,?,?,?)", p)
        except: pass

    # Seed community posts
    posts = [
        (1, "Morning Run 🏃", "5km done at 6am! Feeling amazing. Who else runs in Salem?", "achievement"),
        (2, "Healthy Meal Prep Sunday", "Prepped meals for the whole week. Brown rice + grilled chicken = goals!", "nutrition"),
        (3, "Gym Partner Needed", "Looking for someone to train with at Fitness First, Salem. DM me!", "connect"),
        (4, "30-Day Challenge Results", "Lost 4kg in 30 days with clean eating and daily workouts!", "achievement"),
    ]
    for p in posts:
        try:
            c.execute("INSERT INTO community_posts (user_id, title, content, post_type) VALUES (?,?,?,?)", p)
        except: pass

    conn.commit()
    conn.close()
    print("✅ Database initialized!")

# ─────────────────────────────────────────────
# FOOD DATABASE (built-in)
# ─────────────────────────────────────────────

FOOD_DB = {
    "apple": {"calories": 95, "protein": 0.5, "carbs": 25, "fat": 0.3, "fiber": 4.4, "serving": "1 medium (182g)"},
    "banana": {"calories": 105, "protein": 1.3, "carbs": 27, "fat": 0.4, "fiber": 3.1, "serving": "1 medium (118g)"},
    "egg": {"calories": 72, "protein": 6.3, "carbs": 0.4, "fat": 5, "fiber": 0, "serving": "1 large (50g)"},
    "rice": {"calories": 206, "protein": 4.3, "carbs": 45, "fat": 0.4, "fiber": 0.6, "serving": "1 cup cooked (186g)"},
    "chicken breast": {"calories": 165, "protein": 31, "carbs": 0, "fat": 3.6, "fiber": 0, "serving": "100g"},
    "oats": {"calories": 150, "protein": 5, "carbs": 27, "fat": 2.5, "fiber": 4, "serving": "1/2 cup dry (40g)"},
    "milk": {"calories": 122, "protein": 8.1, "carbs": 11.7, "fat": 4.8, "fiber": 0, "serving": "1 cup (244ml)"},
    "bread": {"calories": 79, "protein": 2.7, "carbs": 15, "fat": 1, "fiber": 0.6, "serving": "1 slice (28g)"},
    "salmon": {"calories": 208, "protein": 20, "carbs": 0, "fat": 13, "fiber": 0, "serving": "100g"},
    "broccoli": {"calories": 55, "protein": 3.7, "carbs": 11, "fat": 0.6, "fiber": 5.1, "serving": "1 cup (91g)"},
    "spinach": {"calories": 7, "protein": 0.9, "carbs": 1.1, "fat": 0.1, "fiber": 0.7, "serving": "1 cup (30g)"},
    "almonds": {"calories": 164, "protein": 6, "carbs": 6, "fat": 14, "fiber": 3.5, "serving": "1 oz (28g)"},
    "greek yogurt": {"calories": 100, "protein": 17, "carbs": 6, "fat": 0.7, "fiber": 0, "serving": "170g"},
    "sweet potato": {"calories": 103, "protein": 2.3, "carbs": 24, "fat": 0.1, "fiber": 3.8, "serving": "1 medium (130g)"},
    "lentils": {"calories": 230, "protein": 18, "carbs": 40, "fat": 0.8, "fiber": 15.6, "serving": "1 cup cooked (198g)"},
    "idli": {"calories": 58, "protein": 2, "carbs": 12, "fat": 0.4, "fiber": 0.5, "serving": "1 piece (50g)"},
    "dosa": {"calories": 133, "protein": 3.5, "carbs": 25, "fat": 2, "fiber": 1, "serving": "1 medium"},
    "sambar": {"calories": 97, "protein": 4.5, "carbs": 14, "fat": 3, "fiber": 4, "serving": "1 cup (200ml)"},
    "roti": {"calories": 104, "protein": 3, "carbs": 18, "fat": 2.6, "fiber": 1.9, "serving": "1 piece (40g)"},
    "dal": {"calories": 116, "protein": 8, "carbs": 20, "fat": 0.5, "fiber": 7, "serving": "1 cup (200ml)"},
    "paneer": {"calories": 265, "protein": 18, "carbs": 1.2, "fat": 20, "fiber": 0, "serving": "100g"},
    "curd": {"calories": 98, "protein": 11, "carbs": 3.4, "fat": 4.3, "fiber": 0, "serving": "1 cup (245g)"},
    "orange": {"calories": 62, "protein": 1.2, "carbs": 15.4, "fat": 0.2, "fiber": 3.1, "serving": "1 medium (131g)"},
    "mango": {"calories": 99, "protein": 1.4, "carbs": 24.7, "fat": 0.6, "fiber": 2.6, "serving": "1 cup (165g)"},
    "watermelon": {"calories": 46, "protein": 0.9, "carbs": 11.5, "fat": 0.2, "fiber": 0.6, "serving": "1 cup (152g)"},
    "coffee": {"calories": 2, "protein": 0.3, "carbs": 0, "fat": 0, "fiber": 0, "serving": "1 cup (240ml)"},
    "protein shake": {"calories": 130, "protein": 25, "carbs": 5, "fat": 2, "fiber": 1, "serving": "1 scoop (30g)"},
    "peanut butter": {"calories": 188, "protein": 8, "carbs": 6, "fat": 16, "fiber": 2, "serving": "2 tbsp (32g)"},
    "tuna": {"calories": 109, "protein": 24, "carbs": 0, "fat": 1, "fiber": 0, "serving": "100g"},
    "avocado": {"calories": 160, "protein": 2, "carbs": 9, "fat": 15, "fiber": 7, "serving": "1/2 fruit (68g)"},
}

WORKOUT_CALORIES = {
    "running": 8.5,     # per minute
    "cycling": 7.0,
    "swimming": 8.0,
    "walking": 4.0,
    "yoga": 3.5,
    "weight training": 6.0,
    "hiit": 10.0,
    "boxing": 9.0,
    "dancing": 5.5,
    "stretching": 2.5,
    "push ups": 5.0,
    "squats": 5.5,
    "plank": 3.0,
    "jumping jacks": 6.5,
}

NEARBY_PLACES = [
    {"name": "FitZone Gym", "type": "gym", "distance": "0.8 km", "rating": 4.5, "address": "No. 12, Junction Road, Salem", "open": "5:00 AM - 10:00 PM", "phone": "+91 94234 12345"},
    {"name": "Planet Fitness Salem", "type": "gym", "distance": "1.2 km", "rating": 4.2, "address": "44, Omalur Main Road, Salem", "open": "6:00 AM - 9:00 PM", "phone": "+91 98765 43210"},
    {"name": "Iron Temple CrossFit", "type": "gym", "distance": "2.1 km", "rating": 4.7, "address": "78, Shevapet, Salem", "open": "5:30 AM - 8:30 PM", "phone": "+91 93456 78901"},
    {"name": "Green Bowl", "type": "healthy_food", "distance": "0.5 km", "rating": 4.6, "address": "15, Five Roads, Salem", "open": "7:00 AM - 10:00 PM", "phone": "+91 99001 12345"},
    {"name": "NutriEats Café", "type": "healthy_food", "distance": "0.9 km", "rating": 4.3, "address": "22, Ariyamangalam, Salem", "open": "8:00 AM - 9:00 PM", "phone": "+91 94567 89012"},
    {"name": "Organic Kitchen", "type": "healthy_food", "distance": "1.5 km", "rating": 4.4, "address": "67, Fairlands, Salem", "open": "7:30 AM - 8:30 PM", "phone": "+91 98001 23456"},
    {"name": "Sprouts Health Store", "type": "supplement", "distance": "1.0 km", "rating": 4.1, "address": "10, New Bus Stand Road, Salem", "open": "9:00 AM - 8:00 PM", "phone": "+91 97234 56789"},
]

# ─────────────────────────────────────────────
# HELPER
# ─────────────────────────────────────────────

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response

@app.after_request
def after_request(response):
    return cors_headers(response)

@app.before_request
def handle_options():
    if request.method == 'OPTIONS':
        from flask import Response
        return cors_headers(Response())

# ─────────────────────────────────────────────
# ROUTES: SERVE FRONTEND
# ─────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory('../frontend', 'index.html')

@app.route('/favicon.ico')
def favicon():
    return '', 204

# ─────────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────────

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("""INSERT INTO users (name, email, password, age, weight, height, goal, location)
                     VALUES (?,?,?,?,?,?,?,?)""",
                  (data['name'], data['email'], hash_password(data['password']),
                   data.get('age'), data.get('weight'), data.get('height'),
                   data.get('goal', 'maintain'), data.get('location', '')))
        conn.commit()
        user_id = c.lastrowid
        user = dict(conn.execute("SELECT id,name,email,age,weight,height,goal,location FROM users WHERE id=?", (user_id,)).fetchone())
        return jsonify({"success": True, "user": user})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400
    finally:
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email=? AND password=?",
                        (data['email'], hash_password(data['password']))).fetchone()
    conn.close()
    if user:
        u = dict(user)
        u.pop('password', None)
        return jsonify({"success": True, "user": u})
    return jsonify({"success": False, "error": "Invalid credentials"}), 401

# ─────────────────────────────────────────────
# FOOD ROUTES
# ─────────────────────────────────────────────

@app.route('/api/food/search', methods=['GET'])
def search_food():
    query = request.args.get('q', '').lower()
    results = []
    for name, info in FOOD_DB.items():
        if query in name:
            results.append({"name": name.title(), **info})
    return jsonify(results)

@app.route('/api/food/scan', methods=['POST'])
def scan_food():
    """Simulate food scanning - in production connect to a real food vision API"""
    data = request.json
    # Simulate scan result
    detected_foods = random.sample(list(FOOD_DB.keys()), min(3, len(FOOD_DB)))
    results = []
    for food in detected_foods[:1]:  # Return top 1 match
        info = FOOD_DB[food]
        results.append({"name": food.title(), "confidence": random.randint(85, 99), **info})
    return jsonify({"detected": results, "message": "Food detected! Add to your log."})

@app.route('/api/food/log', methods=['POST'])
def log_food():
    data = request.json
    conn = get_db()
    c = conn.cursor()
    food_info = FOOD_DB.get(data.get('food_name', '').lower(), {})
    c.execute("""INSERT INTO food_logs (user_id, food_name, calories, protein, carbs, fat, fiber, serving_size, meal_type)
                 VALUES (?,?,?,?,?,?,?,?,?)""",
              (data['user_id'], data['food_name'],
               data.get('calories', food_info.get('calories', 0)),
               data.get('protein', food_info.get('protein', 0)),
               data.get('carbs', food_info.get('carbs', 0)),
               data.get('fat', food_info.get('fat', 0)),
               data.get('fiber', food_info.get('fiber', 0)),
               data.get('serving_size', food_info.get('serving', '')),
               data.get('meal_type', 'snack')))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": f"'{data['food_name']}' logged!"})

@app.route('/api/food/logs/<int:user_id>', methods=['GET'])
def get_food_logs(user_id):
    date_str = request.args.get('date', str(date.today()))
    conn = get_db()
    logs = conn.execute("""SELECT * FROM food_logs WHERE user_id=? AND DATE(logged_at)=?
                           ORDER BY logged_at DESC""", (user_id, date_str)).fetchall()
    data = [dict(r) for r in logs]
    totals = {
        "calories": sum(r['calories'] or 0 for r in data),
        "protein": sum(r['protein'] or 0 for r in data),
        "carbs": sum(r['carbs'] or 0 for r in data),
        "fat": sum(r['fat'] or 0 for r in data),
        "fiber": sum(r['fiber'] or 0 for r in data),
    }
    conn.close()
    return jsonify({"logs": data, "totals": totals})

@app.route('/api/food/calculate', methods=['POST'])
def calculate_nutrition():
    """Calculate nutrition for a meal with multiple items"""
    items = request.json.get('items', [])
    total = {"calories": 0, "protein": 0, "carbs": 0, "fat": 0, "fiber": 0}
    breakdown = []
    for item in items:
        name = item.get('name', '').lower()
        qty = item.get('quantity', 1)
        food = FOOD_DB.get(name)
        if food:
            entry = {
                "name": name.title(),
                "quantity": qty,
                "calories": round(food['calories'] * qty, 1),
                "protein": round(food['protein'] * qty, 1),
                "carbs": round(food['carbs'] * qty, 1),
                "fat": round(food['fat'] * qty, 1),
                "fiber": round(food['fiber'] * qty, 1),
            }
            for k in total: total[k] += entry[k]
            breakdown.append(entry)
    for k in total: total[k] = round(total[k], 1)
    return jsonify({"breakdown": breakdown, "total": total})

# ─────────────────────────────────────────────
# WORKOUT ROUTES
# ─────────────────────────────────────────────

@app.route('/api/workout/log', methods=['POST'])
def log_workout():
    data = request.json
    category = data.get('category', 'general').lower()
    duration = data.get('duration_mins', 30)
    cal_per_min = WORKOUT_CALORIES.get(category, 5.5)
    calories_burned = round(cal_per_min * duration, 1)

    conn = get_db()
    c = conn.cursor()
    c.execute("""INSERT INTO workouts (user_id, workout_name, category, duration_mins, calories_burned, exercises, notes)
                 VALUES (?,?,?,?,?,?,?)""",
              (data['user_id'], data['workout_name'], category, duration,
               calories_burned, json.dumps(data.get('exercises', [])), data.get('notes', '')))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "calories_burned": calories_burned,
                    "message": f"Workout logged! You burned ~{calories_burned} kcal"})

@app.route('/api/workout/logs/<int:user_id>', methods=['GET'])
def get_workouts(user_id):
    conn = get_db()
    logs = conn.execute("SELECT * FROM workouts WHERE user_id=? ORDER BY logged_at DESC LIMIT 20",
                        (user_id,)).fetchall()
    data = []
    for r in logs:
        row = dict(r)
        try: row['exercises'] = json.loads(row['exercises'])
        except: row['exercises'] = []
        data.append(row)
    conn.close()
    return jsonify(data)

@app.route('/api/workout/suggestions', methods=['GET'])
def workout_suggestions():
    goal = request.args.get('goal', 'maintain')
    suggestions = {
        "muscle": [
            {"name": "Push Pull Legs", "exercises": ["Bench Press", "Pull Ups", "Squats", "Deadlifts"], "duration": 60, "category": "weight training"},
            {"name": "Upper Body Blast", "exercises": ["Shoulder Press", "Bicep Curls", "Tricep Dips", "Lat Pulldown"], "duration": 45, "category": "weight training"},
        ],
        "lose_weight": [
            {"name": "HIIT Cardio", "exercises": ["Burpees", "Jump Squats", "Mountain Climbers", "High Knees"], "duration": 30, "category": "hiit"},
            {"name": "Morning Run", "exercises": ["5km Run"], "duration": 35, "category": "running"},
        ],
        "maintain": [
            {"name": "Full Body Circuit", "exercises": ["Push Ups", "Squats", "Lunges", "Plank"], "duration": 40, "category": "weight training"},
            {"name": "Yoga Flow", "exercises": ["Sun Salutation", "Warrior Pose", "Child Pose"], "duration": 30, "category": "yoga"},
        ],
        "endurance": [
            {"name": "Long Run", "exercises": ["10km Run"], "duration": 60, "category": "running"},
            {"name": "Cycling Session", "exercises": ["20km Cycle"], "duration": 50, "category": "cycling"},
        ],
    }
    return jsonify(suggestions.get(goal, suggestions['maintain']))

# ─────────────────────────────────────────────
# STEPS ROUTES
# ─────────────────────────────────────────────

@app.route('/api/steps/log', methods=['POST'])
def log_steps():
    data = request.json
    steps = data.get('step_count', 0)
    distance = round(steps * 0.000762, 2)  # avg stride 76.2cm
    calories = round(steps * 0.04, 1)

    conn = get_db()
    today = str(date.today())
    existing = conn.execute("SELECT id FROM steps WHERE user_id=? AND logged_date=?",
                             (data['user_id'], today)).fetchone()
    if existing:
        conn.execute("UPDATE steps SET step_count=?, distance_km=?, calories_burned=? WHERE id=?",
                     (steps, distance, calories, existing['id']))
    else:
        conn.execute("INSERT INTO steps (user_id, step_count, distance_km, calories_burned, logged_date) VALUES (?,?,?,?,?)",
                     (data['user_id'], steps, distance, calories, today))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "steps": steps, "distance_km": distance,
                    "calories_burned": calories, "goal_percent": min(100, round(steps/10000*100))})

@app.route('/api/steps/<int:user_id>', methods=['GET'])
def get_steps(user_id):
    conn = get_db()
    steps = conn.execute("""SELECT * FROM steps WHERE user_id=? ORDER BY logged_date DESC LIMIT 7""",
                          (user_id,)).fetchall()
    conn.close()
    return jsonify([dict(s) for s in steps])

# ─────────────────────────────────────────────
# NEARBY PLACES
# ─────────────────────────────────────────────

@app.route('/api/nearby', methods=['GET'])
def get_nearby():
    place_type = request.args.get('type', 'all')
    places = NEARBY_PLACES
    if place_type != 'all':
        places = [p for p in places if p['type'] == place_type]
    return jsonify(places)

# ─────────────────────────────────────────────
# COMMUNITY ROUTES
# ─────────────────────────────────────────────

@app.route('/api/community/posts', methods=['GET'])
def get_posts():
    conn = get_db()
    posts = conn.execute("""
        SELECT cp.*, u.name as author, u.location
        FROM community_posts cp
        JOIN users u ON cp.user_id = u.id
        ORDER BY cp.created_at DESC LIMIT 20
    """).fetchall()
    conn.close()
    return jsonify([dict(p) for p in posts])

@app.route('/api/community/post', methods=['POST'])
def create_post():
    data = request.json
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO community_posts (user_id, title, content, post_type) VALUES (?,?,?,?)",
              (data['user_id'], data.get('title',''), data['content'], data.get('post_type','general')))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/community/like/<int:post_id>', methods=['POST'])
def like_post(post_id):
    conn = get_db()
    conn.execute("UPDATE community_posts SET likes = likes + 1 WHERE id=?", (post_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/api/community/people', methods=['GET'])
def get_people():
    conn = get_db()
    users = conn.execute("SELECT id, name, goal, location, bio FROM users ORDER BY id").fetchall()
    conn.close()
    return jsonify([dict(u) for u in users])

# ─────────────────────────────────────────────
# GYM PRODUCTS ROUTES
# ─────────────────────────────────────────────

@app.route('/api/products', methods=['GET'])
def get_products():
    category = request.args.get('category', 'all')
    conn = get_db()
    if category != 'all':
        products = conn.execute("""
            SELECT gp.*, u.name as seller_name
            FROM gym_products gp LEFT JOIN users u ON gp.seller_id = u.id
            WHERE gp.category=? ORDER BY gp.listed_at DESC
        """, (category,)).fetchall()
    else:
        products = conn.execute("""
            SELECT gp.*, u.name as seller_name
            FROM gym_products gp LEFT JOIN users u ON gp.seller_id = u.id
            ORDER BY gp.listed_at DESC
        """).fetchall()
    conn.close()
    return jsonify([dict(p) for p in products])

@app.route('/api/products/add', methods=['POST'])
def add_product():
    data = request.json
    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO gym_products (seller_id, name, description, price, category, condition, location) VALUES (?,?,?,?,?,?,?)",
              (data['seller_id'], data['name'], data.get('description',''),
               data['price'], data.get('category','other'),
               data.get('condition','new'), data.get('location','')))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

# ─────────────────────────────────────────────
# DASHBOARD / STATS
# ─────────────────────────────────────────────

@app.route('/api/dashboard/<int:user_id>', methods=['GET'])
def get_dashboard(user_id):
    conn = get_db()
    today = str(date.today())

    # Today's food
    food_rows = conn.execute("""SELECT calories,protein,carbs,fat FROM food_logs
                                WHERE user_id=? AND DATE(logged_at)=?""", (user_id, today)).fetchall()
    food_totals = {
        "calories": round(sum(r['calories'] or 0 for r in food_rows), 1),
        "protein": round(sum(r['protein'] or 0 for r in food_rows), 1),
        "carbs": round(sum(r['carbs'] or 0 for r in food_rows), 1),
        "fat": round(sum(r['fat'] or 0 for r in food_rows), 1),
    }

    # Today's workout
    workout_row = conn.execute("""SELECT SUM(calories_burned) as cal, COUNT(*) as count FROM workouts
                                  WHERE user_id=? AND DATE(logged_at)=?""", (user_id, today)).fetchone()
    workout_calories = round(workout_row['cal'] or 0, 1)
    workout_count = workout_row['count'] or 0

    # Steps
    step_row = conn.execute("SELECT step_count, calories_burned FROM steps WHERE user_id=? AND logged_date=?",
                             (user_id, today)).fetchone()
    steps = dict(step_row) if step_row else {"step_count": 0, "calories_burned": 0}

    # Weekly food trend
    weekly = []
    for i in range(6, -1, -1):
        d = str(date.today() - timedelta(days=i))
        rows = conn.execute("SELECT SUM(calories) as cal FROM food_logs WHERE user_id=? AND DATE(logged_at)=?",
                             (user_id, d)).fetchone()
        weekly.append({"date": d, "calories": round(rows['cal'] or 0, 1)})

    user = conn.execute("SELECT name, weight, height, goal FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()

    # BMI calculation
    bmi = None
    if user and user['weight'] and user['height']:
        h_m = user['height'] / 100
        bmi = round(user['weight'] / (h_m * h_m), 1)

    return jsonify({
        "user": dict(user) if user else {},
        "food_today": food_totals,
        "workout_today": {"calories_burned": workout_calories, "count": workout_count},
        "steps_today": steps,
        "net_calories": round(food_totals['calories'] - workout_calories - steps['calories_burned'], 1),
        "bmi": bmi,
        "weekly_trend": weekly,
    })

# ─────────────────────────────────────────────
# GOALS
# ─────────────────────────────────────────────

@app.route('/api/goals/<int:user_id>', methods=['GET'])
def get_goals(user_id):
    conn = get_db()
    goals = conn.execute("SELECT * FROM goals WHERE user_id=? ORDER BY created_at DESC", (user_id,)).fetchall()
    conn.close()
    return jsonify([dict(g) for g in goals])

@app.route('/api/goals/add', methods=['POST'])
def add_goal():
    data = request.json
    conn = get_db()
    conn.execute("INSERT INTO goals (user_id, goal_type, target_value, unit, deadline) VALUES (?,?,?,?,?)",
                 (data['user_id'], data['goal_type'], data['target_value'], data.get('unit',''), data.get('deadline','')))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    print("\n🏋️  FitLife Backend Running!")
    print("🌐  Open http://localhost:5000 in your browser\n")
    app.run(debug=True, host='0.0.0.0', port=5000)