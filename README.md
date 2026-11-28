# Microblog — Flask Mega-Tutorial (розділи 1–12) + лайки постів

Мікроблог (спрощений Twitter) за [Flask Mega-Tutorial](https://blog.miguelgrinberg.com/post/the-flask-mega-tutorial-part-i-hello-world) Мігеля Гринберга.
Реалізовано розділи **1–12** і власний функціонал **лайків постів**.

**Детальне пояснення кожного розділу — у папці [docs/](docs/README.md).**

## Швидкий старт (PowerShell)

```powershell
cd D:\Projects\microblog
.\venv\Scripts\Activate.ps1      # активувати віртуальне середовище
flask db upgrade                 # створити/оновити таблиці (app.db)
flask run                        # http://127.0.0.1:5000
```

Якщо venv немає (наприклад, на іншому комп'ютері):

```powershell
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Тести моделей (розділ 8): `python tests.py`

Скидання пароля з локальним поштовим сервером (розділ 10) — див. [docs/10-email.md](docs/10-email.md).
