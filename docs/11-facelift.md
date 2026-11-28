# Розділ 11. Новий вигляд (Bootstrap)

## Що таке Bootstrap

**Bootstrap** — CSS/JS-фреймворк. Він дає готові класи для типових елементів: навбар, кнопки, форми, таблиці, сповіщення, пагінація, вкладки, сітка. Сторінки виглядають акуратно, адаптуються під мобільні пристрої, і власний CSS майже не потрібен.

## Підключення (`base.html`)

```html
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
...
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
```

Bootstrap підключається з **CDN** (мережі серверів доставки контенту), тобто з чужого сервера, а не з нашого. Переваги: нічого не треба качати, а файл швидше завантажується і, можливо, вже є в кеші браузера. Мінус: без інтернету стилів не буде.

`<meta name="viewport" ...>` потрібен для правильного масштабу на телефонах.

JS-частина Bootstrap потрібна для «гамбургера» в навбарі (кнопка `navbar-toggler`) на вузьких екранах.

## Що змінилось у шаблонах

- **Навбар** (`navbar navbar-expand-lg`): ліворуч Home / Explore, праворуч Login або Profile / Logout. `me-auto` («margin-end: auto») відштовхує другий список праворуч.
- **Контейнер** `container mt-3` центрує контент і обмежує ширину; `mt-3` — відступ зверху.
- **Flash-повідомлення** відображаються як `alert alert-info`.
- **Пости** розміщені в таблиці `table table-hover`, рядок підсвічується при наведенні.
- **Пагінація** зроблена компонентом `pagination` з `page-item` / `page-link`; клас `disabled` робить кнопку неактивною.

## Макрос для форм (`bootstrap_wtf.html`)

Bootstrap вимагає конкретних класів на полях: `form-control`, `form-label`, `form-check-input`, `btn btn-primary`, `is-invalid` + `invalid-feedback` для помилок. Писати це руками для кожного поля кожної форми довго, тому туторіал використовує **макроси Jinja2** (по суті функції всередині шаблонів):

```jinja
{% macro form_field(field, autofocus) %} ... {% endmacro %}
{% macro quick_form(form, ...) %} ... {% endmacro %}
```

**`form_field(field)`** дивиться на `field.type` і рендерить поле потрібним чином:
- `BooleanField` → чекбокс з `form-check`;
- `SubmitField` → кнопка `btn btn-primary`;
- усе інше (текст, пароль, textarea) → `<label class="form-label">` + `<input class="form-control">`. Якщо є помилки, додається клас `is-invalid` (червона рамка) і під полем виводяться `<div class="invalid-feedback">`.

**`quick_form(form)`**:
1. виводить `<form method="post">`;
2. вставляє `form.hidden_tag()` (CSRF-токен);
3. проходить циклом по всіх полях і викликає `form_field` для кожного, крім прихованих;
4. ставить `autofocus` **першому** полю, щоб курсор одразу стояв у ньому. Тут використано `namespace`: у Jinja2 змінна, змінена всередині циклу, «не виходить» назовні, а атрибут `namespace` — виходить.

Використання в шаблоні зводиться до одного рядка:

```jinja
{% import "bootstrap_wtf.html" as wtf %}
...
{{ wtf.quick_form(form) }}
```

Так рендеряться форми login, register, edit_profile, reset_password і форма поста.

Кнопки Follow/Unfollow і лайки рендеряться вручну, бо їм потрібні свої підписи й стилі: `form.submit(value='Follow', class_='btn btn-primary')`. `class_` з підкресленням тому, що `class` — зарезервоване слово в Python.
