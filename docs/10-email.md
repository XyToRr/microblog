# Розділ 10. Підтримка email (скидання пароля)

## Flask-Mail

```python
mail = Mail(app)
```

Flask-Mail бере налаштування з `app.config`: `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USE_TLS`, `MAIL_USERNAME`, `MAIL_PASSWORD` (див. `config.py`). Усі вони читаються зі змінних середовища.

## Як протестувати пошту локально (як у туторіалі)

Справжній поштовий сервер для розробки не потрібен. Пакет **aiosmtpd** запускає «фейковий» SMTP-сервер, який нікуди нічого не відправляє, а просто **друкує листи в термінал**.

**Термінал 1** — поштовий сервер:

```powershell
cd D:\Projects\microblog
.\venv\Scripts\aiosmtpd.exe -n -c aiosmtpd.handlers.Debugging -l 127.0.0.1:8025
```

**Термінал 2** — застосунок. Розкоментуй у `.flaskenv` рядки `MAIL_SERVER=127.0.0.1` і `MAIL_PORT=8025`, потім:

```powershell
.\venv\Scripts\flask.exe run
```

Далі: Login → «Forgot Your Password? Click to Reset It» → ввести email існуючого користувача. У терміналі 1 з'явиться лист із посиланням. Його треба скопіювати в браузер і задати новий пароль.

> **Чому `127.0.0.1`, а не `localhost`, як у туторіалі.** На Windows `localhost` часто резолвиться в IPv6-адресу `::1`. Якщо сервер слухає одну адресу, а Flask-Mail стукає на іншу, з'єднання не встановлюється (`ConnectionRefusedError`). Явна IPv4-адреса `127.0.0.1` прибирає цю проблему. Я на це натрапив під час перевірки.

Для справжньої пошти (наприклад, Gmail) задай `MAIL_SERVER=smtp.gmail.com`, `MAIL_PORT=587`, `MAIL_USE_TLS=1`, `MAIL_USERNAME` і `MAIL_PASSWORD` (для Gmail потрібен «пароль застосунку»).

## Модуль `email.py`

```python
def send_email(subject, sender, recipients, text_body, html_body):
    msg = Message(subject, sender=sender, recipients=recipients)
    msg.body = text_body      # текстова версія
    msg.html = html_body      # HTML-версія
    Thread(target=send_async_email, args=(app, msg)).start()
```

- Лист має **дві версії**: текстову й HTML. Поштовий клієнт сам вибирає, яку показати. Обидві рендеряться з шаблонів у `templates/email/`.
- **Відправка у фоновому потоці.** Підключення до SMTP може тривати секунди (на цьому комп'ютері понад 1,5 с). Якби відправка йшла прямо в обробнику запиту, користувач чекав би. Тому `Thread(...).start()` запускає відправку паралельно, а відповідь браузеру віддається одразу.

```python
def send_async_email(app, msg):
    with app.app_context():
        mail.send(msg)
```

Новий потік **не має контексту застосунку**: Flask зберігає контекст окремо для кожного потоку. А Flask-Mail читає `current_app.config`. Тому всередині потоку контекст створюється вручну через `with app.app_context():`.

## Токени скидання пароля (JWT)

Посилання в листі має:
- містити інформацію, **для якого** користувача воно;
- бути **неможливим для підробки**;
- мати **строк дії**.

Для цього використовується **JWT** (JSON Web Token):

```python
def get_reset_password_token(self, expires_in=600):
    return jwt.encode({'reset_password': self.id, 'exp': time() + expires_in},
                      app.config['SECRET_KEY'], algorithm='HS256')
```

JWT складається з трьох частин через крапку: `заголовок.дані.підпис`, кожна закодована в base64. Дані тут такі: `{"reset_password": 1, "exp": 1795802248}`.
- Дані **не зашифровані**, їх може прочитати будь-хто. Але **підпис** (HMAC-SHA256 із `SECRET_KEY`) гарантує, що їх ніхто не змінював. Якщо змінити id в токені, підпис перестане збігатися.
- `exp` — час закінчення дії, 10 хвилин. Бібліотека PyJWT перевіряє його сама.

```python
@staticmethod
def verify_reset_password_token(token):
    try:
        id = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])['reset_password']
    except Exception:
        return None
    return db.session.get(User, id)
```

Якщо токен підроблений, прострочений або пошкоджений, `jwt.decode` кидає виняток, і повертається `None`.

## Маршрути

1. **`/reset_password_request`** — форма з email. Якщо такий користувач є, йому відправляється лист.
   - Повідомлення «Check your email...» показується **завжди**, навіть якщо email не знайдено. Інакше через цю форму можна було б перевіряти, хто зареєстрований на сайті.
2. **`/reset_password/<token>`** — сюди веде посилання з листа. Токен перевіряється. Якщо він валідний, показується форма нового пароля, потім `set_password` → `commit` → редірект на логін.

У листі посилання будується через `url_for('reset_password', token=token, _external=True)`. `_external=True` дає **повний** URL з доменом (`http://localhost:5000/reset_password/...`), бо в листі відносне посилання не спрацює.

## Як я це перевірив

Автоматичний тест підняв `aiosmtpd`, відправив запит на скидання, дочекався листа, витягнув з нього токен, змінив пароль і успішно залогінився з новим паролем.
