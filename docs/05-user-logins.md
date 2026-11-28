# Розділ 5. Логін користувачів

## Хешування паролів

Паролі **ніколи** не зберігаються у відкритому вигляді. Якщо базу вкрадуть, зловмисник не повинен дізнатися паролі, бо люди використовують ті самі паролі на інших сайтах.

```python
from werkzeug.security import generate_password_hash, check_password_hash

def set_password(self, password):
    self.password_hash = generate_password_hash(password)

def check_password(self, password):
    return check_password_hash(self.password_hash, password)
```

- `generate_password_hash('cat')` повертає рядок на кшталт `scrypt:32768:8:1$<сіль>$<хеш>`. У ньому записані алгоритм, параметри, випадкова **сіль** і сам хеш.
- Через сіль один і той самий пароль щоразу дає **різний** хеш. Тому не можна заздалегідь порахувати таблицю «хеш → пароль» (rainbow tables).
- Хеш односторонній: розшифрувати його неможливо. `check_password_hash` бере сіль із рядка, хешує введений пароль і порівнює результати.

## Flask-Login

```python
login = LoginManager(app)
login.login_view = 'login'
```

Flask-Login пам'ятає, хто залогінений, між запитами. HTTP «без пам'яті», тому id користувача зберігається в **cookie-сесії**, підписаній `SECRET_KEY`.

### Що потрібно від моделі User

Flask-Login очікує в моделі `is_authenticated`, `is_active`, `is_anonymous` і `get_id()`. Усе це додає **mixin**:

```python
class User(UserMixin, db.Model):
```

### `user_loader`

```python
@login.user_loader
def load_user(id):
    return db.session.get(User, int(id))
```

У сесії лежить лише id, і то рядком. На кожен запит Flask-Login викликає цю функцію, щоб перетворити id на об'єкт `User`. Результат стає доступним як `current_user`.

### Вхід і вихід

```python
login_user(user, remember=form.remember_me.data)
logout_user()
```

- `login_user` записує id в сесію. З `remember=True` додатково ставиться довгоживуча cookie `remember_token`, тож сесія переживе закриття браузера.
- `current_user` доступний і в коді, і в шаблонах. Для незалогіненого це спеціальний `AnonymousUserMixin`, у якого `is_anonymous == True`. У навбарі (`base.html`) за цим вирішується, що показати: «Login» чи «Profile / Logout».

### `@login_required` і `?next=`

```python
@app.route('/index')
@login_required
def index(): ...
```

Якщо незалогінений користувач відкриває `/index`, Flask-Login перекидає його на `login_view` і додає `?next=/index`. Після успішного входу ми відправляємо його туди, куди він ішов:

```python
next_page = request.args.get('next')
if not is_safe_next(next_page):
    next_page = url_for('index')
return redirect(next_page)
```

**Чому `next` перевіряється.** Без перевірки зловмисник може дати посилання `.../login?next=https://evil.com`. Користувач бачить знайомий сайт, логіниться і потрапляє на фішинговий сайт. Це вразливість **open redirect**. `is_safe_next()` дозволяє тільки відносні шляхи (`/щось`) і відкидає `//evil.com` та `/\evil.com`, які браузер сприйняв би як інший домен.

## Реєстрація

`RegistrationForm` має два «кастомні» валідатори:

```python
def validate_username(self, username):
    user = db.session.scalar(sa.select(User).where(User.username == username.data))
    if user is not None:
        raise ValidationError('Please use a different username.')
```

WTForms автоматично викликає метод `validate_<ім'я_поля>` як додатковий валідатор цього поля. `ValidationError` стає повідомленням під полем.

Інші валідатори: `Email()` перевіряє формат email (потрібен пакет `email-validator`), `EqualTo('password')` перевіряє, що повтор пароля збігається.

Сама реєстрація: створити `User` → `set_password` → `add` → `commit` → flash → редірект на логін.
