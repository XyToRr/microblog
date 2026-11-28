# Розділ 3. Веб-форми

## Конфігурація: `config.py`

```python
class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'you-will-never-guess'
```

Налаштування зібрано в одному класі. `app.config.from_object(Config)` (у `app/__init__.py`) копіює всі атрибути класу, написані ВЕЛИКИМИ літерами, у словник `app.config`.

Патерн `os.environ.get('X') or 'запасне значення'` означає: у продакшні значення береться зі змінної середовища, а для розробки є значення за замовчуванням.

**`SECRET_KEY`** — найважливіше налаштування. Ним Flask підписує cookie-сесію, Flask-WTF — CSRF-токени, а ми в розділі 10 — JWT-токени. Хто знає ключ, може підробити сесію і увійти як будь-хто, тож у продакшні він має бути довгим, випадковим і секретним.
(PyJWT навіть попереджає, що `you-will-never-guess` коротший за рекомендовані 32 байти.)

## Flask-WTF: форма як клас

```python
class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')
```

- Кожне поле — об'єкт певного типу. Тип визначає, який HTML вийде: `StringField` дає `<input type="text">`, `PasswordField` дає `<input type="password">`, `BooleanField` дає чекбокс, `TextAreaField` дає `<textarea>`.
- Перший аргумент — підпис (`<label>`).
- `validators` — список перевірок. `DataRequired()` означає, що поле не може бути порожнім.

## CSRF-захист

**CSRF** (Cross-Site Request Forgery) — це атака, коли чужий сайт змушує твій браузер відправити форму на наш сайт від твого імені. Cookie браузер підставить сам, і без захисту сервер не відрізнить таку форму від справжньої.

Flask-WTF захищає так: у кожну форму вставляється приховане поле `csrf_token`, підписане `SECRET_KEY` і прив'язане до сесії. Чужий сайт не може прочитати цей токен, тому не може його підробити. У шаблоні токен вставляє `{{ form.hidden_tag() }}`.

## Обробка форми у view-функції

```python
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        ...                                   # дані валідні → обробляємо
        return redirect(url_for('index'))
    return render_template('login.html', title='Sign In', form=form)
```

- `methods=['GET', 'POST']`: за замовчуванням маршрут приймає лише GET. Форма надсилається POST-ом, тому дозволяємо обидва методи.
- `form = LoginForm()`: Flask-WTF сам заповнює поля з `request.form`, якщо запит POST.
- `form.validate_on_submit()`:
  - на GET-запит повертає `False`, і ми просто показуємо порожню форму;
  - на POST запускає всі валідатори і перевіряє CSRF; повертає `True`, тільки якщо все пройшло.
  - Якщо валідація не пройшла, ми знову рендеримо шаблон, але тепер у `field.errors` лежать повідомлення про помилки, і шаблон їх покаже.

## `flash()` — одноразові повідомлення

```python
flash('Invalid username or password')
```

Повідомлення кладеться в сесію і показується **на наступній** сторінці. У `base.html` його дістає `get_flashed_messages()`, і після цього воно видаляється. Тому flash спокійно переживає редірект.

## `redirect()` і `url_for()`

- `redirect(url)` повертає відповідь `302 Found` із заголовком `Location`. Браузер сам переходить за адресою.
- `url_for('index')` будує URL за **ім'ям функції**, а не за шляхом. Якщо колись змінити `@app.route('/index')` на `/home`, усі посилання оновляться самі. Аргументи підставляються в шлях (`url_for('user', username='bob')` дає `/user/bob`) або йдуть у query-string (`url_for('index', page=2)` дає `/index?page=2`).

## Рендер форми в шаблоні

У розділі 3 поля рендерились вручну: `{{ form.username.label }} {{ form.username(size=32) }}`. Пізніше, у розділі 11, це замінив макрос `wtf.quick_form(form)`, який робить те саме для всіх полів автоматично й зі стилями Bootstrap.
