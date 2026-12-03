<div align="center">

# ⚡ Admin Panel

### Advanced Telegram Administration System

A Python-powered Telegram bot for managing users, subscriptions, sellers, resellers and GitHub-based access control.

<br>

[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Telegram](https://img.shields.io/badge/Telegram-Bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://telegram.org/)
[![GitHub](https://img.shields.io/badge/GitHub-API-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/)
[![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge&logo=opensourceinitiative&logoColor=white)](LICENSE)

<br>

[🇬🇧 English](#english) • [🇮🇷 فارسی](#فارسی)

</div>

---

<a id="english"></a>

# 🇬🇧 English

## 📌 About

**Admin Panel** is a Python-based Telegram administration system built to provide centralized management of users, subscriptions, sellers and resellers.

Powered by the **GitHub REST API**, the project manages remote user data across GitHub repositories while using **SQLite** for local database operations.

The system implements role-based access control, providing dedicated management capabilities for administrators, sellers and resellers.

## ✨ Features

### 👥 User Management
- Create, edit and delete user accounts.
- View and manage registered users.
- Set and update subscription expiration dates.
- Identify expired accounts.
- Browse user lists with pagination.

### 🔗 GitHub Integration
- Manage remote user data through GitHub REST API.
- Work with `activeuser.json` and `banned.json`.
- Support dedicated repositories for sellers.
- Perform repository-based data operations.

### 🛠️ Seller Management
- Add and remove sellers.
- Assign dedicated repositories.
- Manage seller-related user accounts.
- Control seller permissions.

### 🤝 Reseller Management
- Create and remove reseller accounts.
- Configure reseller expiration dates.
- Set user creation limits.
- Apply role-based restrictions.

### 🔐 Access Control
- Separate administrator, seller and reseller permissions.
- Manage device identifiers.
- Ban and unban device IDs.
- View registered and banned users.

### 🗄️ Database
- SQLite-based local storage.
- Persistent user, seller and reseller records.
- Structured database management.

### 🤖 Telegram Interface
- Interactive inline keyboards.
- Dedicated administration menus.
- Paginated user management.
- Role-based management interface.

## 🧰 Tech Stack

<div align="center">

| Technology | Purpose |
|:---:|:---|
| ![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white) | Core application |
| ![Telegram](https://img.shields.io/badge/PyTelegramBotAPI-26A5E4?style=flat&logo=telegram&logoColor=white) | Telegram Bot API |
| ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat&logo=sqlite&logoColor=white) | Local database |
| ![Requests](https://img.shields.io/badge/Requests-222222?style=flat&logo=python&logoColor=white) | HTTP communication |
| ![GitHub](https://img.shields.io/badge/GitHub_REST_API-181717?style=flat&logo=github&logoColor=white) | Remote data management |
| ![Python](https://img.shields.io/badge/Pytz-3776AB?style=flat&logo=python&logoColor=white) | Timezone handling |

</div>

## 📂 Project Structure

    Admin-Panel/
    │
    ├── bot_tele.py
    ├── README.md
    ├── LICENSE
    └── .gitignore

> Runtime files, including the SQLite database, may be generated automatically.

## ⚙️ Requirements

- Python 3.9+
- Telegram Bot Token
- Telegram Administrator ID
- GitHub Account
- GitHub Personal Access Token

## 🚀 Installation

**1. Clone the repository**

    git clone https://github.com/AmirXplus/Admin-Panel.git
    cd Admin-Panel

**2. Install dependencies**

    pip install pyTelegramBotAPI requests pytz

**3. Configure environment variables**

    export BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
    export ADMIN_ID="YOUR_TELEGRAM_USER_ID"
    export GITHUB_OWNER="YOUR_GITHUB_USERNAME"
    export GITHUB_TOKEN="YOUR_GITHUB_TOKEN"

**4. Start the bot**

    python bot.py

## 🔒 Security

- Never expose your Telegram bot token.
- Keep GitHub access tokens private.
- Use only the permissions required by the application.
- Avoid committing sensitive user information.
- Keep database files and credentials out of public repositories.

## 📜 License

Distributed under the **MIT License**.

See the [LICENSE](LICENSE) file for more information.

---

<a id="فارسی"></a>

# 🇮🇷 فارسی

## 📌 درباره پروژه

**Admin Panel** یک سیستم مدیریتی مبتنی بر پایتون و تلگرام است که با هدف مدیریت متمرکز کاربران، اشتراک‌ها، فروشندگان و ریسلرها توسعه داده شده است.

این پروژه با استفاده از **GitHub REST API** اطلاعات کاربران را در ریپازیتوری‌های گیت‌هاب مدیریت می‌کند و برای عملیات و ذخیره‌سازی اطلاعات محلی از **SQLite** بهره می‌برد.

سیستم دارای ساختار سطح‌بندی دسترسی است و امکانات مدیریتی مجزایی برای ادمین، فروشنده و ریسلر ارائه می‌دهد.

## ✨ امکانات

### 👥 مدیریت کاربران
- ساخت، ویرایش و حذف حساب کاربران
- مشاهده و مدیریت کاربران ثبت‌شده
- تعیین و ویرایش تاریخ انقضای اشتراک
- شناسایی کاربران منقضی‌شده
- نمایش صفحه‌بندی‌شده فهرست کاربران

### 🔗 اتصال به GitHub
- مدیریت اطلاعات کاربران از طریق GitHub REST API
- کار با فایل‌های `activeuser.json` و `banned.json`
- پشتیبانی از ریپازیتوری اختصاصی فروشندگان
- انجام عملیات مدیریت اطلاعات در ریپازیتوری‌ها

### 🛠️ مدیریت فروشندگان
- افزودن و حذف فروشنده
- اختصاص ریپازیتوری اختصاصی
- مدیریت کاربران مربوط به فروشندگان
- کنترل سطح دسترسی فروشندگان

### 🤝 مدیریت ریسلرها
- ساخت و حذف حساب ریسلر
- تعیین تاریخ انقضای ریسلر
- تعیین محدودیت ساخت کاربران
- اعمال محدودیت بر اساس سطح دسترسی

### 🔐 کنترل دسترسی
- تفکیک سطح دسترسی ادمین، فروشنده و ریسلر
- مدیریت شناسه دستگاه‌ها
- بن و آن‌بن Device ID
- مشاهده فهرست کاربران و کاربران مسدودشده

### 🗄️ پایگاه داده
- ذخیره‌سازی اطلاعات با SQLite
- نگهداری اطلاعات کاربران، فروشندگان و ریسلرها
- مدیریت ساختاریافته اطلاعات محلی

### 🤖 رابط کاربری تلگرام
- منوهای تعاملی با Inline Keyboard
- بخش‌های مدیریتی مجزا
- صفحه‌بندی فهرست کاربران
- رابط مدیریتی مبتنی بر سطح دسترسی

## 🧰 فناوری‌های استفاده‌شده

<div align="center">

| فناوری | کاربرد |
|:---:|:---|
| ![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white) | هسته اصلی برنامه |
| ![Telegram](https://img.shields.io/badge/PyTelegramBotAPI-26A5E4?style=flat&logo=telegram&logoColor=white) | ارتباط با تلگرام |
| ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat&logo=sqlite&logoColor=white) | پایگاه داده محلی |
| ![Requests](https://img.shields.io/badge/Requests-222222?style=flat&logo=python&logoColor=white) | ارتباط HTTP |
| ![GitHub](https://img.shields.io/badge/GitHub_REST_API-181717?style=flat&logo=github&logoColor=white) | مدیریت اطلاعات آنلاین |
| ![Python](https://img.shields.io/badge/Pytz-3776AB?style=flat&logo=python&logoColor=white) | مدیریت منطقه زمانی |

</div>

## 📂 ساختار پروژه

    Admin-Panel/
    │
    ├── bot_tele.py
    ├── README.md
    ├── LICENSE
    └── .gitignore

> فایل‌هایی مانند دیتابیس SQLite ممکن است هنگام اجرای برنامه به‌صورت خودکار ایجاد شوند.

## ⚙️ پیش‌نیازها

- Python نسخه 3.9 یا جدیدتر
- توکن ربات تلگرام
- شناسه عددی ادمین
- حساب GitHub
- توکن GitHub با دسترسی‌های موردنیاز

## 🚀 نصب و راه‌اندازی

**۱. دریافت پروژه**

    git clone https://github.com/AmirXplus/Admin-Panel.git
    cd Admin-Panel

**۲. نصب کتابخانه‌ها**

    pip install pyTelegramBotAPI requests pytz

**۳. تنظیم متغیرهای محیطی**

    export BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
    export ADMIN_ID="YOUR_TELEGRAM_USER_ID"
    export GITHUB_OWNER="YOUR_GITHUB_USERNAME"
    export GITHUB_TOKEN="YOUR_GITHUB_TOKEN"

**۴. اجرای ربات**

    python bot.py

## 🔒 نکات امنیتی

- توکن ربات تلگرام را در اختیار دیگران قرار ندهید.
- توکن دسترسی GitHub را محرمانه نگه دارید.
- فقط مجوزهای موردنیاز برنامه را به توکن GitHub اختصاص دهید.
- اطلاعات حساس کاربران را در ریپازیتوری عمومی منتشر نکنید.
- فایل‌های دیتابیس و اطلاعات محرمانه را از Git خارج نگه دارید.

## 📜 لایسنس

این پروژه تحت مجوز **MIT License** منتشر شده است.

برای مشاهده جزئیات، فایل [LICENSE](LICENSE) را مطالعه کنید.

---

<div align="center">

### ⚡ Admin Panel

**Developed with [AmirXplus](https://github.com/AmirXplus)**

[GitHub Repository](https://github.com/AmirXplus/Admin-Panel)

</div>
