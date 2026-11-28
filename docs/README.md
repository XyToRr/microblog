# Документація проєкту Microblog

Тут розписано, **що** було зроблено в кожному розділі туторіалу, **навіщо** і **як воно працює всередині**.
Читати краще по порядку: кожен розділ спирається на попередній.

| # | Файл | Про що |
|---|------|--------|
| 0 | [00-overview.md](00-overview.md) | Загальна картина: як запит проходить через Flask, структура папок, як запускати |
| 1 | [01-hello-world.md](01-hello-world.md) | Віртуальне середовище, перший Flask-застосунок, маршрути |
| 2 | [02-templates.md](02-templates.md) | Шаблони Jinja2, успадкування, цикли, умови |
| 3 | [03-web-forms.md](03-web-forms.md) | Flask-WTF, конфігурація, CSRF, валідація, flash, redirect |
| 4 | [04-database.md](04-database.md) | SQLAlchemy 2.0, моделі, зв'язки, міграції Alembic, `flask shell` |
| 5 | [05-user-logins.md](05-user-logins.md) | Хешування паролів, Flask-Login, `@login_required`, реєстрація |
| 6 | [06-profile-and-avatars.md](06-profile-and-avatars.md) | Сторінка профілю, Gravatar, `last_seen`, редагування профілю |
| 7 | [07-error-handling.md](07-error-handling.md) | Debug-режим, сторінки 404/500, логування у файл і на пошту |
| 8 | [08-followers.md](08-followers.md) | Зв'язок «багато-до-багатьох» сам на себе, стрічка, юніт-тести |
| 9 | [09-pagination.md](09-pagination.md) | Публікація постів, Post/Redirect/Get, Explore, пагінація |
| 10 | [10-email.md](10-email.md) | Flask-Mail, скидання пароля, JWT-токени, фонові потоки |
| 11 | [11-facelift.md](11-facelift.md) | Bootstrap 5, макрос для рендеру форм |
| 12 | [12-dates-and-times.md](12-dates-and-times.md) | UTC у базі, Flask-Moment, локальний час у браузері |
| ★ | [13-likes.md](13-likes.md) | **Власний функціонал: лайки постів** |
