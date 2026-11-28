# ★ Власний функціонал: лайки постів

## Що вміє

- Під кожним постом (головна, Explore, профіль, сторінка лайків) є кнопка-сердечко: ♡ означає «не лайкнуто», червоне ♥ — «лайкнуто», поруч лічильник.
- Клік ставить або знімає лайк. Після цього сторінка повертається **на те саме місце**: та сама сторінка пагінації, прокрутка до того самого поста.
- Клік по лічильнику («3 likes») відкриває сторінку **«хто лайкнув»** зі списком користувачів (аватарка, ім'я, посилання на профіль), з пагінацією по 10 людей.
- У профілі є вкладки **Posts / ♥ Liked**. Liked — це пости, які користувач лайкнув, від найсвіжішого лайку, з пагінацією.
- У профілі також показано **скільки лайків отримали** всі пости користувача («♥ 4 likes received»).
- Двічі лайкнути той самий пост неможливо: це захищено і в коді, і в базі.

## Ключова ідея

Лайк — це той самий зв'язок **«багато-до-багатьох»**, що й підписки з розділу 8: один користувач лайкає багато постів, один пост лайкають багато користувачів. Тому реалізація повторює `followers` майже рядок у рядок. Різниця в тому, що зв'язуються **дві різні** таблиці (`user` і `post`), а не таблиця сама з собою, тому все навіть простіше.

| Підписки (розділ 8) | Лайки |
|---|---|
| таблиця `followers` | таблиця `post_likes` |
| `User.following` / `User.followers` | `User.liked_posts` / `Post.likers` |
| `follow()` / `unfollow()` / `is_following()` | `like()` / `unlike()` / `has_liked()` |
| `followers_count()` | `Post.likes_count()` |
| `following_posts()` | `User.liked_posts_query()` |
| маршрути `/follow/<username>`, `/unfollow/<username>` (POST + EmptyForm) | `/like/<post_id>`, `/unlike/<post_id>` (POST + EmptyForm) |

## 1. База даних (`models.py` + міграція)

```python
post_likes = sa.Table(
    'post_likes', db.metadata,
    sa.Column('user_id', sa.Integer, sa.ForeignKey('user.id'), primary_key=True),
    sa.Column('post_id', sa.Integer, sa.ForeignKey('post.id'), primary_key=True),
    sa.Column('timestamp', sa.DateTime, index=True,
              default=lambda: datetime.now(timezone.utc))
)
```

- Кожен рядок означає «користувач `user_id` лайкнув пост `post_id`».
- **Складений первинний ключ** `(user_id, post_id)`: база фізично не дасть вставити той самий лайк двічі. Це «друга лінія захисту» на випадок, якщо, скажімо, два запити прийдуть одночасно.
- **`timestamp`** — відмінність від `followers`. Він потрібен, щоб сортувати вкладку «Liked» і список «хто лайкнув» від свіжіших до старіших. `default=` спрацьовує навіть тоді, коли рядок вставляє сам SQLAlchemy через relationship (`liked_posts.add(...)`): колонки, яких немає в INSERT, Core заповнює значеннями за замовчуванням.
- Індекс на `timestamp`, бо за ним сортуємо.

Міграцію згенеровано командою:

```powershell
flask db migrate -m "post likes"
flask db upgrade
```

Alembic сам побачив нову таблицю й індекс (`Detected added table 'post_likes'`). Файл лежить у `migrations/versions/..._post_likes.py`.

### Зв'язки

```python
# User
liked_posts: so.WriteOnlyMapped['Post'] = so.relationship(
    secondary=post_likes, back_populates='likers')
# Post
likers: so.WriteOnlyMapped[User] = so.relationship(
    secondary=post_likes, back_populates='liked_posts')
```

На відміну від followers, тут **не треба** `primaryjoin`/`secondaryjoin`. У `post_likes` один ключ веде на `user`, другий на `post`, тож SQLAlchemy однозначно розуміє, як з'єднувати.

`WriteOnlyMapped` використано з тієї ж причини, що й у розділі 8: у популярного поста можуть бути тисячі лайків, і вантажити їх усі в пам'ять не можна. Тому маємо запити (`.select()`) і `.add()` / `.remove()`.

### Методи

```python
def like(self, post):
    if not self.has_liked(post):
        self.liked_posts.add(post)          # INSERT INTO post_likes (user_id, post_id, timestamp)

def unlike(self, post):
    if self.has_liked(post):
        self.liked_posts.remove(post)       # DELETE FROM post_likes WHERE ...

def has_liked(self, post):
    query = self.liked_posts.select().where(Post.id == post.id)
    return db.session.scalar(query) is not None
```

Перевірка `if not self.has_liked(post)` — «перша лінія захисту». Повторний клік (наприклад, двічі натиснута кнопка або відкрита стара вкладка) нічого не ламає і не кидає помилку БД.

```python
def liked_posts_query(self):
    return (
        sa.select(Post)
        .join(post_likes, post_likes.c.post_id == Post.id)
        .where(post_likes.c.user_id == self.id)
        .order_by(post_likes.c.timestamp.desc())
    )
```

Еквівалентний SQL: `SELECT post.* FROM post JOIN post_likes ON post_likes.post_id = post.id WHERE post_likes.user_id = :me ORDER BY post_likes.timestamp DESC`. Метод повертає **запит**, щоб маршрут передав його в `db.paginate` (як `following_posts()` у розділі 9).

```python
def likes_received_count(self):
    query = (sa.select(sa.func.count())
             .select_from(post_likes)
             .join(Post, Post.id == post_likes.c.post_id)
             .where(Post.user_id == self.id))
    return db.session.scalar(query)
```

Рахує всі лайки на всіх постах користувача одним запитом `COUNT(*)`.

```python
# Post
def likes_count(self):
    query = sa.select(sa.func.count()).select_from(self.likers.select().subquery())
    return db.session.scalar(query)

def likers_query(self):
    return self.likers.select().order_by(post_likes.c.timestamp.desc())
```

`likes_count` побудований так само, як `followers_count`. `likers_query` — запит «хто лайкнув», від найсвіжішого.

## 2. Маршрути (`routes.py`)

### Поставити / зняти лайк

```python
@app.route('/like/<int:post_id>', methods=['POST'])
@login_required
def like(post_id):
    form = EmptyForm()
    if not form.validate_on_submit():
        return redirect(url_for('index'))
    post = db.get_or_404(Post, post_id)
    current_user.like(post)
    db.session.commit()
    return _redirect_back_to_post(post)
```

Що тут відбувається:
1. `<int:post_id>` — Flask сам перевіряє, що це число. `/like/abc` дасть 404.
2. `methods=['POST']` — лайк змінює дані, тому тільки POST. GET-запит на `/like/1` дасть **405 Method Not Allowed**.
3. `@login_required` — анонім не може лайкати.
4. `EmptyForm().validate_on_submit()` — **перевірка CSRF-токена**. Без цього чужий сайт міг би непомітно змусити браузер «лайкнути» щось від твого імені.
5. `db.get_or_404(Post, post_id)` — якщо поста немає, віддається 404.
6. `like()` → `commit()`.
7. Редірект назад (патерн Post/Redirect/Get, розділ 9).

`unlike` написаний так само.

### Повернення «туди, звідки прийшов»

```python
def _redirect_back_to_post(post):
    next_page = request.args.get('next')
    if not is_safe_next(next_page):
        next_page = url_for('index')
    return redirect(f'{next_page}#post-{post.id}')
```

- Користувач може лайкнути пост на головній, в Explore, у профілі або на сторінці лайків, і після кліку має опинитися там само. Тому кожна форма лайку передає поточну адресу: `url_for('like', post_id=post.id, next=request.full_path)`. `request.full_path` — це шлях разом з query-string, наприклад `/explore?page=2`, тож зберігається і сторінка пагінації.
- `#post-5` — **якір**. У `_post.html` кожен пост має `id="post-{{ post.id }}"`, і браузер сам прокручує сторінку до цього елемента. Так після кліку на пост унизу сторінки не доводиться гортати назад.
- `is_safe_next()` — та сама перевірка, що й у логіні (розділ 5): редірект лише на наш сайт, захист від open redirect. Перевірено: `?next=https://evil.com` веде на `/index`.

Чому `next`, а не `request.referrer`: заголовок Referer браузер може не надіслати (налаштування приватності), а `next` ми контролюємо самі.

### Сторінка «хто лайкнув»

```python
@app.route('/post/<int:post_id>/likes')
@login_required
def post_likes(post_id):
    post = db.get_or_404(Post, post_id)
    page = request.args.get('page', 1, type=int)
    likers = db.paginate(post.likers_query(), page=page,
                         per_page=app.config['LIKERS_PER_PAGE'], error_out=False)
    ...
    return render_template('post_likes.html', post=post, likers=likers.items,
                           total=likers.total, ...)
```

Пагінація з розділу 9, але по користувачах. `LIKERS_PER_PAGE = 10` винесено в `config.py`. `likers.total` — загальна кількість для заголовка «Liked by 3 users».

### Вкладка «Liked» у профілі

```python
@app.route('/user/<username>/likes')
@login_required
def user_likes(username):
    user = db.first_or_404(...)
    posts = db.paginate(user.liked_posts_query(), ...)
    return render_template('user.html', ..., tab='likes')
```

Шаблон `user.html` **перевикористовується** (як `index.html` для Explore). Змінна `tab` ('posts' або 'likes') визначає, яка вкладка активна і який текст показати, якщо список порожній. Маршрут `user()` передає `tab='posts'`.

### Чому `like_form=EmptyForm()` у кожному маршруті

Шаблону `_post.html` потрібна форма для `{{ like_form.hidden_tag() }}`, тобто для CSRF-токена. Тому кожен маршрут, що показує пости (`index`, `explore`, `user`, `user_likes`, `post_likes`), передає `like_form=EmptyForm()`. Один об'єкт форми можна рендерити в циклі скільки завгодно разів: токен для всіх постів однаковий, бо прив'язаний до сесії, а не до поста.

## 3. Шаблони

### `_post.html`

```jinja
{% set likes = post.likes_count() %}
{% if current_user.is_authenticated %}
  {% if current_user.has_liked(post) %}
    <form action="{{ url_for('unlike', post_id=post.id, next=request.full_path) }}" method="post">
      {{ like_form.hidden_tag() }}
      <button type="submit" class="like-btn liked">&#9829;</button>   {# ♥ червоне #}
    </form>
  {% else %}
    <form action="{{ url_for('like', ...) }}" method="post">
      {{ like_form.hidden_tag() }}
      <button type="submit" class="like-btn">&#9825;</button>          {# ♡ #}
    </form>
  {% endif %}
{% endif %}
<a href="{{ url_for('post_likes', post_id=post.id) }}">{{ likes }} likes</a>
```

- Залежно від `has_liked` показується одна з двох форм: «зняти» або «поставити».
- `{% set likes = ... %}` — лічильник рахується один раз, а не двічі (для числа й для слова like/likes).
- `like`/`likes` — правильне однина/множина.
- Якщо лайків 0, показується просто сірий текст без посилання, бо сторінка «хто лайкнув» була б порожньою.
- Стилі сердечка (`.like-btn`, `.liked`) — кілька рядків CSS у `<style>` в `base.html`: кнопка без рамки, червона, коли лайкнуто, трохи збільшується при наведенні.

### `user.html`

Додано рядок `♥ N likes received` і вкладки Bootstrap `nav nav-tabs`. `{% for ... %}{% else %}...{% endfor %}` — у Jinja2 гілка `else` у циклі спрацьовує, якщо список порожній: «No liked posts yet.».

### `post_likes.html`

Зверху показано сам пост (той самий `_post.html`, тож лайкнути можна й звідси), нижче список `list-group` з аватарками. Біля поточного користувача стоїть бейдж «you». Знизу пагінація з підписами Previous/Next.

## 4. Продуктивність (на що звернути увагу)

На кожен пост у списку виконуються 2 невеликі запити (`likes_count` і `has_liked`). При `POSTS_PER_PAGE = 3` це 6 швидких запитів по індексу, і для навчального проєкту це нормально. Це та сама проблема «N+1», що вже є в туторіалі (`post.author` для кожного поста). Якби постів на сторінці було 50, варто було б рахувати лайки одним запитом з `GROUP BY` для всієї сторінки.

## 5. Як я перевірив

Тестів для лайків, як ти просив, у проєкті немає. Під час розробки я прогнав разовий скрипт перевірки, якого в проєкті немає. Він перевірив:
- лайк, повторний лайк (лічильник лишається 1), анлайк;
- редірект назад з `#post-id` і збереженням `?page=`;
- блокування `?next=https://evil.com`;
- 404 для неіснуючого поста і 405 для GET;
- сторінку «хто лайкнув», вкладку Liked, порожню вкладку, лічильник отриманих лайків.

Окремо я клікав у браузері: сердечко червоніє, сторінка повертається до поста, вкладки й список «хто лайкнув» відображаються правильно.
