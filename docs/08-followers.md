# Розділ 8. Підписники (followers)

Це найскладніший розділ з погляду бази даних. Його логіку повністю повторюють лайки, тому варто розібратися як слід.

## Типи зв'язків

- **Один-до-багатьох:** один користувач має багато постів. Реалізується зовнішнім ключем `post.user_id` (розділ 4).
- **Багато-до-багатьох:** користувач може бути підписаний на багатьох, і на нього можуть підписатись багато. Одним зовнішнім ключем це не зробити, потрібна **таблиця-зв'язка** (association table).

Тут ще й особливий випадок: обидві сторони зв'язку — це та сама таблиця `user`. Це **self-referential** зв'язок.

## Таблиця `followers`

```python
followers = sa.Table(
    'followers', db.metadata,
    sa.Column('follower_id', sa.Integer, sa.ForeignKey('user.id'), primary_key=True),
    sa.Column('followed_id', sa.Integer, sa.ForeignKey('user.id'), primary_key=True)
)
```

- Кожен рядок означає «`follower_id` підписаний на `followed_id`».
- Це `sa.Table`, а не клас-модель: крім двох ключів, тут немає даних, з якими треба працювати як з об'єктами.
- **Складений первинний ключ** з двох колонок: пара (хто, на кого) унікальна, тож двічі підписатися неможливо навіть на рівні БД.

Приклад вмісту:

| follower_id | followed_id | значення |
|---|---|---|
| 1 (john) | 2 (susan) | john → susan |
| 1 (john) | 4 (david) | john → david |
| 2 (susan) | 3 (mary) | susan → mary |

## Два relationship над однією таблицею

```python
following: so.WriteOnlyMapped['User'] = so.relationship(
    secondary=followers,
    primaryjoin=(followers.c.follower_id == id),
    secondaryjoin=(followers.c.followed_id == id),
    back_populates='followers')

followers: so.WriteOnlyMapped['User'] = so.relationship(
    secondary=followers,
    primaryjoin=(followers.c.followed_id == id),
    secondaryjoin=(followers.c.follower_id == id),
    back_populates='following')
```

- `secondary=followers` — зв'язок іде **через** таблицю-зв'язку.
- Обидва ключі ведуть на `user.id`, і SQLAlchemy не може сам вгадати, який з них «мій», а який «чужий». Тому обидва join-и вказано явно:
  - **`primaryjoin`** — як «я» (лівий бік) з'єднуюсь із таблицею-зв'язкою;
  - **`secondaryjoin`** — як таблиця-зв'язка з'єднується з «іншими» (правий бік).
- `following`: я — це `follower_id`, а ті, на кого я підписаний, — `followed_id`.
- `followers`: те саме дзеркально.
- `followers.c.follower_id`: `.c` означає columns, тобто доступ до колонок таблиці.

> Цікава деталь: атрибут класу теж називається `followers`, як і змінна-таблиця. Код усе одно працює, бо праву частину `= so.relationship(secondary=followers, ...)` Python обчислює **до** присвоєння атрибута. На той момент `followers` ще означає модульну змінну-таблицю.

## Методи моделі

```python
def follow(self, user):
    if not self.is_following(user):
        self.following.add(user)       # INSERT INTO followers ...

def unfollow(self, user):
    if self.is_following(user):
        self.following.remove(user)    # DELETE FROM followers ...

def is_following(self, user):
    query = self.following.select().where(User.id == user.id)
    return db.session.scalar(query) is not None
```

Логіка зібрана в **моделі**, а не у view-функціях. Так її легше тестувати і перевикористовувати: шаблон викликає `current_user.is_following(user)`, а маршрут викликає `current_user.follow(user)`.

### Підрахунок

```python
def followers_count(self):
    query = sa.select(sa.func.count()).select_from(self.followers.select().subquery())
    return db.session.scalar(query)
```

`SELECT count(*) FROM (SELECT ... підписники ...)`. Рахує база, і об'єкти в Python не завантажуються.

## Стрічка: `following_posts()`

Треба отримати пости тих, на кого я підписаний, **плюс** мої власні, від нових до старих.

```python
def following_posts(self):
    Author = so.aliased(User)
    Follower = so.aliased(User)
    return (
        sa.select(Post)
        .join(Post.author.of_type(Author))                        # 1
        .join(Author.followers.of_type(Follower), isouter=True)   # 2
        .where(sa.or_(Follower.id == self.id, Author.id == self.id))  # 3
        .group_by(Post)                                           # 4
        .order_by(Post.timestamp.desc())                          # 5
    )
```

Розбір по кроках:
1. До кожного поста приєднуємо його автора. Таблиця `user` бере участь у запиті двічі, тому їй даються **псевдоніми** (`aliased`): `Author` і `Follower`.
2. До автора приєднуємо всіх його підписників. Після цього кожен пост повторюється стільки разів, скільки підписників у автора: рядок «пост X / автор A / підписник F».
   - `isouter=True` — це **LEFT OUTER JOIN**. Без нього пости авторів, на яких **ніхто** не підписаний, зникли б повністю, разом з моїми власними, якщо на мене ніхто не підписаний.
3. Залишаємо рядки, де підписник — це я (пост людини, на яку я підписаний) **або** автор — це я (мій власний пост).
4. `group_by(Post)` прибирає дублікати, які могли з'явитися на кроці 2.
5. Новіші пости вгорі.

Метод повертає **запит**, а не список, тож далі його можна передати в `db.paginate()` (розділ 9).

## Маршрути follow / unfollow і `EmptyForm`

```python
@app.route('/follow/<username>', methods=['POST'])
@login_required
def follow(username):
    form = EmptyForm()
    if form.validate_on_submit():
        ...
        current_user.follow(user)
        db.session.commit()
```

**Чому POST, а не просто посилання (GET).** Дії, які **змінюють дані**, не можна робити через GET:
- браузери, пошуковики й «прискорювачі» можуть самі переходити за посиланнями;
- GET-запит легко підробити (`<img src="/follow/hacker">` на чужому сайті).

Тому кнопка Follow — це маленька форма з методом POST. `EmptyForm` містить лише кнопку і приховане поле **CSRF-токена**. `validate_on_submit()` перевіряє токен, тож підробити запит з чужого сайту не вийде.

Той самий підхід повністю перевикористано для лайків.

## Юніт-тести (`tests.py`)

```python
os.environ['DATABASE_URL'] = 'sqlite://'
```

Цей рядок стоїть **до** імпорту `app`, бо `Config` читає змінну в момент імпорту. `sqlite://` без шляху означає базу **в пам'яті**: швидку, щоразу нову, і справжню `app.db` вона не зачіпає.

- `setUp()` перед кожним тестом створює контекст застосунку і таблиці (`db.create_all()`).
- `tearDown()` після кожного тесту все видаляє, тож тести не впливають один на одного.
- Тести: хешування пароля, URL аватарки, follow/unfollow з лічильниками, і найцікавіший `test_follow_posts`. У ньому четверо користувачів підписуються один на одного за схемою, і перевіряється, що кожен бачить у стрічці рівно потрібні пости в правильному порядку.

Запуск:

```powershell
python tests.py
```

Очікуваний результат: `Ran 4 tests ... OK`.
