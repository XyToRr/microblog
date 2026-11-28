# 0. Загальна картина

## Що це за застосунок

Microblog — це міні-Twitter. Користувачі реєструються, пишуть короткі пости (до 140 символів), підписуються один на одного, бачать стрічку постів тих, на кого підписані, і (наш власний функціонал) лайкають пости.

## Структура проєкту

```
D:\Projects\microblog\
├── venv\                    ← віртуальне середовище (свій Python + бібліотеки)
├── app\                     ← пакет застосунку (Python-пакет, бо має __init__.py)
│   ├── __init__.py          ← створює app, db, login, mail, moment; налаштовує логування
│   ├── models.py            ← моделі БД: User, Post, таблиці followers і post_likes
│   ├── forms.py             ← усі веб-форми (Flask-WTF)
│   ├── routes.py            ← усі сторінки (view-функції)
│   ├── errors.py            ← обробники помилок 404/500
│   ├── email.py             ← відправлення листів
│   └── templates\           ← HTML-шаблони Jinja2
│       ├── base.html        ← «каркас» сторінки: навбар, flash, підключення CSS/JS
│       ├── bootstrap_wtf.html ← макроси для красивого рендеру форм
│       ├── _post.html       ← один пост (+ кнопка лайку)
│       ├── _pagination.html ← кнопки «новіші/старіші»
│       ├── index.html, user.html, login.html, register.html, ...
│       ├── post_likes.html  ← «хто лайкнув» (лайки)
│       └── email\           ← шаблони листів (txt + html)
├── migrations\              ← історія змін схеми БД (Alembic)
│   └── versions\            ← 5 міграцій: users, posts, нові поля, followers, post_likes
├── docs\                    ← ця документація
├── logs\                    ← з'являється, коли застосунок працює без debug (розділ 7)
├── app.db                   ← файл бази SQLite
├── config.py                ← клас Config з усіма налаштуваннями
├── microblog.py             ← точка входу (FLASK_APP) + контекст для flask shell
├── .flaskenv                ← змінні середовища для команди flask
├── tests.py                 ← юніт-тести моделей
└── requirements.txt         ← список залежностей з версіями
```

## Як запит проходить через застосунок

Візьмемо приклад: залогінений користувач відкриває `http://127.0.0.1:5000/user/bob`.

1. **Браузер** надсилає HTTP-запит `GET /user/bob` разом із cookie `session`.
2. **Werkzeug** (веб-сервер розробки, на якому стоїть Flask) приймає запит і передає його Flask.
3. **Flask** створює *контекст запиту*: з'являються глобальні `request`, `session`, `g`.
4. Спрацьовують функції `@app.before_request`. У нас це `before_request()` у `routes.py`: вона оновлює `current_user.last_seen`.
   - Щоб дізнатися `current_user`, **Flask-Login** читає з cookie-сесії id користувача і викликає наш `load_user(id)` → `db.session.get(User, id)`.
5. Flask шукає маршрут, який підходить під URL. Він знаходить `@app.route('/user/<username>')` і викликає `user(username='bob')`.
6. Перед цим спрацьовує декоратор `@login_required`. Якщо користувач не залогінений, буде редірект на `/login?next=/user/bob`.
7. View-функція робить запити до БД через **SQLAlchemy** (знайти користувача, взяти його пости з пагінацією).
8. `render_template('user.html', ...)` рендерить шаблон **Jinja2**: `user.html` розширює `base.html`, у циклі вставляє `_post.html` і так далі. На виході виходить готовий HTML-рядок.
9. Flask загортає HTML у відповідь `200 OK` і віддає її браузеру.
10. Браузер завантажує Bootstrap (CSS/JS) і moment.js з CDN. Moment.js перетворює UTC-дати у «20 minutes ago» за часовим поясом користувача.

## Розширення Flask, які ми використали

| Розширення | Розділ | Навіщо |
|---|---|---|
| python-dotenv | 1 | Читає `.flaskenv`, щоб не задавати змінні середовища вручну |
| Flask-WTF (+ WTForms) | 3 | Форми, валідація, CSRF-захист |
| email-validator | 5 | Потрібен валідатору `Email()` |
| Flask-SQLAlchemy | 4 | Інтеграція SQLAlchemy (ORM) з Flask |
| Flask-Migrate (Alembic) | 4 | Міграції схеми БД |
| Flask-Login | 5 | Сесії користувачів: login/logout, `current_user`, `@login_required` |
| Flask-Mail | 10 | Відправлення листів через SMTP |
| PyJWT | 10 | Підписані токени для посилань скидання пароля |
| Flask-Moment | 12 | Обгортка над moment.js для дат |
| aiosmtpd | 10 | Локальний «фейковий» поштовий сервер для тестування |

## Як запускати

```powershell
cd D:\Projects\microblog
.\venv\Scripts\Activate.ps1
flask db upgrade
flask run
```

Команда `flask` сама читає `.flaskenv`. Там `FLASK_APP=microblog.py` вказує, де застосунок, а `FLASK_DEBUG=1` вмикає режим налагодження: автоперезапуск при зміні коду й інтерактивний дебагер у браузері.

> Якщо PowerShell не дає запустити `Activate.ps1` (помилка про execution policy), виконай один раз
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. Можна й без активації: `.\venv\Scripts\flask.exe run`.

## Чим ця реалізація відрізняється від тексту туторіалу

- **Python 3.9.** Саме він стоїть на цьому комп'ютері. Тому в анотаціях типів використано `Optional[str]` замість `str | None`, як і в туторіалі.
- **`_pagination.html`.** У туторіалі однаковий HTML пагінації скопійовано в `index.html` і `user.html`. Тут він винесений в окремий include, бо потрібен ще й на сторінці лайків.
- **`is_safe_next()`.** Туторіал перевіряє `?next=` лише через `urlsplit(next).netloc == ''`. Тут додано ще перевірку на `//` і `/\`: браузери трактують такі адреси як інший домен.
- **Пошта на `127.0.0.1` замість `localhost`.** Пояснення в розділі 10.
- **Лайки.** Їх немає в туторіалі, див. [13-likes.md](13-likes.md).
