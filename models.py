from datetime import datetime

class User:
    def init(self, id=None, username='', email='', age=None, created_at=None, updated_at=None):
        self.id = id
        self.username = username
        self.email = email
        self.age = age
        self.created_at = created_at
        self.updated_at = updated_at
    
    @classmethod
    def from_db_row(cls, row):
        """Создание объекта User из строки БД"""
        if row:
            return cls(
                id=row['id'],
                username=row['username'],
                email=row['email'],
                age=row['age'],
                created_at=row['created_at'],
                updated_at=row['updated_at']
            )
        return None
    
    def to_dict(self):
        """Преобразование объекта в словарь"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'age': self.age,
            'created_at': str(self.created_at) if self.created_at else None,
            'updated_at': str(self.updated_at) if self.updated_at else None
        }
    
    def save(self):
        """Сохранение пользователя в БД"""
        from database import db
        
        if self.id:
            # Обновление существующего пользователя
            db.update_user(self.id, 
                          username=self.username, 
                          email=self.email, 
                          age=self.age)
        else:
            # Создание нового пользователя
            self.id = db.add_user(self.username, self.email, self.age)
        
        return self.id
    
    def delete(self):
        """Удаление пользователя из БД"""
        from database import db
        if self.id:
            db.delete_user(self.id)
    
    def repr(self):
        return f"<User {self.username}>"


class Product:
    def init(self, id=None, name='', price=0.0, quantity=0, category='', user_id=None, created_at=None):
        self.id = id
        self.name = name
        self.price = price
        self.quantity = quantity
        self.category = category
        self.user_id = user_id
        self.created_at = created_at
    
    @classmethod
    def from_db_row(cls, row):
        """Создание объекта Product из строки БД"""
        if row:
            return cls(
                id=row['id'],
                name=row['name'],
                price=row['price'],
                quantity=row['quantity'],
                category=row['category'],
                user_id=row['user_id'],
                created_at=row['created_at']
            )
        return None
    
    def save(self):
        """Сохранение продукта в БД"""
        from database import db
        
        if self.id:
            # Обновление существующего продукта
            pass  # Реализуйте при необходимости
        else:
            # Создание нового продукта
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO products (name, price, quantity, category, user_id)
                    VALUES (?, ?, ?, ?, ?)
                ''', (self.name, self.price, self.quantity, self.category, self.user_id))
                self.id = cursor.lastrowid
        
        return self.id
    
    def repr(self):
        return f"<Product {self.name} - ${self.price}>"