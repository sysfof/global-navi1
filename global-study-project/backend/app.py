from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3

app = Flask(__name__)
CORS(app)

# ==========================================
# НАСТРОЙКА БАЗЫ ДАННЫХ (SQLite)
# ==========================================
def init_db():
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    # Создаем таблицу пользователей, если её еще нет
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_premium INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

init_db() # Запускаем создание БД при старте сервера

# Данные университетов (остаются прежними)
UNIVERSITIES = [
    {"name": "КГТУ им. Раззакова", "country": "Кыргызстан", "city": "Бишкек", "type": "университет", "level": "11 класса", "cost": 1000, "scholarship": "Есть", "professions": "инженерия, IT, энергетика", "img": "https://images.unsplash.com/photo-1562774053-701939374585?q=80&w=1200"},
    {"name": "МФТИ", "country": "Россия", "city": "Москва", "type": "университет", "level": "11 класса", "cost": 5000, "scholarship": "Есть", "professions": "AI, программирование", "img": "https://images.unsplash.com/photo-1498243691581-b145c3f54a5a?q=80&w=1200"},
    {"name": "Кыргызско-Турецкий колледж", "country": "Кыргызстан", "city": "Бишкек", "type": "колледж", "level": "9 класса", "cost": 800, "scholarship": "Есть", "professions": "IT, бизнес, языки", "img": "https://images.unsplash.com/photo-1588072432836-e10032774350?q=80&w=1200"},
    {"name": "КазНУ им. Аль-Фараби", "country": "Казахстан", "city": "Алматы", "type": "университет", "level": "11 класса", "cost": 3000, "scholarship": "Есть", "professions": "IT, экономика, юриспруденция", "img": "https://images.unsplash.com/photo-1596495578065-6e0763fa1178?q=80&w=1200"},
    {"name": "Политехнический колледж", "country": "Кыргызстан", "city": "Бишкек", "type": "колледж", "level": "9 класса", "cost": 600, "scholarship": "Нет", "professions": "механика, IT", "img": "https://images.unsplash.com/photo-1567168544646-208fa5d408fb?q=80&w=1200"},
    {"name": "Медицинский колледж", "country": "Кыргызстан", "city": "Ош", "type": "колледж", "level": "9 класса", "cost": 700, "scholarship": "Нет", "professions": "медицина", "img": "https://images.unsplash.com/photo-1576495199011-eb94736d05d6?q=80&w=1200"}
]

@app.route('/api/universities', methods=['GET'])
def get_universities():
    country = request.args.get('country')
    budget = request.args.get('budget')
    level = request.args.get('level')
    scholarship = request.args.get('scholarship')
    vuz_type = request.args.get('type')
    
    filtered = UNIVERSITIES
    if country and country != "Страна": filtered = [v for v in filtered if v['country'] == country]
    if vuz_type and vuz_type != "Тип": filtered = [v for v in filtered if v['type'].lower() == vuz_type.lower()]
    if level and level != "После": filtered = [v for v in filtered if v['level'] == level]
    if scholarship and scholarship != "Стипендия": filtered = [v for v in filtered if v['scholarship'] == scholarship]
    if budget and budget != "Бюджет":
        if budget == "До $1000": filtered = [v for v in filtered if v['cost'] <= 1000]
        elif budget == "$1000 - $5000": filtered = [v for v in filtered if 1000 <= v['cost'] <= 5000]
        elif budget == "$5000+": filtered = [v for v in filtered if v['cost'] > 5000]
    return jsonify(filtered)

@app.route('/api/test', methods=['POST'])
def handle_test():
    data = request.json
    interest = data.get('interest')
    subject = data.get('subject')
    scores = {"medicine": 10, "it": 10, "business": 10}
    if interest in scores: scores[interest] += 45
    if subject in scores: scores[subject] += 45
    return jsonify({
        "categories": {"Медицина": f"{scores['medicine']}%", "IT": f"{scores['it']}%", "Бизнес": f"{scores['business']}%"},
        "subcategories": {
            "👨‍⚕️ Хирург": "90%" if interest == "medicine" else "20%",
            "💻 Разработчик": "95%" if interest == "it" else "30%",
            "💼 Маркетолог": "88%" if interest == "business" else "15%"
        }
    })

# ==========================================
# ЭНДПОИНТЫ ДЛЯ АВТОРИЗАЦИИ
# ==========================================

# 1. Регистрация
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.json
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    is_premium = data.get('is_premium', 0) # Получаем тариф (0 или 1), если нет — ставим 0

    if not name or not email or not password:
        return jsonify({"error": "Заполните все поля!"}), 400

    try:
        conn = sqlite3.connect('users.db')
        cursor = conn.cursor()
        # Добавляем запись поля is_premium в SQL запрос
        cursor.execute('INSERT INTO users (name, email, password, is_premium) VALUES (?, ?, ?, ?)', 
                       (name, email, password, is_premium))
        conn.commit()
        conn.close()
        return jsonify({"message": "Успешная регистрация! Теперь воспользуйтесь кнопкой Войти."})
    except sqlite3.IntegrityError:
        return jsonify({"error": "Пользователь с таким Email уже существует!"}), 400

# 2. Вход
@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')

    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT name, is_premium FROM users WHERE email = ? AND password = ?', (email, password))
    user = cursor.fetchone()
    conn.close()

    if user:
        return jsonify({
            "success": True,
            "name": user[0],
            "isPremium": bool(user[1])
        })
    else:
        return jsonify({"success": False, "error": "Неверный Email или пароль!"}), 401
    
# ==========================================
# УМНЫЙ AI-НАСТАВНИК (AI MENTOR LOGIC)
# ==========================================
@app.route('/api/ai/mentor', methods=['POST'])
def ai_mentor():
    data = request.json
    user_text = data.get('text', '').lower()

    if not user_text.strip():
        return jsonify({"recommendation": "Пожалуйста, напиши свой вопрос, чтобы я мог помочь! 😊", "vuz_list": []})

    # Базовые шаблоны анализа ключевых слов
    recommended_direction = "Общее направление"
    tips = []
    suggested_vuz_names = []

    # 1. Анализируем интересы
    if "it" in user_text or "программиров" in user_text or "компьютер" in user_text or "код" in user_text:
        recommended_direction = "Информационные технологии (IT) и Разработка ПО"
        tips = [
            "Сделай упор на профильную математику и информатику.",
            "Начни изучать основы программирования (например, Python) уже сейчас.",
            "Английский язык — твой главный инструмент, учи терминологию."
        ]
        # Ищем IT-вузы из нашего списка
        suggested_vuz_names = ["МФТИ", "КГТУ им. Раззакова", "КазНУ им. Аль-Фараби", "Политехнический колледж"]

    elif "мед" in user_text or "врач" in user_text or "лечит" in user_text or "биолог" in user_text:
        recommended_direction = "Медицина и Здравоохранение"
        tips = [
            "Главные предметы для тебя — Биология и Химия. Налегай на них.",
            "Попробуй волонтерство или курсы первой помощи, чтобы проверить себя.",
            "Готовься к долгому, но благородному пути обучения."
        ]
        suggested_vuz_names = ["Медицинский колледж"]

    elif "бизнес" in user_text or "деньги" in user_text or "управл" in user_text or "эконом" in user_text:
        recommended_direction = "Бизнес, Экономика и Менеджмент"
        tips = [
            "Развивай софт-скиллы (общение, лидерство, переговоры).",
            "Учи математику и основы финансовой грамотности.",
            "Английский язык обязателен для международных рынков."
        ]
        suggested_vuz_names = ["КазНУ им. Аль-Фараби", "Кыргызско-Турецкий колледж"]
    
    else:
        # Если ключевых слов нет, даем гибкий универсальный ответ
        recommended_direction = "Поиск себя и профориентация"
        tips = [
            "Пройди наш 'Тест профессий' чуть выше, он подскажет точные проценты.",
            "Выпиши 3 вещи, которые тебя вдохновляют, и найди стыковые профессии.",
            "Посмотри Дни открытых дверей у вузов в нашей панели фильтров."
        ]
        suggested_vuz_names = ["КГТУ им. Раззакова", "КазНУ им. Аль-Фараби"]

    # 2. Фильтруем вузы по географии/типу, если пользователь их упомянул
    if "росси" in user_text or "москв" in user_text:
        suggested_vuz_names = [name for name in suggested_vuz_names if name == "МФТИ"]
    elif "колледж" in user_text:
        suggested_vuz_names = [name for name in suggested_vuz_names if "колледж" in name.lower()]
    elif "университет" in user_text or "вуз" in user_text:
        suggested_vuz_names = [name for name in suggested_vuz_names if "колледж" not in name.lower()]

    # Если после жесткой фильтрации ничего не осталось, возвращаем базовые рекомендации
    if not suggested_vuz_names:
        suggested_vuz_names = ["КГТУ им. Раззакова", "КазНУ им. Аль-Фараби"]

    # Формируем финальный ответ "мозга" AI
    response_text = f"На основе твоего запроса, я вижу твой интерес в сфере **{recommended_direction}**. Вот твой персональный пошаговый план поступления:\n\n"
    for tip in tips:
        response_text += f"{tip}\n"

    return jsonify({
        "recommendation": response_text,
        "vuz_list": suggested_vuz_names
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)