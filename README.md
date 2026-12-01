# Smart Help Desk

Простое веб-приложение для управления заявками в поддержку на Python и Flask.
Проект демонстрирует пять поведенческих паттернов проектирования:
Chain of Responsibility, Command, Interpreter, Iterator и Mediator.

![Главная страница](screenshots/main.png)

![Фильтрация заявок](screenshots/filter.png)

## Возможности
- создание заявки с валидацией
- фильтрация: `status:open`, `category:IT`, `status:open category:IT`
- пометка заявки как решённой и удаление

## Запуск
    python3 -m venv venv
    source venv/bin/activate
    python -m pip install Flask
    python app.py

Откройте http://127.0.0.1:5000

Данные хранятся в памяти и сбрасываются при перезапуске сервера.