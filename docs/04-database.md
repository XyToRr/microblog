# Розділ 4. База даних

## Інструменти

- **SQLite** — база в одному файлі (`app.db`), окремий сервер не потрібен. Для розробки цього вистачає.
- **SQLAlchemy** — **ORM** (Object-Relational Mapper). Таблиці описуються як Python-класи, рядки таблиць стають об'єктами, а SQL генерується автоматично. Використовується **SQLAlchemy 2.0** зі стилем `sa.select(...)`.
- **Flask-SQLAlchemy** — інтеграція з Flask: бере URL бази з `app.config['SQLALCHEMY_DATABASE_URI']`, дає `db.session` на кожен запит і хелпери `db.paginate`, `db.first_or_404`, `db.get_or_404`.
- **Flask-Migrate** (обгортка над **Alembic**) — міграції.

```python
db = SQLAlchemy(app)
migrate = Migrate(app, db)
```

## Моделі

```python
class User(db.Model):
    id: so.Mapped[int] = so.mapped_column(primary_key=True)
    username: so.Mapped[str] = so.mapped_column(sa.String(64), index=True, unique=True)
    email: so.Mapped[str] = so.mapped_column(sa.String(120), index=True, unique=True)
    password_hash: so.Mapped[Optional[str]] = so.mapped_column(sa.String(256))
```

Як це читати:
- `db.Model` — базовий клас. Таблиця буде називатися `user`: це ім'я класу малими літерами.
- `so.Mapped[int]` — **анотація типу**, з неї SQLAlchemy розуміє тип колонки. `Optional[...]` означає, що колонка може бути `NULL`. Без `Optional` вона буде `NOT NULL`.
- `so.mapped_column(...)` задає додаткові параметри:
  - `primary_key=True` — первинний ключ (автоінкремент);
  - `sa.String(64)` — `VARCHAR(64)`;
  - `index=True` — індекс, щоб пошук за цією колонкою був швидким (ми шукаємо користувача за username і email);
  - `unique=True` — два користувачі не можуть мати однаковий username.
- `__repr__` визначає, як об'єкт виглядає при виводі: `<User alice>`.

```python
class Post(db.Model):
    id: so.Mapped[int] = so.mapped_column(primary_key=True)
    body: so.Mapped[str] = so.mapped_column(sa.String(140))
    timestamp: so.Mapped[datetime] = so.mapped_column(
        index=True, default=lambda: datetime.now(timezone.utc))
    user_id: so.Mapped[int] = so.mapped_column(sa.ForeignKey(User.id), index=True)
    author: so.Mapped[User] = so.relationship(back_populates='posts')
```

- `default=lambda: ...` — значення за замовчуванням. Тут саме **функція**, а не `datetime.now()`: функцію SQLAlchemy викликає при кожній вставці. Якби написати `default=datetime.now(...)`, час обчислився б один раз при імпорті модуля, і всі пости мали б однаковий час.
- `sa.ForeignKey(User.id)` — **зовнішній ключ**: `post.user_id` посилається на `user.id`.

## Зв'язки (relationships)

```python
# у User
posts: so.WriteOnlyMapped['Post'] = so.relationship(back_populates='author')
# у Post
author: so.Mapped[User] = so.relationship(back_populates='posts')
```

`relationship` — це не колонка в таблиці, а «міст» на рівні Python:
- `post.author` повертає об'єкт `User`. SQLAlchemy сам робить запит за `user_id`.
- `user.posts` дає всі пости користувача.
- `back_populates` зв'язує обидві сторони: якщо встановити `post.author = u`, то пост з'явиться і в `u.posts`.
- `'Post'` у лапках, бо клас `Post` ще не визначений на момент, коли описується `User`.

**`WriteOnlyMapped`** означає, що `user.posts` не завантажує всі пости одразу (їх може бути тисячі). Натомість маємо:
- `user.posts.select()` — запит, який можна доповнити `.where()`, `.order_by()` і пагінувати;
- `user.posts.add(post)` і `user.posts.remove(post)`.

## Міграції

**Проблема:** `db.create_all()` створює таблиці, але не вміє їх **змінювати**. Коли в модель додається колонка, а в базі вже є дані, видаляти базу не можна.

**Рішення** — Alembic. Кожна зміна схеми записується як окремий Python-скрипт із функціями `upgrade()` (застосувати) і `downgrade()` (відкотити).

```powershell
flask db init                         # один раз: створює папку migrations/
flask db migrate -m "users table"     # порівнює моделі з БД і ГЕНЕРУЄ скрипт міграції
flask db upgrade                      # ЗАСТОСОВУЄ скрипти до БД
flask db downgrade                    # відкочує останню міграцію
```

Як Alembic знає, які міграції вже застосовано: у базі є службова таблиця `alembic_version` з id останньої міграції, а кожен скрипт містить `down_revision`, тобто посилання на попередній. Разом вони утворюють ланцюжок.

У проєкті міграції створювались **по кроках, як у туторіалі**, тому `migrations/versions/` містить справжню історію:

| Міграція | Розділ | Що робить |
|---|---|---|
| `users table` | 4 | таблиця `user` + індекси |
| `posts table` | 4 | таблиця `post` + FK + індекси |
| `new fields in user model` | 6 | колонки `about_me`, `last_seen` |
| `followers` | 8 | таблиця `followers` |
| `post likes` | ★ | таблиця `post_likes` (лайки) |

Ці файли можна відкрити й побачити, який SQL-еквівалент згенерувався (`op.create_table`, `op.add_column`, ...).

## Робота з БД (сесія)

```python
u = User(username='susan', email='susan@example.com')
db.session.add(u)        # «запланувати» вставку
db.session.commit()      # реально записати в БД (транзакція)
db.session.rollback()    # скасувати незакомічені зміни
```

**Сесія** — це «чернетка» змін. Нічого не записується в базу до `commit()`. Якщо щось пішло не так, `rollback()` відкидає всі зміни разом. Це атомарність: або все, або нічого.

Запити в стилі SQLAlchemy 2.0:

```python
query = sa.select(User).where(User.username == 'susan')
db.session.scalar(query)          # один об'єкт або None
db.session.scalars(query).all()   # список об'єктів
db.session.get(User, 1)           # за первинним ключем
```

`sa.select(...)` нічого не виконує, а лише **будує** запит. Виконання відбувається в `db.session.scalar(s)`. Через це запити можна передавати між функціями й доповнювати. На цьому побудовані стрічка (розділ 8) і пагінація (розділ 9).

## `flask shell`

```python
@app.shell_context_processor
def make_shell_context():
    return {'sa': sa, 'so': so, 'db': db, 'User': User, 'Post': Post}
```

`flask shell` запускає Python-консоль уже всередині **контексту застосунку**, тож одразу можна працювати з БД. Функція вище додає в консоль імена, щоб не імпортувати їх щоразу:

```
>>> db.session.scalars(sa.select(User)).all()
[<User alice>, <User bob>]
```
