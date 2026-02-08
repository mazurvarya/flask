#!/usr/bin/env python3
"""
Скрипт для наполнения базы данных тестовыми данными
"""

from database import db
import random
from faker import Faker

def seed_database():
    """Заполнение БД тестовыми данными"""
    fake = Faker('ru_RU')  # Русские имена
    
    print("Инициализация базы данных...")
    db.init_db()
    
    with db.get_connection() as conn:
        cursor = conn.cursor()
        
        # Очистка таблиц (опционально)
        cursor.execute("DELETE FROM orders")
        cursor.execute("DELETE FROM products")
        cursor.execute("DELETE FROM users")
        
        print("Создание тестовых пользователей...")
        # Создаем 10 пользователей
        users = []
        for i in range(10):
            username = fake.user_name()
            email = fake.email()
            age = random.randint(18, 65)
            users.append((username, email, age))
        
        cursor.executemany(
            'INSERT INTO users (username, email, age) VALUES (?, ?, ?)',
            users
        )
        
        # Получаем ID созданных пользователей
        cursor.execute('SELECT id FROM users')
        user_ids = [row['id'] for row in cursor.fetchall()]
        
        print("Создание тестовых продуктов...")
        # Создаем 20 продуктов
        categories = ['Электроника', 'Одежда', 'Книги', 'Еда', 'Спорт', 'Красота']
        products = []
        for i in range(20):
            name = fake.catch_phrase()
            price = round(random.uniform(100, 10000), 2)
            quantity = random.randint(0, 100)
            category = random.choice(categories)
            user_id = random.choice(user_ids) if user_ids else None
            products.append((name, price, quantity, category, user_id))
        
        cursor.executemany(
            'INSERT INTO products (name, price, quantity, category, user_id) VALUES (?, ?, ?, ?, ?)',
            products
        )
        
        # Получаем ID созданных продуктов
        cursor.execute('SELECT id FROM users')
        product_ids = [row['id'] for row in cursor.fetchall()]
        
        print("Создание тестовых заказов...")
        # Создаем 15 заказов
        statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']
        orders = []
        for i in range(15):
            user_id = random.choice(user_ids)
            product_id = random.choice(product_ids)
            quantity = random.randint(1, 5)
            
            # Получаем цену продукта
            cursor.execute('SELECT price FROM products WHERE id = ?', (product_id,))
            price = cursor.fetchone()['price']
            total_price = round(price * quantity, 2)
            
            status = random.choice(statuses)
            orders.append((user_id, product_id, quantity, total_price, status))
        
        cursor.executemany(
            'INSERT INTO orders (user_id, product_id, quantity, total_price, status) VALUES (?, ?, ?, ?, ?)',
            orders
        )
        
        print(f"Создано: {len(users)} пользователей, {len(products)} продуктов, {len(orders)} заказов")
        print("База данных успешно заполнена тестовыми данными!")

if __name__ == '__main__':
    # Установите faker: pip install faker
    try:
        from faker import Faker
        seed_database()
    except ImportError:
        print("Установите библиотеку Faker: pip install faker")