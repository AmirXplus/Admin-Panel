# bot_tele.py
import os
import json
import base64
import random
import string
import threading
import time
import requests
import pytz
import sqlite3
from datetime import datetime, timedelta
import telebot
from telebot import types

# ========================
# تنظیمات عمومی
# ========================
BOT_TOKEN = os.getenv("BOT_TOKEN", "ENTER_BOT_TOKEN_HERE")
ADMIN_ID = int(os.getenv("ADMIN_ID", "ENTER_ADMIN_ID_HERE"))

# ========================
# تنظیمات اصلی گیت‌هاب
# ========================
GITHUB_OWNER = "ENTER_GITHUB_OWNER_USERNAME_HERE"
GITHUB_BRANCH = "main"
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "ENTER_GITHUB_TOKEN_HERE")

# ========================
# دیتابیس SQLite
# ========================
DB_PATH = "admin_panel.db"

class DatabaseManager:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.init_db()
    
    def init_db(self):
        cursor = self.conn.cursor()
        
        # جدول کاربران
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                key TEXT UNIQUE NOT NULL,
                device_id TEXT,
                expiry_date TEXT NOT NULL,
                created_at TEXT NOT NULL,
                created_by INTEGER NOT NULL
            )
        ''')
        
        # جدول فروشندگان
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sellers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL,
                repo_name TEXT NOT NULL,
                added_by INTEGER NOT NULL,
                added_at TEXT NOT NULL
            )
        ''')
        
        # جدول جدید برای ریسلرها
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS resellers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL,
                expiry_date TEXT NOT NULL,
                max_users INTEGER,
                added_by INTEGER NOT NULL,
                added_at TEXT NOT NULL
            )
        ''')
        
        self.conn.commit()
    
    def execute(self, query, params=()):
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        self.conn.commit()
        return cursor
    
    def fetch_one(self, query, params=()):
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchone()
    
    def fetch_all(self, query, params=()):
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchall()

db = DatabaseManager()

# ========================
# توابع بهینه‌شده دیتابیس
# ========================
# ========================
# توابع مربوط به بن کردن کاربر
# ========================
def ban_user_in_github(repo_name, device_id):
    """بن کردن کاربر در ریپوی گیت‌هاب"""
    try:
        # آدرس فایل banned.json
        url = f"https://api.github.com/repos/{GITHUB_OWNER}/{repo_name}/contents/banned.json"
        params = {"ref": GITHUB_BRANCH}
        
        # دریافت فایل فعلی
        response = github_request(url, "GET")
        
        if response and response.status_code == 200:
            data = response.json()
            content = data.get("content")
            sha = data.get("sha")
            
            if content:
                # دیکد کردن محتوای فعلی
                raw = base64.b64decode(content).decode()
                banned_list = json.loads(raw) if raw.strip() else []
            else:
                banned_list = []
                sha = None
                
        elif response and response.status_code == 404:
            # فایل وجود نداره، لیست خالی
            banned_list = []
            sha = None
        else:
            return False, "خطا در دریافت فایل banned.json"
        
        # چک کردن تکراری نبودن device_id
        for item in banned_list:
            if item.get("device_id") == device_id:
                return False, "این دستگاه قبلاً بن شده است"
        
        # اضافه کردن device_id جدید
        banned_list.append({"device_id": device_id})
        
        # ذخیره در گیت‌هاب
        b64 = base64.b64encode(json.dumps(banned_list, ensure_ascii=False, indent=2).encode()).decode()
        payload = {
            "message": f"Ban device: {device_id}",
            "content": b64,
            "branch": GITHUB_BRANCH
        }
        if sha:
            payload["sha"] = sha
        
        save_response = github_request(url, "PUT", payload)
        
        if save_response and save_response.status_code in (200, 201):
            return True, f"✅ دستگاه با Device ID: {device_id} بن شد"
        else:
            return False, "خطا در ذخیره فایل banned.json"
            
    except Exception as e:
        print(f"Error in ban_user_in_github: {e}")
        return False, f"خطا: {str(e)}"

def unban_user_in_github(repo_name, device_id):
    """حذف بن کاربر از ریپوی گیت‌هاب"""
    try:
        # آدرس فایل banned.json
        url = f"https://api.github.com/repos/{GITHUB_OWNER}/{repo_name}/contents/banned.json"
        params = {"ref": GITHUB_BRANCH}
        
        # دریافت فایل فعلی
        response = github_request(url, "GET")
        
        if response and response.status_code == 200:
            data = response.json()
            content = data.get("content")
            sha = data.get("sha")
            
            if not content:
                return False, "فایل banned.json خالی است"
            
            # دیکد کردن محتوای فعلی
            raw = base64.b64decode(content).decode()
            banned_list = json.loads(raw) if raw.strip() else []
            
        elif response and response.status_code == 404:
            return False, "فایل banned.json وجود ندارد"
        else:
            return False, "خطا در دریافت فایل banned.json"
        
        # پیدا کردن و حذف device_id
        new_banned_list = [item for item in banned_list if item.get("device_id") != device_id]
        
        if len(new_banned_list) == len(banned_list):
            return False, "این Device ID در لیست بن یافت نشد"
        
        # ذخیره در گیت‌هاب
        b64 = base64.b64encode(json.dumps(new_banned_list, ensure_ascii=False, indent=2).encode()).decode()
        payload = {
            "message": f"Unban device: {device_id}",
            "content": b64,
            "branch": GITHUB_BRANCH
        }
        if sha:
            payload["sha"] = sha
        
        save_response = github_request(url, "PUT", payload)
        
        if save_response and save_response.status_code in (200, 201):
            return True, f"✅ بن دستگاه با Device ID: {device_id} برداشته شد"
        else:
            return False, "خطا در ذخیره فایل banned.json"
            
    except Exception as e:
        print(f"Error in unban_user_in_github: {e}")
        return False, f"خطا: {str(e)}"

def get_banned_users_list(repo_name):
    """دریافت لیست کاربران بن شده از ریپوی گیت‌هاب"""
    try:
        url = f"https://api.github.com/repos/{GITHUB_OWNER}/{repo_name}/contents/banned.json"
        params = {"ref": GITHUB_BRANCH}
        
        response = github_request(url, "GET")
        
        if response and response.status_code == 200:
            data = response.json()
            content = data.get("content")
            
            if content:
                raw = base64.b64decode(content).decode()
                return json.loads(raw) if raw.strip() else []
            else:
                return []
                
        elif response and response.status_code == 404:
            return []
        else:
            return None
            
    except Exception as e:
        print(f"Error in get_banned_users_list: {e}")
        return None

def format_banned_users_list(repo_name):
    """فرمت‌بندی لیست کاربران بن شده برای نمایش"""
    banned_list = get_banned_users_list(repo_name)
    
    if banned_list is None:
        return "❌ خطا در دریافت لیست بن شده‌ها"
    
    if not banned_list:
        return "📭 هیچ کاربر بن شده‌ای وجود ندارد"
    
    result = "🚫 لیست کاربران بن شده:\n\n"
    for i, item in enumerate(banned_list, 1):
        device_id = item.get("device_id", "نامشخص")
        result += f"{i}. 🆔 Device ID: <code>{device_id}</code>\n"
    
    result += f"\n📊 تعداد کل: {len(banned_list)} کاربر"
    return result
    
def add_user(username, key, device_id, expiry_date, created_by):
    try:
        db.execute('''
            INSERT INTO users (username, key, device_id, expiry_date, created_at, created_by)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (username, key, device_id, expiry_date, datetime.now().isoformat(), created_by))
        return True
    except sqlite3.IntegrityError:
        return False

def delete_user(username):
    result = db.execute('DELETE FROM users WHERE username = ?', (username,))
    return result.rowcount > 0

def get_user_count_by_creator(created_by):
    result = db.fetch_one('SELECT COUNT(*) FROM users WHERE created_by = ?', (created_by,))
    return result[0] if result else 0

def get_all_users():
    return db.fetch_all('SELECT username, expiry_date FROM users ORDER BY created_at DESC')

def get_user_by_username(username):
    return db.fetch_one('SELECT * FROM users WHERE username = ?', (username,))

def update_user_expiry(username, new_expiry):
    result = db.execute('UPDATE users SET expiry_date = ? WHERE username = ?', (new_expiry, username))
    return result.rowcount > 0

def update_user_device_id(username, new_device_id):
    result = db.execute('UPDATE users SET device_id = ? WHERE username = ?', (new_device_id, username))
    return result.rowcount > 0

def add_seller(user_id, repo_name, added_by):
    try:
        db.execute('''
            INSERT INTO sellers (user_id, repo_name, added_by, added_at)
            VALUES (?, ?, ?, ?)
        ''', (user_id, repo_name, added_by, datetime.now().isoformat()))
        return True
    except sqlite3.IntegrityError:
        return False

def is_seller(user_id):
    return db.fetch_one('SELECT 1 FROM sellers WHERE user_id = ?', (user_id,)) is not None

def get_all_sellers():
    return db.fetch_all('SELECT user_id, repo_name FROM sellers')

def delete_seller(user_id):
    result = db.execute('DELETE FROM sellers WHERE user_id = ?', (user_id,))
    return result.rowcount > 0

def get_seller_by_id(user_id):
    return db.fetch_one('SELECT * FROM sellers WHERE user_id = ?', (user_id,))

def get_seller_repo(user_id):
    result = db.fetch_one('SELECT repo_name FROM sellers WHERE user_id = ?', (user_id,))
    return result[0] if result else None

# ========================
# توابع جدید برای ریسلرها
# ========================
def add_reseller(user_id, expiry_date, max_users, added_by):
    try:
        # اگر کاربر "دائمی" وارد کرده، تاریخ رو روی 31-12-9999 تنظیم کن
        if expiry_date.lower() in ['دائمی', 'permanent', 'daai', 'daem', 'نامحدود']:
            expiry_date = "31-12-9999"        

        db.execute('''
            INSERT INTO resellers (user_id, expiry_date, max_users, added_by, added_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, expiry_date, max_users, added_by, datetime.now().isoformat()))
        return True
    except sqlite3.IntegrityError as e:
        return False

def is_reseller(user_id):
    return db.fetch_one('SELECT 1 FROM resellers WHERE user_id = ?', (user_id,)) is not None

def get_all_resellers():
    return db.fetch_all('SELECT user_id, expiry_date, max_users FROM resellers')

def delete_reseller(user_id):
    """حذف ریسلر از دیتابیس"""
    try:
        cursor = db.execute('DELETE FROM resellers WHERE user_id = ?', (user_id,))
        deleted_count = cursor.rowcount
        return deleted_count > 0
    except Exception as e:
        print(f"❌ خطا در حذف ریسلر {user_id}: {e}")
        return False

def get_reseller_by_id(user_id):
    return db.fetch_one('SELECT * FROM resellers WHERE user_id = ?', (user_id,))

def get_reseller_max_users(user_id):
    result = db.fetch_one('SELECT max_users FROM resellers WHERE user_id = ?', (user_id,))
    return result[0] if result else None

def get_reseller_expiry(user_id):
    result = db.fetch_one('SELECT expiry_date FROM resellers WHERE user_id = ?', (user_id,))
    return result[0] if result else None

def get_reseller_added_by(user_id):
    """دریافت ایدی کسی که ریسلر رو اضافه کرده"""
    result = db.fetch_one('SELECT added_by FROM resellers WHERE user_id = ?', (user_id,))
    return result[0] if result else None

def can_reseller_create_more_users(user_id):
    """بررسی آیا ریسلر می‌تواند کاربر بیشتری بسازد"""
    if user_id == ADMIN_ID:
        return True, None
    
    # اول چک تاریخ انقضا
    expiry = get_reseller_expiry(user_id)
    if expiry and expiry != "31-12-9999":
        try:
            expiry_date = datetime.strptime(expiry, "%d-%m-%Y")
            if datetime.now() > expiry_date:
                return False, "❌ تاریخ انقضای ریسلر شما گذشته است"
        except Exception as e:
            print(f"خطا در بررسی تاریخ انقضا: {e}")
    
    # بعد چک تعداد کاربر
    max_users = get_reseller_max_users(user_id)
    if max_users == -1:  # نامحدود
        return True, None
    
    current_count = get_user_count_by_creator(user_id)
    if current_count < max_users:
        return True, None
    
    return False, f"❌ شما به حداکثر تعداد کاربران ({max_users}) رسیده‌اید"

def format_resellers_list(user_id=None):
    """فرمت‌بندی لیست ریسلرها برای نمایش"""
    if user_id and is_seller(user_id) and user_id != ADMIN_ID:
        # اگر فروشنده هست، فقط ریسلرهای خودش رو نشون بده
        resellers = db.fetch_all('SELECT user_id, expiry_date, max_users FROM resellers WHERE added_by = ?', (user_id,))
    else:
        # اگر ادمین اصلی هست، همه ریسلرها رو نشون بده
        resellers = get_all_resellers()
    
    if not resellers:
        return "📭 هیچ ریسلری وجود ندارد"
    
    result = "📋 لیست ریسلرها:\n\n"
    for reseller_user_id, expiry_date, max_users in resellers:
        max_users_text = "نامحدود" if max_users == -1 else str(max_users)
        expiry_text = "دائمی" if expiry_date == "31-12-9999" else expiry_date
        user_count = get_user_count_by_creator(reseller_user_id)
        
        # پیدا کردن ریپوی ریسلر
        reseller_repo = get_user_repo(reseller_user_id)
        
        result += f"🆔 ایدی: {reseller_user_id}\n"
        result += f"📅 انقضا: {expiry_text}\n"
        result += f"👥 حداکثر کاربر: {max_users_text}\n"
        result += f"📊 کاربران ساخته شده: {user_count}\n"
        result += f"📁 ریپو: {reseller_repo}\n"
        result += "---\n"
    
    result += f"\n📊 تعداد کل: {len(resellers)} ریسلر"
    return result

# ========================
# توابع بهینه‌شده گیت‌هاب
# ========================
def github_request(url, method="GET", data=None, headers=None):
    """تابع یکپارچه برای درخواست‌های گیت‌هاب"""
    if headers is None:
        headers = {"Accept": "application/vnd.github+json"}
    
    if GITHUB_TOKEN:
        headers["Authorization"] = f"token {GITHUB_TOKEN}"
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=10)
        elif method == "PUT":
            response = requests.put(url, headers=headers, json=data, timeout=10)
        else:
            return None
        
        return response
    except Exception:
        return None

def github_get_file_seller(repo_name):
    """دریافت فایل از ریپوی فروشنده"""
    url = f"https://api.github.com/repos/{GITHUB_OWNER}/{repo_name}/contents/activeuser.json"
    params = {"ref": GITHUB_BRANCH}
    
    response = github_request(url, "GET")
    if not response:
        return None, None
    
    if response.status_code == 200:
        data = response.json()
        content = data.get("content")
        sha = data.get("sha")
        if content:
            raw = base64.b64decode(content).decode()
            return json.loads(raw) if raw.strip() else [], sha
        return [], sha
    
    if response.status_code == 404:
        return [], None
    
    return None, None

def github_save_file_seller(repo_name, data, sha=None, msg="Update by bot"):
    """ذخیره فایل در ریپوی فروشنده"""
    url = f"https://api.github.com/repos/{GITHUB_OWNER}/{repo_name}/contents/activeuser.json"
    
    b64 = base64.b64encode(json.dumps(data, ensure_ascii=False, indent=2).encode()).decode()
    payload = {"message": msg, "content": b64, "branch": GITHUB_BRANCH}
    if sha:
        payload["sha"] = sha
    
    response = github_request(url, "PUT", payload)
    return response and response.status_code in (200, 201)

def add_account_to_github_seller(repo_name, key, device_id, hours=None):
    """افزودن کاربر به ریپوی فروشنده"""
    data, sha = github_get_file_seller(repo_name)
    if data is None:
        return False, "read"

    now = datetime.now(pytz.timezone("Asia/Tehran"))
    expiry = "31-12-9999"
    if hours:
        expiry = (now + timedelta(hours=hours)).strftime("%d-%m-%Y")

    entry = {
        "device_id": device_id,
        "key": key,
        "expirydate": expiry,
        "Allowoffline": False,
    }

    # چک تکراری بودن key
    for e in data:
        if str(e.get("key", "")).lower() == key.lower():
            return False, "duplicate"

    data.append(entry)
    ok = github_save_file_seller(repo_name, data, sha, msg=f"Add {key}")
    return (True, expiry) if ok else (False, "write")

def get_github_users_list_seller(repo_name):
    """دریافت لیست کاربران از ریپوی فروشنده"""
    data, _ = github_get_file_seller(repo_name)
    if not data:
        return []
    
    return [(user.get('key', 'بدون کلید'), 
             user.get('expirydate', 'نامشخص'), 
             user.get('device_id', 'نامشخص')) for user in data]

def delete_user_from_github_seller(repo_name, key):
    """حذف کاربر از ریپوی فروشنده"""
    data, sha = github_get_file_seller(repo_name)
    if data is None:
        return False
    
    new_data = [user for user in data if user.get('key') != key]
    
    if len(new_data) == len(data):
        return False
    
    return github_save_file_seller(repo_name, new_data, sha, msg=f"Delete {key}")

def format_users_list_seller(repo_name, page=1):
    """فرمت‌بندی لیست کاربران از ریپوی فروشنده (برای صفحه‌بندی)"""
    users = get_github_users_list_seller(repo_name)
    if not users:
        return "📭 هیچ کاربری در ریپوزیتوری وجود ندارد", None, None
    
    # اگر کمتر از 10 کاربر باشد، همان فرمت قدیمی را نمایش بده
    if len(users) <= 10:
        result = "📋 لیست کاربران\n\n"
        for key, expiry_date, device_id in users:
            result += f"🔑 کلید: <code>{key}</code>\n"
            result += f"🆔 Device ID: <code>{device_id}</code>\n"
            result += f"📅 انقضا: {expiry_date}\n"
            result += "---\n"
        result += f"\n📊 تعداد کل: {len(users)} کاربر"
        return result, None, None
    else:
        # برای بیشتر از 10 کاربر، صفحه‌بندی کن
        users_page, total_pages, total_users = paginate_users(users, page)
        result = format_users_page(users_page, page, total_pages, total_users)
        return result, total_pages, total_users

def format_sellers_list():
    """فرمت‌بندی لیست فروشندگان برای نمایش"""
    sellers = get_all_sellers()
    if not sellers:
        return "📭 هیچ فروشنده‌ای وجود ندارد"
    
    result = "📋 لیست فروشندگان:\n\n"
    for user_id, repo_name in sellers:
        result += f"🆔 ایدی: {user_id}\n"
        result += f"📁 ریپو: {repo_name}\n"
        result += "---\n"
    
    result += f"\n📊 تعداد کل: {len(sellers)} فروشنده"
    return result

# ========================
# راه‌انداز TeleBot
# ========================
bot = telebot.TeleBot(BOT_TOKEN, parse_mode='HTML', threaded=False)

# ========================
# وضعیت‌ها
# ========================
user_states = {}

# ========================
# کمک‌کننده‌های بهینه
# ========================
def calculate_expiry(days_input):
    """محاسبه تاریخ انقضا بر اساس ورودی کاربر"""
    if days_input.lower() in ['دائمی', 'permanent', 'daai', 'daem', 'نامحدود']:
        return "31-12-9999"
    
    try:
        days = int(days_input)
        expiry_date = datetime.now() + timedelta(days=days)
        return expiry_date.strftime("%d-%m-%Y")
    except ValueError:
        return None

def calculate_max_users(max_input):
    """محاسبه حداکثر کاربر برای ریسلر"""
    if max_input.lower() in ['دائمی', 'permanent', 'daai', 'daem', 'نامحدود']:
        return -1  # -1 برای نامحدود
    
    try:
        max_users = int(max_input)
        return max_users if max_users > 0 else 1
    except ValueError:
        return None

def generate_random_key():
    """تولید کلید تصادفی"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=12))

def create_back_button():
    """ایجاد دکمه بازگشت"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton('🔙 بازگشت به منوی اصلی'))
    return markup

def has_access(user_id):
    """بررسی دسترسی کاربر"""
    return user_id == ADMIN_ID or is_seller(user_id) or is_reseller(user_id)

def has_admin_access(user_id):
    """بررسی دسترسی ادمین (فقط ادمین اصلی و فروشنده‌ها)"""
    return user_id == ADMIN_ID or is_seller(user_id)

def has_reseller_access(user_id):
    """بررسی دسترسی ریسلر"""
    return user_id == ADMIN_ID or is_seller(user_id) or is_reseller(user_id)

def can_edit_users(user_id):
    """بررسی آیا کاربر اجازه ویرایش کاربران را دارد"""
    return user_id == ADMIN_ID or is_seller(user_id)

def get_user_repo(user_id):
    """دریافت ریپوی کاربر"""
    if user_id == ADMIN_ID:
        return "TempKey"  # ریپوی اصلی ادمین
    elif is_seller(user_id):
        return get_seller_repo(user_id)  # ریپوی مخصوص فروشنده
    elif is_reseller(user_id):
        # ریسلر از ریپوی کسی که اون رو اضافه کرده استفاده می‌کنه
        added_by = get_reseller_added_by(user_id)
        if added_by:
            return get_user_repo(added_by)  # ریپوی ادمین یا فروشنده‌ای که ریسلر رو اضافه کرده
        return "TempKey"  # fallback
    else:
        return None

def update_database_schema():
    """آپدیت اسکیما دیتابیس برای اضافه کردن ستون‌های جدید"""
    cursor = db.conn.cursor()
    
    try:
        # چک کردن وجود ستون created_by
        cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'created_by' not in columns:
            print("🔄 آپدیت اسکیما دیتابیس: اضافه کردن ستون created_by")
            cursor.execute('ALTER TABLE users ADD COLUMN created_by INTEGER NOT NULL DEFAULT 0')
            db.conn.commit()
            print("✅ اسکیما دیتابیس با موفقیت آپدیت شد")
        else:
            print("✅ اسکیما دیتابیس به‌روز است")
            
    except Exception as e:
        print(f"❌ خطا در آپدیت اسکیما دیتابیس: {e}")

# ========================
# توابع جدید برای حذف خودکار کاربران منقضی شده
# ========================
def get_expired_users_from_github(repo_name):
    """دریافت لیست کاربران منقضی شده از ریپوی گیت‌هاب"""
    try:
        data, _ = github_get_file_seller(repo_name)
        if not data:
            return []
        
        expired_users = []
        now = datetime.now(pytz.timezone("Asia/Tehran"))
        
        for user in data:
            expiry_str = user.get('expirydate', '')
            if not expiry_str:
                continue
                
            # چک اگر دائمی هست
            if expiry_str == "31-12-9999":
                continue
                
            try:
                expiry_date = datetime.strptime(expiry_str, "%d-%m-%Y")
                if expiry_date.replace(tzinfo=None) < now.replace(tzinfo=None):
                    expired_users.append(user.get('key'))
            except ValueError:
                continue
        
        return expired_users
    except Exception as e:
        print(f"❌ خطا در دریافت کاربران منقضی شده از {repo_name}: {e}")
        return []

def remove_expired_users_from_repo(repo_name):
    """حذف کاربران منقضی شده از یک ریپو"""
    try:
        data, sha = github_get_file_seller(repo_name)
        if not data:
            return 0, []
        
        now = datetime.now(pytz.timezone("Asia/Tehran"))
        removed_keys = []
        new_data = []
        
        for user in data:
            expiry_str = user.get('expirydate', '')
            
            # اگر دائمی هست یا تاریخ نامعتبر
            if not expiry_str or expiry_str == "31-12-9999":
                new_data.append(user)
                continue
                
            try:
                expiry_date = datetime.strptime(expiry_str, "%d-%m-%Y")
                if expiry_date.replace(tzinfo=None) >= now.replace(tzinfo=None):
                    new_data.append(user)
                else:
                    removed_keys.append(user.get('key', 'نامشخص'))
            except ValueError:
                new_data.append(user)
        
        # اگر کاربری حذف شده
        if removed_keys:
            ok = github_save_file_seller(repo_name, new_data, sha, msg=f"حذف {len(removed_keys)} کاربر منقضی شده")
            if ok:
                # حذف از دیتابیس محلی هم
                for key in removed_keys:
                    if key != 'نامشخص':
                        delete_user(key)
                return len(removed_keys), removed_keys
        
        return 0, []
    except Exception as e:
        print(f"❌ خطا در حذف کاربران منقضی شده از {repo_name}: {e}")
        return 0, []

# ========================
# توابع جدید برای صفحه‌بندی
# ========================
def paginate_users(users_list, page=1, per_page=10):
    """صفحه‌بندی لیست کاربران"""
    if not users_list:
        return [], 0, 0
    
    total_users = len(users_list)
    total_pages = (total_users + per_page - 1) // per_page
    
    # اگر صفحه درخواستی بیشتر از صفحات موجود باشد
    if page > total_pages:
        page = total_pages
    
    start_index = (page - 1) * per_page
    end_index = start_index + per_page
    
    return users_list[start_index:end_index], total_pages, total_users

def create_pagination_markup(current_page, total_pages, action_prefix="users_page"):
    """ایجاد دکمه‌های صفحه‌بندی - نسخه بهینه شده"""
    markup = types.InlineKeyboardMarkup()
    
    # اگر فقط یک صفحه هست، فقط دکمه بازگشت نمایش بده
    if total_pages <= 1:
        markup.row(types.InlineKeyboardButton("🔙 بازگشت", callback_data="back_to_main"))
        return markup
    
    # محاسبه صفحاتی که باید نمایش داده بشن
    pages_to_show = set()
    
    # همیشه صفحه 1 و آخر رو نشون بده
    pages_to_show.add(1)
    pages_to_show.add(total_pages)
    
    # صفحات اطراف صفحه فعلی
    for i in range(max(1, current_page - 2), min(total_pages + 1, current_page + 3)):
        pages_to_show.add(i)
    
    # تبدیل به لیست مرتب شده
    pages_list = sorted(pages_to_show)
    
    # اضافه کردن "..." برای صفحات حذف شده
    final_pages = []
    for i in range(len(pages_list)):
        final_pages.append(pages_list[i])
        if i < len(pages_list) - 1 and pages_list[i+1] - pages_list[i] > 1:
            final_pages.append("...")
    
    # ایجاد دکمه‌های صفحات
    page_buttons = []
    for page in final_pages:
        if page == "...":
            page_buttons.append(types.InlineKeyboardButton("...", callback_data="noop"))
        elif page == current_page:
            page_buttons.append(types.InlineKeyboardButton(f"• {page} •", callback_data=f"{action_prefix}_{page}"))
        else:
            page_buttons.append(types.InlineKeyboardButton(str(page), callback_data=f"{action_prefix}_{page}"))
    
    # دکمه‌های ناوبری
    nav_buttons = []
    
    # دکمه قبلی
    if current_page > 1:
        nav_buttons.append(types.InlineKeyboardButton("◀️", callback_data=f"{action_prefix}_{current_page - 1}"))
    else:
        nav_buttons.append(types.InlineKeyboardButton(" ", callback_data="noop"))
    
    # دکمه بازگشت
    nav_buttons.append(types.InlineKeyboardButton("🔙 بازگشت", callback_data="back_to_main"))
    
    # دکمه بعدی
    if current_page < total_pages:
        nav_buttons.append(types.InlineKeyboardButton("▶️️", callback_data=f"{action_prefix}_{current_page + 1}"))
    else:
        nav_buttons.append(types.InlineKeyboardButton(" ", callback_data="noop"))
    
    # چیدمان در مارکاپ
    if len(page_buttons) <= 8:
        markup.row(*page_buttons)
    else:
        # تقسیم به دو ردیف اگر دکمه‌ها زیاد بودن
        half = (len(page_buttons) + 1) // 2
        markup.row(*page_buttons[:half])
        markup.row(*page_buttons[half:])
    
    markup.row(*nav_buttons)
    
    return markup

def format_users_page(users_page, current_page, total_pages, total_users):
    """فرمت‌بندی یک صفحه از کاربران"""
    if not users_page:
        return "📭 هیچ کاربری در این صفحه وجود ندارد"
    
    result = f"📋 لیست کاربران - صفحه {current_page} از {total_pages}\n"
    result += f"📊 تعداد کل کاربران: {total_users}\n\n"
    
    start_number = (current_page - 1) * 10 + 1
    for i, (key, expiry_date, device_id) in enumerate(users_page, start=start_number):
        result += f"{i}. 🔑 کلید: <code>{key}</code>\n"
        result += f"   🆔 Device ID: <code>{device_id}</code>\n"
        result += f"   📅 انقضا: {expiry_date}\n"
        result += "   ---\n"
    
    return result

# ========================
# توابع صفحه‌بندی لیست بن شده‌ها
# ========================
def paginate_banned_users(banned_list, page=1, per_page=10):
    """صفحه‌بندی لیست کاربران بن شده"""
    if not banned_list:
        return [], 0, 0
    
    total_users = len(banned_list)
    total_pages = (total_users + per_page - 1) // per_page
    
    # اگر صفحه درخواستی بیشتر از صفحات موجود باشد
    if page > total_pages:
        page = total_pages
    
    start_index = (page - 1) * per_page
    end_index = start_index + per_page
    
    return banned_list[start_index:end_index], total_pages, total_users

def format_banned_users_page(banned_page, current_page, total_pages, total_users):
    """فرمت‌بندی یک صفحه از کاربران بن شده"""
    if not banned_page:
        return "📭 هیچ کاربر بن شده‌ای در این صفحه وجود ندارد"
    
    result = f"🚫 لیست کاربران بن شده - صفحه {current_page} از {total_pages}\n"
    result += f"📊 تعداد کل بن شده‌ها: {total_users}\n\n"
    
    start_number = (current_page - 1) * 10 + 1
    for i, item in enumerate(banned_page, start=start_number):
        device_id = item.get("device_id", "نامشخص")
        result += f"{i}. 🆔 Device ID: <code>{device_id}</code>\n"
        result += "   ---\n"
    
    return result

def create_banned_pagination_markup(current_page, total_pages, action_prefix="banned_page"):
    """ایجاد دکمه‌های صفحه‌بندی برای لیست بن شده‌ها"""
    markup = types.InlineKeyboardMarkup()
    
    # اگر فقط یک صفحه هست، فقط دکمه بازگشت نمایش بده
    if total_pages <= 1:
        markup.row(types.InlineKeyboardButton("🔙 بازگشت", callback_data="back_to_main"))
        return markup
    
    # محاسبه صفحاتی که باید نمایش داده بشن
    pages_to_show = set()
    
    # همیشه صفحه 1 و آخر رو نشون بده
    pages_to_show.add(1)
    pages_to_show.add(total_pages)
    
    # صفحات اطراف صفحه فعلی
    for i in range(max(1, current_page - 2), min(total_pages + 1, current_page + 3)):
        pages_to_show.add(i)
    
    # تبدیل به لیست مرتب شده
    pages_list = sorted(pages_to_show)
    
    # اضافه کردن "..." برای صفحات حذف شده
    final_pages = []
    for i in range(len(pages_list)):
        final_pages.append(pages_list[i])
        if i < len(pages_list) - 1 and pages_list[i+1] - pages_list[i] > 1:
            final_pages.append("...")
    
    # ایجاد دکمه‌های صفحات
    page_buttons = []
    for page in final_pages:
        if page == "...":
            page_buttons.append(types.InlineKeyboardButton("...", callback_data="noop"))
        elif page == current_page:
            page_buttons.append(types.InlineKeyboardButton(f"• {page} •", callback_data=f"{action_prefix}_{page}"))
        else:
            page_buttons.append(types.InlineKeyboardButton(str(page), callback_data=f"{action_prefix}_{page}"))
    
    # دکمه‌های ناوبری
    nav_buttons = []
    
    # دکمه قبلی
    if current_page > 1:
        nav_buttons.append(types.InlineKeyboardButton("◀️", callback_data=f"{action_prefix}_{current_page - 1}"))
    else:
        nav_buttons.append(types.InlineKeyboardButton(" ", callback_data="noop"))
    
    # دکمه بازگشت
    nav_buttons.append(types.InlineKeyboardButton("🔙 بازگشت", callback_data="back_to_main"))
    
    # دکمه بعدی
    if current_page < total_pages:
        nav_buttons.append(types.InlineKeyboardButton("▶️", callback_data=f"{action_prefix}_{current_page + 1}"))
    else:
        nav_buttons.append(types.InlineKeyboardButton(" ", callback_data="noop"))
    
    # چیدمان در مارکاپ
    if len(page_buttons) <= 8:
        markup.row(*page_buttons)
    else:
        # تقسیم به دو ردیف اگر دکمه‌ها زیاد بودن
        half = (len(page_buttons) + 1) // 2
        markup.row(*page_buttons[:half])
        markup.row(*page_buttons[half:])
    
    markup.row(*nav_buttons)
    
    return markup
    
@bot.callback_query_handler(func=lambda call: call.data.startswith('users_page_'))
def handle_users_pagination(call):
    try:
        user_id = call.from_user.id
        
        if not has_reseller_access(user_id):
            bot.answer_callback_query(call.id, "🚫 دسترسی ندارید")
            return
        
        # استخراج شماره صفحه از callback data
        requested_page = int(call.data.split('_')[2])
        
        # استخراج صفحه فعلی از callback data فعلی در دکمه‌ها
        # این کار رو با بررسی markup فعلی انجام می‌دیم
        current_page = 1
        if call.message.reply_markup and call.message.reply_markup.keyboard:
            for row in call.message.reply_markup.keyboard:
                for button in row:
                    if button.callback_data and button.callback_data.startswith('users_page_'):
                        page_from_button = int(button.callback_data.split('_')[2])
                        if '•' in button.text:  # اگر دکمه صفحه فعلی هست
                            current_page = page_from_button
                            break
        
        # اگر کاربر روی صفحه فعلی کلیک کرد
        if requested_page == current_page:
            bot.answer_callback_query(call.id, f"📄 شما هم اکنون در صفحه {current_page} هستید")
            return
        
        repo_name = get_user_repo(user_id)
        if not repo_name:
            bot.answer_callback_query(call.id, "❌ ریپوزیتوری برای شما تنظیم نشده است")
            return
        
        # دریافت لیست کاربران
        users_list = get_github_users_list_seller(repo_name)
        if not users_list:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="📭 هیچ کاربری در ریپوزیتوری وجود ندارد"
            )
            return
        
        # صفحه‌بندی
        users_page, total_pages, total_users = paginate_users(users_list, requested_page)
        
        if not users_page and requested_page > 1:
            # اگر صفحه خالی است و صفحه اول نیست، به صفحه اول برو
            requested_page = 1
            users_page, total_pages, total_users = paginate_users(users_list, requested_page)
        
        # فرمت‌بندی متن
        message_text = format_users_page(users_page, requested_page, total_pages, total_users)
        
        # ایجاد دکمه‌های صفحه‌بندی
        markup = create_pagination_markup(requested_page, total_pages)
        
        # آپدیت پیام
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=message_text,
            reply_markup=markup
        )
        
        bot.answer_callback_query(call.id)
        
    except Exception as e:
        print(f"handle_users_pagination error: {e}")
        bot.answer_callback_query(call.id, "❌ خطا در نمایش صفحه")

@bot.callback_query_handler(func=lambda call: call.data == "back_to_main")
def handle_back_to_main(call):
    try:
        user_id = call.from_user.id
        
        if not has_reseller_access(user_id):
            bot.answer_callback_query(call.id, "🚫 دسترسی ندارید")
            return
        
        # حذف پیام فعلی
        bot.delete_message(call.message.chat.id, call.message.message_id)
        
        # نمایش منوی اصلی
        from telebot import types
        msg = types.Message(message_id=call.message.message_id, 
                           from_user=call.from_user, 
                           date=call.message.date, 
                           chat=call.message.chat, 
                           content_type='text', 
                           options={}, 
                           json_string="")
        msg.text = "/start"
        handle_start(msg)
        
        bot.answer_callback_query(call.id)
        
    except Exception as e:
        print(f"handle_back_to_main error: {e}")
        bot.answer_callback_query(call.id, "❌ خطا در بازگشت")

@bot.callback_query_handler(func=lambda call: call.data == "noop")
def handle_noop(call):
    """هندلر برای دکمه‌های غیرفعال"""
    bot.answer_callback_query(call.id)

# ========================
# هندلر دکمه حذف کاربران منقضی شده
# ========================
@bot.message_handler(func=lambda message: message.text == '🗑️ حذف کاربران منقضی شده' and has_admin_access(message.from_user.id))
def handle_remove_expired_users(message):
    """حذف دستی کاربران منقضی شده - فقط برای ریپوی خودش (چه ادمین، چه فروشنده)"""
    if not has_admin_access(message.from_user.id):
        bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
        return
    
    user_id = message.from_user.id
    
    # هم برای ادمین اصلی، هم برای فروشنده: فقط ریپوی خودش
    repo_name = get_user_repo(user_id)
    if not repo_name:
        bot.send_message(message.chat.id, "❌ ریپوزیتوری برای شما تنظیم نشده است")
        return
    
    # ارسال پیام در حال پردازش
    processing_msg = bot.send_message(message.chat.id, "🔄 در حال بررسی و حذف کاربران منقضی شده...")
    
    # فقط ریپوی خودش رو چک کن
    removed_count, removed_keys = remove_expired_users_from_repo(repo_name)
    
    # حذف پیام در حال پردازش
    bot.delete_message(message.chat.id, processing_msg.message_id)
    
    # نمایش نتایج
    if removed_count > 0:
        final_message = f"✅ حذف کاربران منقضی شده تکمیل شد\n\n"
        final_message += f"📁 ریپو: {repo_name}\n"
        final_message += f"🗑️ تعداد حذف شده: {removed_count}\n"
        if len(removed_keys) > 0:
            final_message += f"🔑 کلیدهای حذف شده: {', '.join(removed_keys[:5])}"
            if len(removed_keys) > 5:
                final_message += f" و {len(removed_keys) - 5} کاربر دیگر"
    else:
        final_message = "✅ هیچ کاربر منقضی شده‌ای یافت نشد"
    
    bot.send_message(message.chat.id, final_message)

# ========================
# هندلر‌های اصلی
# ========================
@bot.message_handler(commands=['start'])
def handle_start(message):
    try:
        user_id = message.from_user.id
        
        if not has_reseller_access(user_id):
            bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
            return
        
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        
        if user_id == ADMIN_ID:
            # منوی دستی برای ادمین اصلی
            markup.row('🗑️ حذف کاربر', '✏️ ویرایش کاربر', '➕ ساخت کاربر')
            markup.row('📋 مشاهده لیست کاربران')
            markup.row('✅ حذف بن کاربر', '🚫 بن کردن کاربر')  # دکمه‌های جدید
            markup.row('📋 لیست بن شده‌ها')
            markup.row('🗑️ حذف ریسلر', '🤝 افزودن ریسلر')
            markup.row('📋 مشاهده ریسلرها')
            markup.row('🗑️ حذف فروشنده', '👤 افزودن فروشنده')
            markup.row('📋 مشاهده فروشندگان')
            markup.row('🗑️ حذف کاربران منقضی شده')
            
        elif is_seller(user_id):
            # منوی دستی برای فروشنده‌ها
            markup.row('🗑️ حذف کاربر', '✏️ ویرایش کاربر', '➕ ساخت کاربر')
            markup.row('📋 مشاهده لیست کاربران')
            markup.row('✅ حذف بن کاربر', '🚫 بن کردن کاربر')  # دکمه‌های جدید
            markup.row('📋 لیست بن شده‌ها')
            markup.row('🗑️ حذف ریسلر', '🤝 افزودن ریسلر')
            markup.row('📋 مشاهده ریسلرها')
            markup.row('🗑️ حذف کاربران منقضی شده')
            
        else:
            # منوی دستی برای ریسلرها
            markup.row('➕ ساخت کاربر', '📋 مشاهده لیست کاربران')
        
        bot.send_message(message.chat.id, 
                        "🔐 به پنل ادمین خوش آمدید\nلطفاً یک گزینه انتخاب کنید:",
                        reply_markup=markup)
        
    except Exception as e:
        print("start handler error:", e)

# هندلر برای دکمه بازگشت
@bot.message_handler(func=lambda message: message.text == '🔙 بازگشت به منوی اصلی')
def handle_back_button(message):
    user_states.pop(message.from_user.id, None)
    handle_start(message)

# ========================
# هندلرهای ریسلر
# ========================
@bot.message_handler(func=lambda message: message.text == '🤝 افزودن ریسلر' and has_admin_access(message.from_user.id))
def handle_add_reseller(message):
    user_states[message.from_user.id] = {"state": "waiting_reseller_id"}
    bot.send_message(message.chat.id, "🆔 لطفاً ایدی عددی ریسلر را وارد کنید:", 
                    reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_reseller_id")
def handle_reseller_id_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        reseller_id = int(message.text.strip())
        
        # جلوگیری از افزودن خودش
        if reseller_id == message.from_user.id:
            bot.send_message(message.chat.id, "❌ نمی‌توانید خودتان را به عنوان ریسلر اضافه کنید")
            user_states.pop(message.from_user.id, None)
            handle_start(message)
            return
        
        user_states[message.from_user.id] = {
            "state": "waiting_reseller_expiry", 
            "data": {"reseller_id": reseller_id}
        }
        bot.send_message(message.chat.id, 
                        "📅 لطفاً مدت زمان ریسلر را وارد کنید:\n"
                        "مثال: 30 (برای 30 روز)\n"
                        "یا بنویسید: دائمی",
                        reply_markup=create_back_button())
    except ValueError:
        bot.send_message(message.chat.id, "❌ لطفاً یک عدد معتبر وارد کنید:",
                        reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_reseller_expiry")
def handle_reseller_expiry_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        expiry_input = message.text.strip()
        expiry_date = calculate_expiry(expiry_input)
        if not expiry_date:
            bot.send_message(message.chat.id, "❌ لطفاً یک عدد معتبر یا 'دائمی' وارد کنید",
                            reply_markup=create_back_button())
            return
        
        user_data = user_states[message.from_user.id]["data"]
        user_states[message.from_user.id] = {
            "state": "waiting_reseller_max_users", 
            "data": {**user_data, "expiry_date": expiry_date}
        }
        bot.send_message(message.chat.id, 
                        "👥 لطفاً حداکثر تعداد کاربران مجاز را وارد کنید:\n"
                        "مثال: 30 (برای 30 کاربر)\n"
                        "یا بنویسید: دائمی (برای نامحدود)",
                        reply_markup=create_back_button())
    except Exception as e:
        print("handle_reseller_expiry_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در پردازش اطلاعات")

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_reseller_max_users")
def handle_reseller_max_users_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        max_input = message.text.strip()
        max_users = calculate_max_users(max_input)
        if max_users is None:
            bot.send_message(message.chat.id, "❌ لطفاً یک عدد معتبر یا 'دائمی' وارد کنید",
                            reply_markup=create_back_button())
            return
        
        user_data = user_states[message.from_user.id]["data"]
        reseller_id = user_data["reseller_id"]
        expiry_date = user_data["expiry_date"]
        
        if add_reseller(reseller_id, expiry_date, max_users, message.from_user.id):
            max_users_text = "نامحدود" if max_users == -1 else str(max_users)
            expiry_text = "دائمی" if expiry_date == "31-12-9999" else expiry_date
            
            # دریافت نام ریپویی که ریسلر ازش استفاده می‌کنه
            admin_repo = get_user_repo(message.from_user.id)
            
            bot.send_message(message.chat.id, 
                           f"✅ ریسلر با موفقیت افزوده شد\n"
                           f"🆔 ایدی: {reseller_id}\n"
                           f"📅 انقضا: {expiry_text}\n"
                           f"👥 حداکثر کاربر: {max_users_text}\n"
                           f"📁 ریپو: {admin_repo}")
            
            # اطلاع به ریسلر جدید
            try:
                max_info = "نامحدود" if max_users == -1 else f"{max_users} کاربر"
                bot.send_message(reseller_id, 
                               f"🎉 شما به عنوان ریسلر افزوده شدید!\n\n"
                               f"📅 انقضا: {expiry_text}\n"
                               f"👥 حداکثر کاربر: {max_info}\n"
                               f"📁 ریپو: {admin_repo}\n"
                               f"🔐 اکنون می‌توانید از پنل ادمین استفاده کنید.")
            except:
                pass
        else:
            bot.send_message(message.chat.id, "❌ این ریسلر قبلاً افزوده شده است")
        
        user_states.pop(message.from_user.id, None)
        handle_start(message)
        
    except Exception as e:
        print("handle_reseller_max_users_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در افزودن ریسلر")

@bot.message_handler(func=lambda message: message.text == '📋 مشاهده ریسلرها' and has_admin_access(message.from_user.id))
def handle_list_resellers(message):
    resellers_list = format_resellers_list(message.from_user.id)
    bot.send_message(message.chat.id, resellers_list)

@bot.message_handler(func=lambda message: message.text == '🗑️ حذف ریسلر' and has_admin_access(message.from_user.id))
def handle_delete_reseller(message):
    user_states[message.from_user.id] = {"state": "waiting_delete_reseller_id"}
    bot.send_message(message.chat.id, "🗑️ لطفاً ایدی عددی ریسلری که می‌خواهید حذف کنید را وارد کنید:",
                    reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_delete_reseller_id")
def handle_delete_reseller_id_input(message):
    """هندلر حذف ریسلر - نسخه اصلاح شده"""
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        reseller_id = int(message.text.strip())
        current_user_id = message.from_user.id
        
        # بررسی دسترسی
        if not has_admin_access(current_user_id):
            bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
            user_states.pop(current_user_id, None)
            handle_start(message)
            return
        
        # بررسی وجود ریسلر
        reseller = get_reseller_by_id(reseller_id)
        if not reseller:
            bot.send_message(message.chat.id, f"❌ ریسلر با ایدی {reseller_id} یافت نشد")
            user_states.pop(current_user_id, None)
            handle_start(message)
            return
        
        # تبدیل به دیکشنری برای دیباگ
        reseller_dict = dict(reseller)
        
        # اگر فروشنده هست (غیر از ادمین اصلی)، چک کن که ریسلر رو خودش اضافه کرده باشه
        if is_seller(current_user_id) and current_user_id != ADMIN_ID:
            added_by = reseller_dict.get('added_by')
            
            if added_by != current_user_id:
                bot.send_message(message.chat.id, "❌ شما فقط می‌توانید ریسلرهای خودتان را حذف کنید")
                user_states.pop(current_user_id, None)
                handle_start(message)
                return
        
        # حذف ریسلر
        if delete_reseller(reseller_id):
            # همچنین کاربران ساخته شده توسط این ریسلر رو هم حذف کن
            db.execute('DELETE FROM users WHERE created_by = ?', (reseller_id,))
            
            bot.send_message(message.chat.id, f"✅ ریسلر با ایدی {reseller_id} با موفقیت حذف شد")
            
            # اطلاع به ریسلر
            try:
                bot.send_message(reseller_id, "🚫 دسترسی شما به پنل ادمین حذف شد.")
            except Exception as e:
                print(f"⚠️ خطا در ارسال پیام به ریسلر: {e}")
        else:
            bot.send_message(message.chat.id, f"❌ خطا در حذف ریسلر با ایدی {reseller_id}")
        
        user_states.pop(current_user_id, None)
        handle_start(message)
        
    except ValueError:
        bot.send_message(message.chat.id, "❌ لطفاً یک عدد معتبر وارد کنید:")
        # حالت رو نگه دار تا دوباره تلاش کنه
    except Exception as e:
        import traceback
        traceback.print_exc()
        bot.send_message(message.chat.id, "❌ خطا در پردازش درخواست")

# ========================
# هندلرهای فروشنده
# ========================
@bot.message_handler(func=lambda message: message.text == '👤 افزودن فروشنده' and message.from_user.id == ADMIN_ID)
def handle_add_seller(message):
    user_states[message.from_user.id] = {"state": "waiting_seller_id"}
    bot.send_message(message.chat.id, "🆔 لطفاً ایدی عددی فروشنده را وارد کنید:", 
                    reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_seller_id")
def handle_seller_id_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        seller_id = int(message.text.strip())
        
        # جلوگیری از افزودن خودش
        if seller_id == message.from_user.id:
            bot.send_message(message.chat.id, "❌ نمی‌توانید خودتان را به عنوان فروشنده اضافه کنید")
            user_states.pop(message.from_user.id, None)
            handle_start(message)
            return
        
        user_states[message.from_user.id] = {
            "state": "waiting_repo_name", 
            "data": {"seller_id": seller_id}
        }
        bot.send_message(message.chat.id, "📁 لطفاً نام ریپوزیتوری را وارد کنید:",
                        reply_markup=create_back_button())
    except ValueError:
        bot.send_message(message.chat.id, "❌ لطفاً یک عدد معتبر وارد کنید:",
                        reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_repo_name")
def handle_repo_name_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        repo_name = message.text.strip()
        user_data = user_states[message.from_user.id]["data"]
        seller_id = user_data["seller_id"]
        
        if add_seller(seller_id, repo_name, message.from_user.id):
            bot.send_message(message.chat.id, f"✅ فروشنده با موفقیت افزوده شد\n🆔 ایدی: {seller_id}\n📁 ریپو: {repo_name}")
            
            # اطلاع به فروشنده جدید
            try:
                bot.send_message(seller_id, 
                               f"🎉 شما به عنوان فروشنده افزوده شدید!\n\n"
                               f"📁 ریپوزیتوری: {repo_name}\n"
                               f"🔐 اکنون می‌توانید از پنل ادمین استفاده کنید.")
            except:
                pass
        else:
            bot.send_message(message.chat.id, "❌ این فروشنده قبلاً افزوده شده است")
        
        user_states.pop(message.from_user.id, None)
        handle_start(message)
        
    except Exception as e:
        print("handle_repo_name_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در افزودن فروشنده")

@bot.message_handler(func=lambda message: message.text == '📋 مشاهده فروشندگان' and message.from_user.id == ADMIN_ID)
def handle_list_sellers(message):
    sellers_list = format_sellers_list()
    bot.send_message(message.chat.id, sellers_list)

@bot.message_handler(func=lambda message: message.text == '🗑️ حذف فروشنده' and message.from_user.id == ADMIN_ID)
def handle_delete_seller(message):
    user_states[message.from_user.id] = {"state": "waiting_delete_seller_id"}
    bot.send_message(message.chat.id, "🗑️ لطفاً ایدی عددی فروشنده‌ای که می‌خواهید حذف کنید را وارد کنید:",
                    reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_delete_seller_id")
def handle_delete_seller_id_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        seller_id = int(message.text.strip())
        
        seller = get_seller_by_id(seller_id)
        if not seller:
            bot.send_message(message.chat.id, f"❌ فروشنده با ایدی {seller_id} یافت نشد")
            user_states.pop(message.from_user.id, None)
            handle_start(message)
            return
        
        if delete_seller(seller_id):
            bot.send_message(message.chat.id, f"✅ فروشنده با ایدی {seller_id} با موفقیت حذف شد")
            
            # اطلاع به فروشنده
            try:
                bot.send_message(seller_id, "🚫 دسترسی شما به پنل ادمین حذف شد.")
            except:
                pass
        else:
            bot.send_message(message.chat.id, f"❌ خطا در حذف فروشنده با ایدی {seller_id}")
        
        user_states.pop(message.from_user.id, None)
        handle_start(message)
        
    except ValueError:
        bot.send_message(message.chat.id, "❌ لطفاً یک عدد معتبر وارد کنید:",
                        reply_markup=create_back_button())
    except Exception as e:
        print("handle_delete_seller_id_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در حذف فروشنده")

# ========================
# هندلرهای کاربران
# ========================
@bot.message_handler(func=lambda message: message.text == '➕ ساخت کاربر')
def handle_create_user(message):
    if not has_reseller_access(message.from_user.id):
        bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
        return
    
    # بررسی محدودیت ریسلر
    if is_reseller(message.from_user.id):
        can_create, error_msg = can_reseller_create_more_users(message.from_user.id)
        if not can_create:
            bot.send_message(message.chat.id, error_msg)
            return
    
    repo_name = get_user_repo(message.from_user.id)
    if not repo_name:
        bot.send_message(message.chat.id, "❌ ریپوزیتوری برای شما تنظیم نشده است")
        return
    
    user_states[message.from_user.id] = {
        "state": "waiting_username",
        "data": {"repo_name": repo_name}
    }
    bot.send_message(message.chat.id, "👤 لطفاً نام کاربری (کلید) را وارد کنید:",
                    reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_username")
def handle_username_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        key = message.text.strip()
        user_data = user_states[message.from_user.id]["data"]
        repo_name = user_data["repo_name"]
        
        users_list = get_github_users_list_seller(repo_name)
        if users_list is None:
            bot.send_message(message.chat.id, "❌ خطا در ارتباط با گیت‌هاب")
            return
            
        for user_key, expiry, device_id in users_list:
            if user_key == key:
                bot.send_message(message.chat.id, "❌ این کلید قبلاً در ریپوزیتوری استفاده شده است")
                return
        
        user_states[message.from_user.id] = {
            "state": "waiting_expiry", 
            "data": {"key": key, "repo_name": repo_name}
        }
        bot.send_message(message.chat.id, 
                        "📅 لطفاً مدت زمان اشتراک را وارد کنید:\n"
                        "مثال: 30 (برای 30 روز)\n"
                        "یا بنویسید: دائمی",
                        reply_markup=create_back_button())
    except Exception as e:
        print("handle_username_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در پردازش اطلاعات")

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_expiry")
def handle_expiry_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        expiry_input = message.text.strip()
        expiry_date = calculate_expiry(expiry_input)
        if not expiry_date:
            bot.send_message(message.chat.id, "❌ لطفاً یک عدد معتبر یا 'دائمی' وارد کنید",
                            reply_markup=create_back_button())
            return
        
        user_data = user_states[message.from_user.id]["data"]
        key = user_data["key"]
        repo_name = user_data["repo_name"]
        
        hours = None
        if expiry_date != "31-12-9999":
            try:
                days = int(expiry_input)
                hours = days * 24
            except:
                pass
        
        user_states[message.from_user.id] = {
            "state": "waiting_device_id", 
            "data": {"key": key, "repo_name": repo_name, "expiry_date": expiry_date, "hours": hours}
        }
        bot.send_message(message.chat.id, "🆔 لطفاً Device ID را وارد کنید:",
                        reply_markup=create_back_button())
        
    except Exception as e:
        print("handle_expiry_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در پردازش اطلاعات")

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_device_id")
def handle_device_id_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        device_id = message.text.strip()
        user_data = user_states[message.from_user.id]["data"]
        key = user_data["key"]
        repo_name = user_data["repo_name"]
        expiry_date = user_data["expiry_date"]
        hours = user_data["hours"]
        
        success, result = add_account_to_github_seller(repo_name, key, device_id, hours)
        
        if success:
            # ذخیره در دیتابیس با مشخص کردن سازنده
            add_user(key, key, device_id, expiry_date, message.from_user.id)
            
            # نمایش اطلاعات کاربر ساخته شده
            user_info = f"✅ کاربر با موفقیت ساخته شد\n\n🔑 کلید: <code>{key}</code>\n🆔 Device ID: <code>{device_id}</code>\n📅 تاریخ انقضا: {expiry_date}"
            
            # اضافه کردن اطلاعات محدودیت برای ریسلرها
            if is_reseller(message.from_user.id):
                max_users = get_reseller_max_users(message.from_user.id)
                current_count = get_user_count_by_creator(message.from_user.id)
                if max_users != -1:
                    user_info += f"\n\n📊 وضعیت: {current_count}/{max_users}"
            
            bot.send_message(message.chat.id, user_info)
        else:
            error_msg = "خطا در ذخیره‌سازی گیت‌هاب"
            if result == "duplicate":
                error_msg = "این کلید قبلاً استفاده شده است"
            elif result == "read":
                error_msg = "خطا در خواندن از گیت‌هاب"
            elif result == "write":
                error_msg = "خطا در نوشتن در گیت‌هاب"
            
            bot.send_message(message.chat.id, f"❌ {error_msg}")
        
        user_states.pop(message.from_user.id, None)
        handle_start(message)
        
    except Exception as e:
        print("handle_device_id_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در ساخت کاربر")

@bot.message_handler(func=lambda message: message.text == '📋 مشاهده لیست کاربران')
def handle_list_users(message):
    if not has_reseller_access(message.from_user.id):
        bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
        return
    
    repo_name = get_user_repo(message.from_user.id)
    if not repo_name:
        bot.send_message(message.chat.id, "❌ ریپوزیتوری برای شما تنظیم نشده است")
        return
    
    message_text, total_pages, total_users = format_users_list_seller(repo_name, 1)
    
    # اگر صفحه‌بندی دارد
    if total_pages and total_pages > 1:
        markup = create_pagination_markup(1, total_pages)
        bot.send_message(message.chat.id, message_text, reply_markup=markup)
    else:
        # اگر صفحه‌بندی ندارد
        bot.send_message(message.chat.id, message_text)

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_delete_username")
def handle_delete_username_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        key = message.text.strip()
        
        repo_name = get_user_repo(message.from_user.id)
        if not repo_name:
            bot.send_message(message.chat.id, "❌ ریپوزیتوری برای شما تنظیم نشده است")
            user_states.pop(message.from_user.id, None)
            handle_start(message)
            return
        
        # حذف از گیت‌هاب
        github_deleted = delete_user_from_github_seller(repo_name, key)
        
        # حذف از دیتابیس محلی
        local_deleted = delete_user(key)
        
        if github_deleted:
            bot.send_message(message.chat.id, f"✅ کاربر با کلید '<code>{key}</code>' با موفقیت حذف شد")
        elif local_deleted:
            bot.send_message(message.chat.id, f"✅ کاربر '<code>{key}</code>' از دیتابیس محلی حذف شد (در گیت‌هاب یافت نشد)")
        else:
            bot.send_message(message.chat.id, f"❌ کاربر با کلید '<code>{key}</code>' یافت نشد")
        
        user_states.pop(message.from_user.id, None)
        handle_start(message)
    except Exception as e:
        print("handle_delete_username_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در حذف کاربر")
        
@bot.message_handler(func=lambda message: message.text == '🗑️ حذف کاربر' and has_reseller_access(message.from_user.id))
def handle_delete_user(message):
    if not has_reseller_access(message.from_user.id):
        bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
        return
    
    # ریسلرها اجازه حذف کاربر ندارند
    if is_reseller(message.from_user.id) and message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "🚫 ریسلرها اجازه حذف کاربر ندارند")
        return
    
    user_states[message.from_user.id] = {"state": "waiting_delete_username"}
    bot.send_message(message.chat.id, "🗑️ لطفاً نام کاربری (کلید) که می‌خواهید حذف کنید را وارد کنید:",
                    reply_markup=create_back_button())        

# هندلر برای ویرایش کاربر
@bot.message_handler(func=lambda message: message.text == '✏️ ویرایش کاربر')
def handle_edit_user(message):
    if not has_reseller_access(message.from_user.id):
        bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
        return
    
    # ریسلرها اجازه ویرایش کاربر ندارند
    if is_reseller(message.from_user.id) and message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "🚫 ریسلرها اجازه ویرایش کاربر ندارند")
        return
    
    user_states[message.from_user.id] = {"state": "waiting_edit_username"}
    bot.send_message(message.chat.id, "✏️ لطفاً نام کاربری که می‌خواهید ویرایش کنید را وارد کنید:",
                    reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_edit_username")
def handle_edit_username_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        key = message.text.strip()
        
        repo_name = get_user_repo(message.from_user.id)
        if not repo_name:
            bot.send_message(message.chat.id, "❌ ریپوزیتوری برای شما تنظیم نشده است")
            user_states.pop(message.from_user.id, None)
            handle_start(message)
            return
        
        # پیدا کردن کاربر در گیت‌هاب
        users_list = get_github_users_list_seller(repo_name)
        if users_list is None:
            bot.send_message(message.chat.id, "❌ خطا در ارتباط با گیت‌هاب")
            user_states.pop(message.from_user.id, None)
            handle_start(message)
            return
            
        user_found = False
        current_expiry = None
        current_device_id = None
        
        for user_key, expiry, device_id in users_list:
            if user_key == key:
                user_found = True
                current_expiry = expiry
                current_device_id = device_id
                break
        
        if not user_found:
            bot.send_message(message.chat.id, f"❌ کاربر با کلید '<code>{key}</code>' یافت نشد")
            user_states.pop(message.from_user.id, None)
            handle_start(message)
            return
        
        user_states[message.from_user.id] = {
            "state": "waiting_edit_choice", 
            "data": {
                "key": key, 
                "repo_name": repo_name, 
                "current_expiry": current_expiry,
                "current_device_id": current_device_id
            }
        }
        
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
        markup.add(
            types.KeyboardButton('📅 ویرایش تاریخ انقضا'),
            types.KeyboardButton('🆔 ویرایش Device ID'),
            types.KeyboardButton('🔙 بازگشت به منوی اصلی')
        )
        
        bot.send_message(message.chat.id, 
                        f"✏️ ویرایش کاربر: <code>{key}</code>\n"
                        f"📅 انقضای فعلی: {current_expiry}\n"
                        f"🆔 Device ID فعلی: <code>{current_device_id}</code>\n\n"
                        "لطفاً گزینه مورد نظر را انتخاب کنید:",
                        reply_markup=markup)
    except Exception as e:
        print("handle_edit_username_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در ویرایش کاربر")

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_edit_choice")
def handle_edit_choice_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    user_data = user_states[message.from_user.id]["data"]
    
    if message.text == '📅 ویرایش تاریخ انقضا':
        user_states[message.from_user.id] = {
            "state": "waiting_new_expiry", 
            "data": user_data
        }
        bot.send_message(message.chat.id, 
                        f"✏️ ویرایش تاریخ انقضا برای کاربر: <code>{user_data['key']}</code>\n"
                        f"📅 انقضای فعلی: {user_data['current_expiry']}\n\n"
                        "لطفاً مدت زمان جدید اشتراک را وارد کنید:\n"
                        "مثال: 30 (برای 30 روز)\n"
                        "یا بنویسید: دائمی",
                        reply_markup=create_back_button())
    
    elif message.text == '🆔 ویرایش Device ID':
        user_states[message.from_user.id] = {
            "state": "waiting_new_device_id", 
            "data": user_data
        }
        bot.send_message(message.chat.id, 
                        f"✏️ ویرایش Device ID برای کاربر: <code>{user_data['key']}</code>\n"
                        f"🆔 Device ID فعلی: <code>{user_data['current_device_id']}</code>\n\n"
                        "لطفاً Device ID جدید را وارد کنید:",
                        reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_new_expiry")
def handle_new_expiry_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        expiry_input = message.text.strip()
        user_data = user_states[message.from_user.id]["data"]
        key = user_data["key"]
        repo_name = user_data["repo_name"]
        current_device_id = user_data["current_device_id"]
        
        expiry_date = calculate_expiry(expiry_input)
        if not expiry_date:
            bot.send_message(message.chat.id, "❌ لطفاً یک عدد معتبر یا 'دائمی' وارد کنید",
                            reply_markup=create_back_button())
            return
        
        # برای ویرایش در گیت‌هاب، باید کاربر را حذف و دوباره اضافه کنیم
        data, sha = github_get_file_seller(repo_name)
        if data is None:
            bot.send_message(message.chat.id, "❌ خطا در ارتباط با گیت‌هاب")
            return
        
        user_found = None
        new_data = []
        for user in data:
            if user.get('key') == key:
                user_found = user
            else:
                new_data.append(user)
        
        if not user_found:
            bot.send_message(message.chat.id, f"❌ کاربر با کلید '<code>{key}</code>' در گیت‌هاب یافت نشد")
            user_states.pop(message.from_user.id, None)
            handle_start(message)
            return
        
        # محاسبه ساعت جدید
        hours = None
        if expiry_date != "31-12-9999":
            try:
                days = int(expiry_input)
                hours = days * 24
            except:
                pass
        
        # آپدیت تاریخ انقضا
        user_found['expirydate'] = expiry_date
        
        # اضافه کردن کاربر با اطلاعات جدید
        new_data.append(user_found)
        
        # ذخیره در گیت‌هاب
        ok = github_save_file_seller(repo_name, new_data, sha, msg=f"Update expiry for {key}")
        
        if ok:
            # آپدیت در دیتابیس محلی
            update_user_expiry(key, expiry_date)
            
            bot.send_message(message.chat.id,
                           f"✅ کاربر با موفقیت ویرایش شد\n\n"
                           f"🔑 کلید: <code>{key}</code>\n"
                           f"📅 تاریخ انقضای جدید: {expiry_date}")
        else:
            bot.send_message(message.chat.id, "❌ خطا در ویرایش کاربر در گیت‌هاب")
        
        user_states.pop(message.from_user.id, None)
        handle_start(message)
        
    except Exception as e:
        print("handle_new_expiry_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در ویرایش کاربر")

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_new_device_id")
def handle_new_device_id_input(message):
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
        
    try:
        new_device_id = message.text.strip()
        user_data = user_states[message.from_user.id]["data"]
        key = user_data["key"]
        repo_name = user_data["repo_name"]
        current_expiry = user_data["current_expiry"]
        
        # برای ویرایش در گیت‌هاب، باید کاربر را حذف و دوباره اضافه کنیم
        data, sha = github_get_file_seller(repo_name)
        if data is None:
            bot.send_message(message.chat.id, "❌ خطا در ارتباط با گیت‌هاب")
            return
        
        user_found = None
        new_data = []
        for user in data:
            if user.get('key') == key:
                user_found = user
            else:
                new_data.append(user)
        
        if not user_found:
            bot.send_message(message.chat.id, f"❌ کاربر با کلید '<code>{key}</code>' در گیت‌هاب یافت نشد")
            user_states.pop(message.from_user.id, None)
            handle_start(message)
            return
        
        # آپدیت Device ID
        user_found['device_id'] = new_device_id
        
        # اضافه کردن کاربر با اطلاعات جدید
        new_data.append(user_found)
        
        # ذخیره در گیت‌هاب
        ok = github_save_file_seller(repo_name, new_data, sha, msg=f"Update device ID for {key}")
        
        if ok:
            # آپدیت در دیتابیس محلی
            update_user_device_id(key, new_device_id)
            
            bot.send_message(message.chat.id,
                           f"✅ کاربر با موفقیت ویرایش شد\n\n"
                           f"🔑 کلید: <code>{key}</code>\n"
                           f"🆔 Device ID جدید: <code>{new_device_id}</code>")
        else:
            bot.send_message(message.chat.id, "❌ خطا در ویرایش کاربر در گیت‌هاب")
        
        user_states.pop(message.from_user.id, None)
        handle_start(message)
        
    except Exception as e:
        print("handle_new_device_id_input error:", e)
        bot.send_message(message.chat.id, "❌ خطا در ویرایش کاربر")

# ========================
# هندلرهای بن کردن کاربر
# ========================
@bot.message_handler(func=lambda message: message.text == '🚫 بن کردن کاربر' and has_admin_access(message.from_user.id))
def handle_ban_user(message):
    """هندلر بن کردن کاربر"""
    user_id = message.from_user.id
    
    if not has_admin_access(user_id):
        bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
        return
    
    repo_name = get_user_repo(user_id)
    if not repo_name:
        bot.send_message(message.chat.id, "❌ ریپوزیتوری برای شما تنظیم نشده است")
        return
    
    user_states[user_id] = {
        "state": "waiting_ban_device_id",
        "data": {"repo_name": repo_name}
    }
    bot.send_message(message.chat.id, 
                    "🚫 لطفاً Device ID کاربر مورد نظر برای بن کردن را وارد کنید:",
                    reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_ban_device_id")
def handle_ban_device_id_input(message):
    """دریافت Device ID برای بن کردن"""
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
    
    user_id = message.from_user.id
    device_id = message.text.strip()
    repo_name = user_states[user_id]["data"]["repo_name"]
    
    # ارسال پیام در حال پردازش
    processing = bot.send_message(message.chat.id, "🔄 در حال بن کردن کاربر...")
    
    # بن کردن کاربر
    success, result_msg = ban_user_in_github(repo_name, device_id)
    
    # حذف پیام در حال پردازش
    bot.delete_message(message.chat.id, processing.message_id)
    
    # نمایش نتیجه
    bot.send_message(message.chat.id, result_msg)
    
    # پاک کردن state و بازگشت به منو
    user_states.pop(user_id, None)
    handle_start(message)

@bot.message_handler(func=lambda message: message.text == '✅ حذف بن کاربر' and has_admin_access(message.from_user.id))
def handle_unban_user(message):
    """هندلر حذف بن کاربر"""
    user_id = message.from_user.id
    
    if not has_admin_access(user_id):
        bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
        return
    
    repo_name = get_user_repo(user_id)
    if not repo_name:
        bot.send_message(message.chat.id, "❌ ریپوزیتوری برای شما تنظیم نشده است")
        return
    
    user_states[user_id] = {
        "state": "waiting_unban_device_id",
        "data": {"repo_name": repo_name}
    }
    bot.send_message(message.chat.id, 
                    "✅ لطفاً Device ID کاربر مورد نظر برای حذف بن را وارد کنید:",
                    reply_markup=create_back_button())

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("state") == "waiting_unban_device_id")
def handle_unban_device_id_input(message):
    """دریافت Device ID برای حذف بن"""
    if message.text == '🔙 بازگشت به منوی اصلی':
        handle_back_button(message)
        return
    
    user_id = message.from_user.id
    device_id = message.text.strip()
    repo_name = user_states[user_id]["data"]["repo_name"]
    
    # ارسال پیام در حال پردازش
    processing = bot.send_message(message.chat.id, "🔄 در حال حذف بن کاربر...")
    
    # حذف بن کاربر
    success, result_msg = unban_user_in_github(repo_name, device_id)
    
    # حذف پیام در حال پردازش
    bot.delete_message(message.chat.id, processing.message_id)
    
    # نمایش نتیجه
    bot.send_message(message.chat.id, result_msg)
    
    # پاک کردن state و بازگشت به منو
    user_states.pop(user_id, None)
    handle_start(message)

@bot.message_handler(func=lambda message: message.text == '📋 لیست بن شده‌ها' and has_admin_access(message.from_user.id))
def handle_list_banned(message):
    """نمایش لیست کاربران بن شده با صفحه‌بندی"""
    user_id = message.from_user.id
    
    if not has_admin_access(user_id):
        bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
        return
    
    repo_name = get_user_repo(user_id)
    if not repo_name:
        bot.send_message(message.chat.id, "❌ ریپوزیتوری برای شما تنظیم نشده است")
        return
    
    # ارسال پیام در حال پردازش
    processing = bot.send_message(message.chat.id, "🔄 در حال دریافت لیست بن شده‌ها...")
    
    # دریافت لیست
    banned_list = get_banned_users_list(repo_name)
    
    if banned_list is None:
        bot.delete_message(message.chat.id, processing.message_id)
        bot.send_message(message.chat.id, "❌ خطا در دریافت لیست بن شده‌ها")
        return
    
    if not banned_list:
        bot.delete_message(message.chat.id, processing.message_id)
        bot.send_message(message.chat.id, "📭 هیچ کاربر بن شده‌ای وجود ندارد")
        return
    
    # صفحه‌بندی
    banned_page, total_pages, total_users = paginate_banned_users(banned_list, 1)
    
    # فرمت‌بندی متن
    message_text = format_banned_users_page(banned_page, 1, total_pages, total_users)
    
    # حذف پیام در حال پردازش
    bot.delete_message(message.chat.id, processing.message_id)
    
    # ایجاد دکمه‌های صفحه‌بندی
    markup = create_banned_pagination_markup(1, total_pages)
    
    # نمایش لیست با دکمه‌ها
    bot.send_message(message.chat.id, message_text, reply_markup=markup)
    
@bot.callback_query_handler(func=lambda call: call.data.startswith('banned_page_'))
def handle_banned_pagination(call):
    try:
        user_id = call.from_user.id
        
        if not has_admin_access(user_id):
            bot.answer_callback_query(call.id, "🚫 دسترسی ندارید")
            return
        
        # استخراج شماره صفحه از callback data
        requested_page = int(call.data.split('_')[2])
        
        repo_name = get_user_repo(user_id)
        if not repo_name:
            bot.answer_callback_query(call.id, "❌ ریپوزیتوری برای شما تنظیم نشده است")
            return
        
        # دریافت لیست بن شده‌ها
        banned_list = get_banned_users_list(repo_name)
        if not banned_list:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text="📭 هیچ کاربر بن شده‌ای وجود ندارد"
            )
            return
        
        # صفحه‌بندی
        banned_page, total_pages, total_users = paginate_banned_users(banned_list, requested_page)
        
        if not banned_page and requested_page > 1:
            # اگر صفحه خالی است و صفحه اول نیست، به صفحه اول برو
            requested_page = 1
            banned_page, total_pages, total_users = paginate_banned_users(banned_list, requested_page)
        
        # فرمت‌بندی متن
        message_text = format_banned_users_page(banned_page, requested_page, total_pages, total_users)
        
        # ایجاد دکمه‌های صفحه‌بندی
        markup = create_banned_pagination_markup(requested_page, total_pages)
        
        # آپدیت پیام
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=message_text,
            reply_markup=markup
        )
        
        bot.answer_callback_query(call.id)
        
    except Exception as e:
        print(f"handle_banned_pagination error: {e}")
        bot.answer_callback_query(call.id, "❌ خطا در نمایش صفحه")
        
# هندلر برای پیام‌های دیگر
@bot.message_handler(func=lambda message: True)
def handle_other_messages(message):
    if not has_reseller_access(message.from_user.id):
        bot.send_message(message.chat.id, "🚫 دسترسی ندارید")
        return
    
    bot.send_message(message.chat.id, "لطفاً از منوی زیر استفاده کنید")

# ========================
# اجرا
# ========================
def alive_printer():
    while True:
        try:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ✅ I'm alive")
        except Exception:
            pass
        time.sleep(1800)

if __name__ == "__main__":
    print("🚀 Admin Panel Bot is running...")
    
    # آپدیت اسکیما دیتابیس
    update_database_schema()
    
    t1 = threading.Thread(target=alive_printer, daemon=True)
    t1.start()
    
    try:
        print("🤖 ربات در حال اجراست...")
        bot.infinity_polling(timeout=60, long_polling_timeout=30)
    except KeyboardInterrupt:
        print("\n🛑 توقف توسط کاربر")
    except Exception as e:
        print(f"⚠️ خطای ناشناخته: {e}")
