# Розділ 9. Пагінація

## Публікація постів

На головній сторінці з'явилась форма `PostForm` (одне поле `TextAreaField` з `Length(max=140)`):

```python
@app.route('/', methods=['GET', 'POST'])
@app.route('/index', methods=['GET', 'POST'])
@login_required
def index():
    form = PostForm()
    if form.validate_on_submit():
        post = Post(body=form.post.data, author=current_user)
        db.session.add(post)
        db.session.commit()
        flash('Your post is now live!')
        return redirect(url_for('index'))
```

`author=current_user`: можна передати сам об'єкт, а не id. SQLAlchemy через relationship сам підставить `user_id`.

### Патерн Post/Redirect/Get

Чому після збереження поста робиться `redirect`, хоча можна просто відрендерити сторінку?

Якщо відповісти на POST одразу HTML-ом, то останнім запитом у браузері залишиться **POST**. Тоді F5 (оновити) відправить форму ще раз і створить дубль поста, а браузер ще й спитає «Підтвердити повторну відправку форми?».

З редіректом послідовність така: POST → `302` → GET `/index`. Останній запит — GET, і F5 безпечний. Це **Post/Redirect/Get**. Той самий патерн використано скрізь: login, register, follow, like.

## Сторінка Explore

```python
@app.route('/explore')
@login_required
def explore():
    query = sa.select(Post).order_by(Post.timestamp.desc())
    ...
    return render_template('index.html', title='Explore', posts=posts.items, ...)
```

Тут показуються всі пости всіх користувачів, щоб було кого знайти й на кого підписатися. Шаблон перевикористовується (`index.html`), тільки без `form`. У шаблоні є `{% if form %}`, тож форма поста просто не показується.

## Пагінація

Показувати тисячі постів на одній сторінці повільно й незручно. Тому пости віддаються «сторінками»:

```python
page = request.args.get('page', 1, type=int)
posts = db.paginate(current_user.following_posts(), page=page,
                    per_page=app.config['POSTS_PER_PAGE'], error_out=False)
```

- Номер сторінки береться з query-string: `/index?page=2`. `type=int` перетворює значення на число, а якщо там сміття, бере значення за замовчуванням 1.
- `POSTS_PER_PAGE = 3` у `config.py`. Число маленьке навмисно, як у туторіалі, щоб пагінацію було видно вже з кількома постами.
- `db.paginate(query, ...)` до нашого запиту додає `LIMIT 3 OFFSET (page-1)*3` і окремо рахує загальну кількість.
- `error_out=False`: якщо сторінки не існує (`?page=999`), повертається порожній список замість 404.

Об'єкт `Pagination`, який повертає `db.paginate`, має такі атрибути:

| Атрибут | Що це |
|---|---|
| `items` | об'єкти на поточній сторінці |
| `has_next` / `has_prev` | чи є наступна/попередня |
| `next_num` / `prev_num` | номери наступної/попередньої |
| `total` | скільки всього елементів (використано на сторінці лайків) |

```python
next_url = url_for('index', page=posts.next_num) if posts.has_next else None
```

URL-и будуються у view-функції, а шаблон лише вирішує: якщо URL є, кнопка активна, якщо `None`, кнопка неактивна (`disabled`).

Пагінацію мають `index`, `explore`, `user`, а також наші `user_likes` і `post_likes`.

## Кнопки пагінації (`_pagination.html`)

У туторіалі однаковий HTML кнопок «← Newer posts / Older posts →» написаний і в `index.html`, і в `user.html`. Тут він винесений в один файл. Для сторінки «хто лайкнув» підписи кнопок інші, тому вони задаються змінними `prev_label` / `next_label`.
