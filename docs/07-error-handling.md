# Розділ 7. Обробка помилок

## Баг, з якого починається розділ

Якщо в «Edit Profile» змінити ім'я на вже зайняте, `commit()` порушить `UNIQUE` в БД, і вилетить `IntegrityError` → **500 Internal Server Error**. Виправлення — валідатор `validate_username` в `EditProfileForm` (див. розділ 6). Тепер помилка ловиться ще на рівні форми, і користувач бачить зрозуміле повідомлення.

## Debug-режим

У `.flaskenv` є `FLASK_DEBUG=1`. Що він дає:
- **Інтерактивний дебагер.** При помилці в браузері видно повний traceback, і в кожному кадрі стеку можна виконати Python-код. **У продакшні це смертельно небезпечно:** будь-хто зможе виконувати код на сервері.
- **Reloader.** Сервер перезапускається сам, коли змінюєш `.py`-файли.

Якщо закоментувати `FLASK_DEBUG=1`, застосунок поводиться «як у продакшні»: замість traceback показуються наші сторінки помилок, і вмикається логування.

## Власні сторінки помилок (`errors.py`)

```python
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500
```

- `@app.errorhandler(код)` реєструє функцію, яку Flask викликає замість стандартної сторінки помилки.
- Повертається **кортеж** `(html, статус)`. Без другого елемента відповідь мала б статус 200, і пошуковики й браузер вважали б, що все гаразд.
- `db.session.rollback()` у 500: якщо помилка сталася посеред роботи з БД, сесія може бути в «зламаному» стані, і без відкату будь-який запит у шаблоні впаде знову.
- `errors.py` імпортується в `app/__init__.py` (`from app import routes, models, errors`). Без цього імпорту декоратори не виконались би, і обробники не зареєструвались би.

## Логування

Увесь код логування в `app/__init__.py` загорнутий в `if not app.debug:`. У debug-режимі він не потрібен, бо помилки видно і так.

### Листи адміністратору

```python
mail_handler = SMTPHandler(mailhost=(MAIL_SERVER, MAIL_PORT), fromaddr=..., toaddrs=ADMINS,
                           subject='Microblog Failure', credentials=auth, secure=secure)
mail_handler.setLevel(logging.ERROR)
app.logger.addHandler(mail_handler)
```

`SMTPHandler` — стандартний обробник модуля `logging`. Кожне повідомлення рівня ERROR і вище (а необроблені винятки у Flask логуються саме як ERROR) відправляється листом на адреси з `ADMINS`. Обробник вмикається, тільки якщо задано `MAIL_SERVER`.

Як перевірити: запусти локальний поштовий сервер (розділ 10), задай `MAIL_SERVER`/`MAIL_PORT`, вимкни debug і спровокуй помилку. Traceback прийде «листом» у термінал aiosmtpd.

### Лог у файл

```python
file_handler = RotatingFileHandler('logs/microblog.log', maxBytes=10240, backupCount=10)
```

- Логи пишуться у `logs/microblog.log`.
- **Ротація:** коли файл досягає 10 КБ, він перейменовується в `.log.1`, і починається новий файл. Зберігається не більше 10 старих файлів, тож диск не переповниться.
- Формат містить час, рівень, повідомлення, файл і рядок.
- `app.logger.info('Microblog startup')` записує рядок при кожному старті. Його видно й при запуску `python tests.py`, бо тести запускаються без debug.
