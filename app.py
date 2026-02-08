from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from database import db
import sqlite3

app = Flask(__name__)
app.secret_key = 'your-secret-key-12345'
app.config['DATABASE'] = 'flaskapp.db'

# Инициализация БД при запуске
@app.before_first_request
def init_database():
    db.init_db()
    print("База данных инициализирована!")

# Главная страница
@app.route('/')
def index():
    return render_template('index.html')

# Страница пользователей
@app.route('/users')
def users():
    # Получаем всех пользователей
    users_data = db.get_all_users()
    
    # Получаем статистику
    stats = db.get_user_stats()
    
    return render_template('users.html', users=users_data, stats=stats)

# Форма добавления пользователя (GET)
@app.route('/add_user', methods=['GET'])
def add_user_form():
    return render_template('add_user.html')

# Добавление пользователя (POST)
@app.route('/add_user', methods=['POST'])
def add_user():
    username = request.form['username']
    email = request.form['email']
    age = request.form.get('age')
    
    if not username or not email:
        flash('Имя пользователя и email обязательны!', 'error')
        return redirect(url_for('add_user_form'))
    
    try:
        # Проверяем уникальность email
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
            if cursor.fetchone():
                flash('Пользователь с таким email уже существует!', 'error')
                return redirect(url_for('add_user_form'))
        
        # Добавляем пользователя
        user_id = db.add_user(username, email, int(age) if age else None)
        flash(f'Пользователь {username} успешно добавлен! ID: {user_id}', 'success')
        return redirect(url_for('users'))
    
    except sqlite3.IntegrityError:
        flash('Ошибка: такое имя пользователя или email уже существует!', 'error')
        return redirect(url_for('add_user_form'))
    except Exception as e:
        flash(f'Ошибка при добавлении пользователя: {str(e)}', 'error')
        return redirect(url_for('add_user_form'))

# Поиск пользователей
@app.route('/search_users')
def search_users():
    search_term = request.args.get('q', '')
    if search_term:
        users_data = db.search_users(search_term)
        return render_template('users.html', users=users_data, search_query=search_term)
    return redirect(url_for('users'))

# Удаление пользователя
@app.route('/delete_user/<int:user_id>')
def delete_user(user_id):
    try:
        db.delete_user(user_id)
        flash('Пользователь успешно удален!', 'success')
    except Exception as e:
        flash(f'Ошибка при удалении пользователя: {str(e)}', 'error')
    
    return redirect(url_for('users'))

# API для получения пользователя по ID (JSON)
@app.route('/api/user/<int:user_id>')
def get_user_api(user_id):
    user = db.get_user_by_id(user_id)
    if user:
        return jsonify(dict(user))
    return jsonify({'error': 'User not found'}), 404

# API для получения всех пользователей
@app.route('/api/users')
def get_all_users_api():
    users = db.get_all_users()
    return jsonify([dict(user) for user in users])

# Страница продуктов
@app.route('/products')
def products():
    category = request.args.get('category', '')
    
    with db.get_connection() as conn:
        cursor = conn.cursor()
        
        if category:
            cursor.execute('''
                SELECT products.*, users.username as seller 
                FROM products 
                LEFT JOIN users ON products.user_id = users.id 
                WHERE category = ?
                ORDER BY products.created_at DESC
            ''', (category,))
        else:
            cursor.execute('''
                SELECT products.*, users.username as seller
                           FROM products 
                LEFT JOIN users ON products.user_id = users.id 
                ORDER BY products.created_at DESC
            ''')
        
        products_data = cursor.fetchall()
        
        # Получаем категории
        cursor.execute('SELECT DISTINCT category FROM products WHERE category IS NOT NULL')
        categories = [row['category'] for row in cursor.fetchall()]
    
    return render_template('products.html', products=products_data, categories=categories)

# Добавление продукта
@app.route('/add_product', methods=['POST'])
def add_product():
    name = request.form['name']
    price = float(request.form['price'])
    quantity = int(request.form['quantity'])
    category = request.form.get('category', '')
    user_id = request.form.get('user_id')
    
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO products (name, price, quantity, category, user_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (name, price, quantity, category, user_id if user_id else None))
        
        flash('Продукт успешно добавлен!', 'success')
    except Exception as e:
        flash(f'Ошибка при добавлении продукта: {str(e)}', 'error')
    
    return redirect(url_for('products'))

# API для получения продуктов
@app.route('/api/products')
def get_products_api():
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM products ORDER BY created_at DESC')
        products_data = cursor.fetchall()
    
    return jsonify([dict(product) for product in products_data])

# SQL запросы напрямую (только для демонстрации!)
@app.route('/sql_query', methods=['GET', 'POST'])
def sql_query():
    result = None
    error = None
    query = ""
    columns = []
    
    if request.method == 'POST':
        query = request.form['query']
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query)
                
                if query.strip().upper().startswith('SELECT'):
                    result = cursor.fetchall()
                    columns = [description[0] for description in cursor.description]
                    flash(f'Запрос выполнен успешно. Найдено {len(result)} записей', 'success')
                else:
                    flash('Запрос выполнен успешно', 'success')
                
        except Exception as e:
            error = str(e)
            flash(f'Ошибка выполнения запроса: {error}', 'error')
    
    return render_template('sql_query.html', result=result, error=error, query=query, columns=columns)

# Статистика и информация о БД
@app.route('/db_info')
def db_info():
    with db.get_connection() as conn:
        cursor = conn.cursor()
        
        # Информация о таблицах
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row['name'] for row in cursor.fetchall()]
        
        # Количество записей в каждой таблице
        table_counts = {}
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
            table_counts[table] = cursor.fetchone()['count']
        
        # Размер базы данных
        import os
        db_size = os.path.getsize('flaskapp.db') if os.path.exists('flaskapp.db') else 0
        
        # Последние изменения
        last_updates = {}
        for table in tables:
            if table == 'users':
                cursor.execute('SELECT MAX(updated_at) as last_update FROM users')
            elif table == 'products':
                cursor.execute('SELECT MAX(created_at) as last_update FROM products')
            elif table == 'orders':
                cursor.execute('SELECT MAX(order_date) as last_update FROM orders')
            else:
                continue
            
            result = cursor.fetchone()
            if result and result['last_update']:
                last_updates[table] = result['last_update']
    
    return render_template('db_info.html', 
                          tables=tables, 
                          table_counts=table_counts,
                          db_size=db_size,
                          last_updates=last_updates)

# Обработка 404 ошибки
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

# Обработка 500 ошибки
@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
