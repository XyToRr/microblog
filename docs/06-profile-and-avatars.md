# Розділ 6. Сторінка профілю та аватарки

## Динамічні маршрути

```python
@app.route('/user/<username>')
@login_required
def user(username):
    user = db.first_or_404(sa.select(User).where(User.username == username))
```

- `<username>` — **змінна частина URL**. Flask витягує її і передає у функцію як аргумент. `/user/bob` дає `username='bob'`.
- `<int:post_id>` (використано в лайках) додатково перетворює значення на `int`. Якщо там не число, буде 404.
- `db.first_or_404(query)` виконує запит і повертає перший результат. Якщо нічого немає, автоматично віддається **404 Not Found**, і писати `if user is None: abort(404)` не треба.

## Аватарки через Gravatar

```python
def avatar(self, size):
    digest = md5(self.email.lower().encode('utf-8')).hexdigest()
    return f'https://www.gravatar.com/avatar/{digest}?d=identicon&s={size}'
```

Gravatar — сервіс, де люди прив'язують аватарку до email. Картинку можна отримати за MD5-хешем email:
- `lower()` — Gravatar вимагає email у нижньому регістрі;
- `d=identicon` — якщо в людини немає аватарки, генерується геометричний візерунок, унікальний для хешу (саме такі «пікселі» видно в застосунку);
- `s=128` — розмір у пікселях.

Аватарки ніде не зберігаються в нас. Це просто URL, а картинку браузер вантажить напряму з Gravatar.

## Підшаблон `_post.html`

Пост показується на головній, у профілі, в Explore і на сторінці лайків. Тому його HTML винесено в `_post.html` і вставляється через `{% include %}`, щоб зміна в одному місці працювала скрізь. Це особливо знадобилось для кнопки лайку.

## `last_seen` і `about_me`

До моделі додано дві колонки (міграція `new fields in user model`):

```python
about_me: so.Mapped[Optional[str]] = so.mapped_column(sa.String(140))
last_seen: so.Mapped[Optional[datetime]] = so.mapped_column(default=lambda: datetime.now(timezone.utc))
```

### `@app.before_request`

```python
@app.before_request
def before_request():
    if current_user.is_authenticated:
        current_user.last_seen = datetime.now(timezone.utc)
        db.session.commit()
```

Функція з декоратором `before_request` виконується **перед кожною view-функцією**. Так «був у мережі» оновлюється при будь-якій дії, і не треба дописувати цей рядок у кожен маршрут.

Чому немає `db.session.add(current_user)`: `current_user` завантажено через `db.session.get(...)` у `user_loader`, тож об'єкт уже в сесії. SQLAlchemy відстежує зміни його атрибутів, і `commit()` їх збереже.

## Редагування профілю

```python
form = EditProfileForm(current_user.username)
if form.validate_on_submit():
    current_user.username = form.username.data
    current_user.about_me = form.about_me.data
    db.session.commit()
    ...
elif request.method == 'GET':
    form.username.data = current_user.username
    form.about_me.data = current_user.about_me
```

- На **GET** форма заповнюється поточними значеннями, щоб користувач бачив, що редагує.
- На **POST** з помилками заповнювати не треба, бо там уже лежить те, що ввів користувач, разом з помилками.
- `EditProfileForm` приймає `original_username` (це виправлення з розділу 7). Якщо ім'я не змінилось, перевірка на унікальність пропускається, бо інакше система «знайшла» б самого користувача й видала помилку.

## Сторінка `user.html`

Показує велику аватарку, ім'я, «about me», час останнього візиту, кількість підписників, кнопку Edit / Follow / Unfollow і пости. Кнопки підписки з'явились у розділі 8, а вкладки «Posts / Liked» і лічильник отриманих лайків — у нашому функціоналі.
