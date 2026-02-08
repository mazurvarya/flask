import sqlite3
import os
from contextlib import contextmanager

DATABASE = 'flaskapp.db'

class Database:
    def init(self, db_path=DATABASE):
        self.db_path = db_path
    
    @contextmanager
    def get_connection(self):
        """Контекстный менеджер для соединения с БД"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Возвращает строки как словари
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def init_db(self):
        """Инициализация базы данных"""
        # Создаем директорию для БД если её нет
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        # Проверяем существование таблиц
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Создаем таблицу пользователей
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    age INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Создаем таблицу продуктов
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    price REAL NOT NULL,
                    quantity INTEGER DEFAULT 0,
                    category TEXT,
                    user_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
                )
            ''')
            
            # Создаем таблицу заказов (для демонстрации связей)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    product_id INTEGER NOT NULL,
                    quantity INTEGER DEFAULT 1,
                    total_price REAL NOT NULL,
                    status TEXT DEFAULT 'pending',
                    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id),
                    FOREIGN KEY (product_id) REFERENCES products (id)
                )
            ''')
            
            # Создаем индексы для ускорения поиска
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_category ON products(category)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id)')
            
            # Создаем триггер для обновления updated_at
            cursor.execute('''
                CREATE TRIGGER IF NOT EXISTS update_users_timestamp 
                AFTER UPDATE ON users
                BEGIN
                    UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
                END;
            ''')
    
    def execute_query(self, query, params=()):
        """Выполнение SQL запроса с параметрами"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()
    
    def execute_many(self, query, params_list):
        """Выполнение нескольких SQL запросов"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
        cursor.executemany(query, params_list)
    
    def get_user_by_id(self, user_id):
        """Получение пользователя по ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            return cursor.fetchone()
    
    def get_all_users(self):
        """Получение всех пользователей"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
            return cursor.fetchall()
    
    def add_user(self, username, email, age=None):
        """Добавление нового пользователя"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO users (username, email, age) VALUES (?, ?, ?)',
                (username, email, age)
            )
            return cursor.lastrowid
    
    def update_user(self, user_id, **kwargs):
        """Обновление данных пользователя"""
        if not kwargs:
            return
        
        set_clause = ', '.join([f"{key} = ?" for key in kwargs.keys()])
        values = list(kwargs.values())
        values.append(user_id)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                f'UPDATE users SET {set_clause} WHERE id = ?',
                values
            )
    
    def delete_user(self, user_id):
        """Удаление пользователя"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
    
    def search_users(self, search_term):
        """Поиск пользователей"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM users 
                WHERE username LIKE ? OR email LIKE ?
                ORDER BY created_at DESC
            ''', (f'%{search_term}%', f'%{search_term}%'))
            return cursor.fetchall()
    
    def get_user_stats(self):
        """Статистика по пользователям"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Общее количество пользователей
            cursor.execute('SELECT COUNT(*) as total FROM users')
            total_users = cursor.fetchone()['total']
            
            # Средний возраст
            cursor.execute('SELECT AVG(age) as avg_age FROM users WHERE age IS NOT NULL')
            avg_age = cursor.fetchone()['avg_age']
            
            # Пользователи по возрастным группам
            cursor.execute('''
                SELECT 
                    CASE 
                        WHEN age < 18 THEN 'Under 18'
                        WHEN age BETWEEN 18 AND 30 THEN '18-30'
                        WHEN age BETWEEN 31 AND 50 THEN '31-50'
                        ELSE '51+'
                    END as age_group,
                    COUNT(*) as count
                FROM users 
                WHERE age IS NOT NULL
                GROUP BY age_group
            ''')
            age_groups = cursor.fetchall()
            
            return {
                'total_users': total_users,
                'avg_age': round(avg_age, 1) if avg_age else 0,
                'age_groups': dict(age_groups)
            }

# Создаем глобальный экземпляр базы данных
db = Database()