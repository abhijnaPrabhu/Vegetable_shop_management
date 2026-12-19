import sqlite3
from datetime import date, datetime, timedelta
import hashlib
import secrets
import hmac
import os
from dotenv import load_dotenv
import time
import math
from pathlib import Path



load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = Path(
    os.getenv(
        'DATABASE_PATH',
        str(BASE_DIR / 'vegetable_shop.db')
    )
)

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection():

    connection = sqlite3.connect(str(DB_PATH), timeout=30)

    connection.execute('PRAGMA foreign_keys = ON')

    return connection


def create_tables():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vegetables (
            vegetable_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            unit TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_stock (
            stock_id INTEGER PRIMARY KEY AUTOINCREMENT,
            vegetable_id INTEGER NOT NULL,
            stock_date TEXT NOT NULL,
            price REAL NOT NULL,
            available INTEGER NOT NULL DEFAULT 1,

            FOREIGN KEY (vegetable_id)
            REFERENCES vegetables(vegetable_id),

            UNIQUE (vegetable_id, stock_date)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders(
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            order_date TEXT NOT NULL,
            total_amount REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending'
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS order_items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            vegetable_id INTEGER NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            price REAL NOT NULL,
            subtotal REAL NOT NULL,

            FOREIGN KEY (order_id)
                REFERENCES orders(order_id),

            FOREIGN KEY (vegetable_id)
                REFERENCES vegetables(vegetable_id)
        )
    ''')

    cursor.execute(
        '''
            CREATE TABLE IF NOT EXISTS admin_users(
                admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        '''
    )

    cursor.execute('PRAGMA table_info(admin_users)')
    columns=[column[1] for column in cursor.fetchall()]

    if 'email' not in columns:
        cursor.execute(
            '''
                ALTER TABLE admin_users
                ADD COLUMN email TEXT
            '''
        )

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin_otps (
            otp_id INTEGER PRIMARY KEY AUTOINCREMENT,
            admin_id INTEGER NOT NULL,
            email TEXT NOT NULL,
            purpose TEXT NOT NULL,
            otp_hash TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            used INTEGER NOT NULL DEFAULT 0,

            FOREIGN KEY (admin_id)
                REFERENCES admin_users(admin_id)
                ON DELETE CASCADE
        )
    ''')

    cursor.execute('PRAGMA table_info(admin_users)')

    columns = [column[1] for column in cursor.fetchall()]

    if 'session_version' not in columns:
        cursor.execute('''
            ALTER TABLE admin_users
            ADD COLUMN session_version INTEGER NOT NULL DEFAULT 1
        ''')


    cursor.execute(
        '''
            CREATE TABLE IF NOT EXISTS login_attempts(
                attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                attempted_at INTEGER NOT NULL
            )
        '''
    )

    cursor.execute(
        '''
            CREATE INDEX IF NOT EXISTS idx_login_attempts
            ON login_attempts(username,attempted_at)
        '''
    )

        

    cursor.execute('PRAGMA table_info(orders)')

    columns = [column[1] for column in cursor.fetchall()]

    if 'customer_place' not in columns:
        cursor.execute('''
            ALTER TABLE orders
            ADD COLUMN customer_place TEXT
        ''')

       

    connection.commit()
    connection.close()


def add_vegetable(name,unit):

    connection=get_connection()
    cursor=connection.cursor()

    cursor.execute(
        '''
        INSERT INTO vegetables (name,unit) VALUES (?,?)
        ''',
        (name,unit)
    )
    connection.commit()
    connection.close()

def get_vegetables():

    connection=get_connection()
    cursor=connection.cursor()

    cursor.execute(
        '''
        SELECT vegetable_id, name,unit,active
        FROM vegetables
        ORDER BY name
        
        '''
    )

    vegetables=cursor.fetchall()
    connection.close()

    return vegetables

def update_vegetable(vegetable_id,name,unit):

    connection=get_connection()
    cursor=connection.cursor()

    cursor.execute(
        '''
        UPDATE vegetables
        SET name=?,unit=?
        WHERE vegetable_id=?
        ''',
        (name,unit,vegetable_id)
    )

    connection.commit()
    connection.close()

def set_vegetable_active(vegetable_id, active):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        '''
        UPDATE vegetables
        SET active = ?
        WHERE vegetable_id = ?
        ''',
        (active, vegetable_id)
    )

    connection.commit()
    connection.close()

def set_daily_stock(vegetable_id,price,available):

    connection=get_connection()
    cursor=connection.cursor()

    today=date.today().isoformat()

    cursor.execute(
        '''
         INSERT INTO daily_stock (
            vegetable_id,
            stock_date,
            price,
            available
        )
        VALUES (?, ?, ?, ?)

        ON CONFLICT(vegetable_id, stock_date)
        DO UPDATE SET
            price = excluded.price,
            available = excluded.available

        ''',
        (
            vegetable_id,
            today,
            price,
            available
        )
    )

    connection.commit()
    connection.close()


def get_today_stock():

    connection = get_connection()
    cursor = connection.cursor()

    today = date.today().isoformat()

    cursor.execute(
        '''
        SELECT
            v.vegetable_id,
            v.name,
            v.unit,
            ds.price,
            ds.available
        FROM vegetables v

        LEFT JOIN daily_stock ds
        ON v.vegetable_id = ds.vegetable_id
        AND ds.stock_date = ?

        WHERE v.active = 1

        ORDER BY v.name
        ''',
        (today,)
    )

    rows = cursor.fetchall()

    connection.close()

    return rows

def get_available_vegetables_today():

    connection=get_connection()
    cursor=connection.cursor()

    today=date.today().isoformat()

    cursor.execute(
        '''
        SELECT 
            ds.stock_id,
            v.vegetable_id,
            v.name,
            v.unit,
            ds.price
        FROM daily_stock ds

        JOIN vegetables v
        ON ds.vegetable_id=v.vegetable_id

        WHERE ds.stock_date=?
        AND ds.available=1
        AND v.active=1

        ORDER BY v.name
        ''',
        (today,)
    )

    rows=cursor.fetchall()
    connection.close()
    return rows

def place_order(customer_name,customer_place,cart):
    customer_name=customer_name.strip()
    customer_place=customer_place.strip()

    if not customer_name:
        raise ValueError('Customer name is required')

    if not customer_place:
        raise ValueError('Customer place is required')

    if not cart:
        raise ValueError('Cart cannot be empty')


    conn=get_connection()
    cursor=conn.cursor()

    try:
        #step 1: Calculate every cart item
        total_amount=0
        order_items=[]

        for item in cart:
            stock_id=item['stock_id']
            quantity=float(item['quantity'])

            if not math.isfinite(quantity) or quantity<=0:
                raise ValueError('Enter a valid positive quantity')
            selected_unit=item['selected_unit']

            cursor.execute('''
                SELECT d.vegetable_id,d.price,v.unit
                FROM daily_stock AS d
                JOIN vegetables AS v
                    on d.vegetable_id =v.vegetable_id 
                WHERE d.stock_id=?
                    AND d.stock_date=?
                    AND d.available=1
                    AND v.active=1

            ''',(stock_id,date.today().isoformat()))

            stock=cursor.fetchone()

            if stock is None:
                raise ValueError("An item is no longer available")

            vegetable_id,price,base_unit=stock

            if base_unit == 'kg':

                if selected_unit == 'kg':
                    if quantity < 1:
                        raise ValueError('Minimum quantity is 1 kg')

                    subtotal = price * quantity

                elif selected_unit in ('gram', 'grams'):
                    if quantity < 500:
                        raise ValueError('Minimum quantity is 500 grams')

                    subtotal = price * (quantity / 1000)

                else:
                    raise ValueError('Invalid weight unit')

            elif base_unit in ('gram', 'grams', 'piece', 'bunch'):

                if selected_unit != base_unit:
                    raise ValueError('Invalid vegetable unit')

                if quantity < 1 or not quantity.is_integer():
                    raise ValueError('Enter a valid whole number quantity')

                subtotal = price * quantity

            else:
                raise ValueError('Unsupported vegetable unit')

            total_amount+=subtotal

            order_items.append((
                vegetable_id,
                quantity,
                selected_unit,
                price,
                round(subtotal,2)
            ))

        #step 2: Create ONE order
        total_amount=round(total_amount,2)

        cursor.execute('''
            INSERT INTO orders
                (customer_name,customer_place,order_date, total_amount)
            VALUES(?,?,?,?)
        ''',(
            customer_name,customer_place,
            datetime.now().isoformat(timespec="seconds"),
            total_amount
        ))

        order_id=cursor.lastrowid

        #step 3: Insert all vegetables into that order
        for vegetable_id ,quantity,unit,price,subtotal in order_items:
            cursor.execute('''
                INSERT INTO order_items
                    (order_id,vegetable_id,quantity,unit,price,subtotal)
                VALUES(?,?,?,?,?,?)
            ''',(
                order_id,vegetable_id,quantity,unit,price,subtotal
            ))

        conn.commit()
        return order_id

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def get_orders():
    conn=get_connection()
    cursor=conn.cursor()

    try:
        cursor.execute('''
            SELECT 
                order_id,customer_name,customer_place,order_date,total_amount,status
            FROM orders
            WHERE status IN ('Pending','Preparing')
            ORDER BY order_date ASC,order_id ASC
        ''')

        orders=cursor.fetchall()
        return orders
    
    finally:
        conn.close()

def get_order_items(order_id):
    conn=get_connection()
    cursor=conn.cursor()

    try:
        cursor.execute('''
            SELECT 
                v.name,oi.quantity,oi.unit,oi.price,oi.subtotal
            FROM order_items AS oi
            JOIN vegetables AS v
                ON oi.vegetable_id=v.vegetable_id
            WHERE oi.order_id=?
            ORDER BY oi.item_id ASC
        ''',(order_id,))

        return cursor.fetchall()

    finally:
        conn.close()

def update_order_status(order_id,new_status):
    allowed_statuses=('Preparing','Completed')

    if new_status not in allowed_statuses:
        raise ValueError('Invalid order status')

    conn=get_connection()
    cursor=conn.cursor()

    try:
        cursor.execute('''
            UPDATE orders
            SET status=?
            WHERE order_id=?
                AND (
                    (status='Pending' AND ? = 'Preparing')
                    OR
                    (status='Preparing' AND ? = 'Completed')
                )
        ''',(new_status,order_id,new_status,new_status))

        if cursor.rowcount!=1:
            raise ValueError('Order not found or invalid status change')

        conn.commit()

    finally:
        conn.close()

def get_order_history():
    conn=get_connection()
    cursor=conn.cursor()

    try:
        cursor.execute('''
            SELECT 
                order_id,customer_name,customer_place,order_date,total_amount,
                status
            FROM orders
            ORDER BY order_date DESC, order_id DESC
        ''')

        orders=cursor.fetchall()
        return orders

    finally:
        conn.close()


def get_filtered_order_history(start_date,end_date):
    conn=get_connection()
    cursor=conn.cursor()

    try:
        cursor.execute('''
            SELECT order_id,customer_name,customer_place,order_date,total_amount,status
            FROM orders
            WHERE order_date>=?
            AND order_date<?
            ORDER BY order_date DESC, order_id DESC
        
        ''',(start_date,end_date))

        return cursor.fetchall()

    finally:
        conn.close()



def get_sales_summary(start_date,end_date):
    conn=get_connection()
    cursor=conn.cursor()

    try:
        cursor.execute('''
            SELECT COUNT(*),

            COALESCE(
                SUM(
                    CASE 
                        WHEN status='Completed'
                        THEN total_amount
                        ELSE 0
                    END
                ),0
            ) AS total_revenue,


            COALESCE(
                AVG(
                    CASE
                        WHEN status='Completed'
                        THEN total_amount
                    END
                ),0
            ) AS average_order_value

            FROM orders
            WHERE order_date>=?
            AND order_date<?
        ''',(start_date,end_date))

        return cursor.fetchone()

    finally:
        conn.close()




create_tables()

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        600000
    ).hex()

    return password_hash, salt


def create_admin_user(username, password):
    username = username.strip()

    if not username:
        raise ValueError('Username is required')

    if len(password) < 12:
        raise ValueError(
            'Password must contain at least 12 characters'
        )

    password_hash, salt = hash_password(password)

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('BEGIN IMMEDIATE')

        cursor.execute('SELECT COUNT(*) FROM admin_users')

        if cursor.fetchone()[0] > 0:
            raise ValueError('Admin account already exists')

        cursor.execute('''
            INSERT INTO admin_users
                (username, password_hash, salt, created_at)
            VALUES (?, ?, ?, ?)
        ''', (
            username,
            password_hash,
            salt,
            datetime.now().isoformat(timespec="seconds")
        ))

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def verify_admin_login(username, password):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('''
            SELECT password_hash, salt
            FROM admin_users
            WHERE username = ?
        ''', (username,))

        result = cursor.fetchone()

        if result is None:
            return False

        stored_hash, salt = result
        entered_hash, _ = hash_password(password, salt)

        return hmac.compare_digest(stored_hash, entered_hash)

    finally:
        conn.close()

def admin_exists():
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('SELECT COUNT(*) FROM admin_users')
        count = cursor.fetchone()[0]
        return count > 0

    finally:
        conn.close()


def change_admin_password(username,current_password,new_password):

    if len(new_password)<12:
        raise ValueError(
            'Password must contain at least 12 characters'
        )

    if current_password==new_password:
        raise ValueError(
            'New password must be different from current password'
        )

    conn=get_connection()
    cursor=conn.cursor()

    try:
        cursor.execute('BEGIN IMMEDIATE')

        cursor.execute('''
            SELECT password_hash, salt
            FROM admin_users
            WHERE username = ?
        ''', (username,))

        result = cursor.fetchone()

        if result is None:
            raise ValueError('Admin account not found')

        stored_hash, salt = result

        entered_hash, _ = hash_password(
            current_password, salt
        )

        if not hmac.compare_digest(stored_hash, entered_hash):
            raise ValueError('Current password is incorrect')

        new_hash, new_salt = hash_password(new_password)

        cursor.execute('''
            UPDATE admin_users
            SET password_hash = ?, salt = ?, session_version=session_version+1
            WHERE username = ?
        ''', (
            new_hash,
            new_salt,
            username
        ))

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def generate_otp():
    return f'{secrets.randbelow(1000000):06d}'


def hash_otp(otp):

    secret = os.getenv('OTP_SECRET')

    if not secret:
        raise ValueError('OTP secret is not configured')

    return hmac.new(
        secret.encode('utf-8'),
        otp.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

def create_otp(admin_id,email,purpose):
    if purpose not in ('verify_email','reset_password'):
        raise ValueError('Invalid OTP purpose')

    conn=get_connection()
    cursor=conn.cursor()

    try:
        cursor.execute('BEGIN IMMEDIATE')

        current_time=int(time.time())

        cursor.execute('''
            SELECT COUNT(*)
            FROM admin_otps
            WHERE admin_id = ?
            AND purpose = ?
            AND created_at > ?
        ''', (admin_id, purpose, current_time - 3600))

        if cursor.fetchone()[0] >= 5:
            raise ValueError(
                'OTP request limit reached. Try again later.'
            )

        cursor.execute('''
            SELECT created_at
            FROM admin_otps
            WHERE admin_id=?
            AND purpose=?
            ORDER BY created_at DESC
            LIMIT 1
        ''',(admin_id,purpose))

        result=cursor.fetchone()

        if result is not None:
            elapsed_time=current_time-result[0]

            if elapsed_time<60:
                remaining=60-elapsed_time

                raise ValueError(
                    f'Please wait {remaining} seconds before requesting another OTP'
                )

        otp=generate_otp()
        otp_hash=hash_otp(otp)

        expires_at=current_time+300

        cursor.execute(
            '''
                UPDATE admin_otps
                SET used=1
                WHERE admin_id=?
                AND purpose=?
                AND used=0
            ''',(admin_id,purpose)
        )

        cursor.execute(
            '''
            INSERT INTO admin_otps(
                admin_id,
                email,
                purpose,
                otp_hash,
                created_at,
                expires_at
            )
            VALUES(?,?,?,?,?,?)
            ''',(admin_id,
                 email,
                 purpose,
                 otp_hash,
                 current_time,
                 expires_at
                 )
        )

        conn.commit()

        return otp

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def verify_otp(admin_id, email, purpose, entered_otp):

    if purpose not in ('verify_email', 'reset_password'):
        raise ValueError('Invalid OTP purpose')

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('BEGIN IMMEDIATE')

        cursor.execute('''
            SELECT otp_id, otp_hash, expires_at, attempts, used
            FROM admin_otps
            WHERE admin_id = ?
            AND email = ?
            AND purpose = ?
            ORDER BY otp_id DESC
            LIMIT 1
        ''', (admin_id, email, purpose))

        result = cursor.fetchone()

        if result is None:
            raise ValueError('No OTP found. Request a new OTP')

        otp_id, stored_hash, expires_at, attempts, used = result

        if used:
            raise ValueError('OTP is no longer valid')

        if int(time.time()) >= expires_at:
            raise ValueError('OTP has expired')

        if attempts >= 5:
            raise ValueError('Maximum attempts exceeded')

        entered_hash = hash_otp(entered_otp.strip())

        if not hmac.compare_digest(stored_hash, entered_hash):

            cursor.execute('''
                UPDATE admin_otps
                SET attempts = attempts + 1
                WHERE otp_id = ?
            ''', (otp_id,))

            conn.commit()

            remaining = 5 - (attempts + 1)

            raise ValueError(
                f'Incorrect OTP. {remaining} attempts remaining'
            )

        cursor.execute('''
            UPDATE admin_otps
            SET used = 1
            WHERE otp_id = ?
        ''', (otp_id,))

        conn.commit()

        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def get_admin_details(username):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('''
            SELECT admin_id, username, email
            FROM admin_users
            WHERE username = ?
        ''', (username,))

        return cursor.fetchone()

    finally:
        conn.close()


def verify_and_save_email(username, password, email, entered_otp):

    email = email.strip().lower()

    if not email:
        raise ValueError('Email address is required')

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('BEGIN IMMEDIATE')

        cursor.execute('''
            SELECT admin_id, password_hash, salt
            FROM admin_users
            WHERE username = ?
        ''', (username,))

        admin = cursor.fetchone()

        if admin is None:
            raise ValueError('Admin account not found')

        admin_id, stored_password_hash, salt = admin

        entered_password_hash, _ = hash_password(password, salt)

        if not hmac.compare_digest(
            stored_password_hash, entered_password_hash
        ):
            raise ValueError('Current password is incorrect')

        cursor.execute('''
            SELECT otp_id, otp_hash, expires_at, attempts, used
            FROM admin_otps
            WHERE admin_id = ?
            AND email = ?
            AND purpose = 'verify_email'
            ORDER BY otp_id DESC
            LIMIT 1
        ''', (admin_id, email))

        result = cursor.fetchone()

        if result is None:
            raise ValueError('Please request an OTP first')

        otp_id, stored_hash, expires_at, attempts, used = result

        if used:
            raise ValueError('OTP is no longer valid')

        if int(time.time()) >= expires_at:
            raise ValueError('OTP has expired')

        if attempts >= 5:
            raise ValueError('Maximum attempts exceeded')

        entered_hash = hash_otp(entered_otp.strip())

        if not hmac.compare_digest(stored_hash, entered_hash):

            cursor.execute('''
                UPDATE admin_otps
                SET attempts = attempts + 1
                WHERE otp_id = ?
            ''', (otp_id,))

            conn.commit()

            raise ValueError('Incorrect OTP')

        cursor.execute('''
            UPDATE admin_users
            SET email = ?
            WHERE admin_id = ?
        ''', (email, admin_id))

        cursor.execute('''
            UPDATE admin_otps
            SET used = 1
            WHERE admin_id = ?
            AND used = 0
        ''', (admin_id,))

        conn.commit()

        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()



def request_password_reset(username):

    username = username.strip()

    admin = get_admin_details(username)

    if admin is None:
        return None

    admin_id, _, email = admin

    if not email:
        return None

    otp = create_otp(
        admin_id,
        email,
        'reset_password'
    )

    return email, otp


def reset_admin_password(username, entered_otp, new_password):

    username = username.strip()

    if len(new_password) < 12:
        raise ValueError(
            'Password must contain at least 12 characters'
        )

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('BEGIN IMMEDIATE')

        cursor.execute('''
            SELECT admin_id, email
            FROM admin_users
            WHERE username = ?
        ''', (username,))

        admin = cursor.fetchone()

        if admin is None or not admin[1]:
            raise ValueError('Invalid password reset request')

        admin_id, email = admin

        cursor.execute('''
            SELECT otp_id, otp_hash, expires_at, attempts, used
            FROM admin_otps
            WHERE admin_id = ?
            AND email = ?
            AND purpose = 'reset_password'
            ORDER BY otp_id DESC
            LIMIT 1
        ''', (admin_id, email))

        result = cursor.fetchone()

        if result is None:
            raise ValueError('Request a new OTP first')

        otp_id, stored_hash, expires_at, attempts, used = result

        if used:
            raise ValueError('OTP is no longer valid')

        if int(time.time()) >= expires_at:
            raise ValueError('OTP has expired')

        if attempts >= 5:
            raise ValueError('Maximum attempts exceeded')

        entered_hash = hash_otp(entered_otp.strip())

        if not hmac.compare_digest(stored_hash, entered_hash):

            cursor.execute('''
                UPDATE admin_otps
                SET attempts = attempts + 1
                WHERE otp_id = ?
            ''', (otp_id,))

            conn.commit()

            raise ValueError('Incorrect OTP')

        new_hash, new_salt = hash_password(new_password)

        cursor.execute('''
            UPDATE admin_users
            SET password_hash = ?, salt = ?,
                session_version=session_version+1
            WHERE admin_id = ?
        ''', (new_hash, new_salt, admin_id))

        cursor.execute('''
            UPDATE admin_otps
            SET used = 1
            WHERE admin_id = ?
            AND used = 0
        ''', (admin_id,))

        conn.commit()

        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

def authenticate_admin(username, password):

    username = username.strip()

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('BEGIN IMMEDIATE')

        current_time = int(time.time())
        cutoff = current_time - 900

  
        cursor.execute('''
            DELETE FROM login_attempts
            WHERE attempted_at <= ?
        ''', (cutoff,))

        cursor.execute('''
            SELECT COUNT(*)
            FROM login_attempts
            WHERE username = ?
        ''', (username,))

        attempts = cursor.fetchone()[0]

        if attempts >= 5:
            conn.commit()
            raise ValueError(
                'Too many login attempts. Try again later.'
            )

        cursor.execute('''
            SELECT password_hash, salt, session_version
            FROM admin_users
            WHERE username = ?
        ''', (username,))

        result = cursor.fetchone()

        if result is None:
            conn.commit()
            return None

        stored_hash, salt, session_version = result

        entered_hash, _ = hash_password(password, salt)

        if not hmac.compare_digest(stored_hash, entered_hash):

            cursor.execute('''
                INSERT INTO login_attempts
                    (username, attempted_at)
                VALUES (?, ?)
            ''', (username, current_time))

            conn.commit()
            return None

  
        cursor.execute('''
            DELETE FROM login_attempts
            WHERE username = ?
        ''', (username,))

        conn.commit()

        return session_version

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()




def get_session_version(username):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('''
            SELECT session_version
            FROM admin_users
            WHERE username = ?
        ''', (username,))

        result = cursor.fetchone()

        if result is None:
            return None

        return result[0]

    finally:
        conn.close()

