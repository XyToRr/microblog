# Розділ 12. Дати й час

## Проблема часових поясів

Сервер може стояти в одному часовому поясі, а користувачі сидять у різних. Якщо зберігати й показувати «серверний» час, користувач у Києві побачить «пост о 14:00», хоча в нього вже 16:00.

## Рішення, частина 1: у базі завжди UTC

```python
timestamp: so.Mapped[datetime] = so.mapped_column(
    index=True, default=lambda: datetime.now(timezone.utc))
```

Скрізь (`Post.timestamp`, `User.last_seen`, `post_likes.timestamp`) використовується `datetime.now(timezone.utc)`. **UTC** — єдиний «нейтральний» час без перекладів годинника. Сервер нічого не знає про пояс користувача, і йому не треба знати.

> SQLite не зберігає інформацію про часовий пояс, тому з бази дата повертається «наївною» (без tzinfo). Але ми знаємо, що це UTC, і Flask-Moment теж трактує наївні дати як UTC.

## Рішення, частина 2: конвертація в браузері (Flask-Moment)

Хто точно знає часовий пояс і мову користувача? Його **браузер**. Тому конвертація перенесена на клієнт, у JavaScript-бібліотеку **moment.js**.

**Flask-Moment** — обгортка, яка дозволяє викликати moment.js прямо з шаблонів Jinja2:

```python
moment = Moment(app)         # app/__init__.py
```

```jinja
{{ moment.include_moment() }}   {# base.html: підключає moment.js з CDN #}
```

Використання:

```jinja
said {{ moment(post.timestamp).fromNow() }}                    {# "20 minutes ago" #}
Last seen on: {{ moment(user.last_seen).format('LLL') }}       {# "November 27, 2026 7:48 PM" #}
```

### Як це працює всередині

`moment(...)` у шаблоні **не** обчислює текст на сервері. Він генерує заготовку на кшталт:

```html
<span class="flask-moment" data-timestamp="2026-11-27T17:48:00Z" data-function="fromNow" ...></span>
```

Коли сторінка завантажилась, скрипт moment.js знаходить такі `<span>`, бере UTC-час, переводить у **локальний пояс браузера** і вставляє текст.

- `fromNow()` дає відносний час («a few seconds ago», «an hour ago»). Flask-Moment ще й періодично оновлює його, тож «a minute ago» з часом стане «2 minutes ago» без перезавантаження сторінки.
- `format('LLL')` — локалізований формат: дата й час повністю.

## Що в проєкті

- `_post.html` показує `fromNow()` для кожного поста.
- `user.html` показує `format('LLL')` для «Last seen on».
- Без JavaScript ці місця залишились би порожніми, бо всю роботу виконує браузер.
