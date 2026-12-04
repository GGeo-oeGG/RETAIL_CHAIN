# Retail Chain

**RETAIL_CHAIN** — backend-приложение на Django REST Framework для управления сетью продажи электроники: товары, участники торговой сети (от завода до продавца), их иерархия, привязка товаров и учёт задолженности.

Проект предоставляет REST API, административную панель Django, JWT-аутентификацию и интерактивную документацию OpenAPI (Swagger/ReDoc).

---

## Содержание

- [Возможности](#возможности)
- [Стек](#стек)
- [Структура проекта](#структура-проекта)
- [Схема базы данных](#схема-базы-данных)
- [API](#api)
- [Установка и запуск](#установка-и-запуск)
- [Тесты](#тесты)
- [Административная панель](#административная-панель)
- [Важные примечания](#важные-примечания)
- [Лицензия](#лицензия)

---

## Возможности

- CRUD для **продуктов** (`Product`) и **звеньев торговой сети** (`ChainLink`).
- Иерархия участников сети через самоссылающийся внешний ключ `ChainLink.level` (завод → дистрибьютор → продавец и т. д.).
- Связь «многие ко многим» между участниками сети и продуктами.
- **Soft Delete** для продуктов и участников сети: запись помечается `is_deleted=True`, скрывается из API и может быть восстановлена отдельным эндпоинтом.
- Учёт задолженности участника (`where_my_money`) и массовое действие в админ-панели «Задолженность снята!».
- Кастомная модель пользователя с авторизацией по **email**.
- Аутентификация по **JWT** (SimpleJWT): access-токен на 15 минут, refresh-токен на 1 день.
- Доступ к API — только активным сотрудникам (`is_active=True` и `is_employer=True`).
- Фильтрация списков по `name`, пагинация `limit/offset`.
- Административная панель с поиском, фильтрами и действиями.
- OpenAPI-схема и документация Swagger/ReDoc.
- Команда заполнения БД тестовыми данными.

---

## Стек

| Компонент | Назначение |
|---|---|
| **Python 3.13+** (рекомендуется 3.14) | Язык разработки |
| **Django 5.2** | Веб-фреймворк |
| **Django REST Framework 3.16** | REST API |
| **djangorestframework-simplejwt** | JWT-аутентификация |
| **drf-spectacular** | OpenAPI-схема, Swagger UI, ReDoc |
| **django-filter** | Фильтрация queryset |
| **django-cors-headers** | CORS-заголовки |
| **PostgreSQL + psycopg2-binary** | База данных |
| **environs / python-dotenv** | Загрузка настроек из `.env` |
| **uv** | Управление зависимостями и виртуальным окружением |
| **Ruff** | Линтер (конфигурация в `pyproject.toml`) |

> В зависимостях также объявлены `redis` и `pillow`, но в текущей версии кода они не используются. `HOST_NAME` и `REDIS_LOCATION` из `.env.sample` в настройках не читаются.

---

## Структура проекта

```
.
├── config/                 # Настройки Django-проекта
│   ├── settings.py         # БД, DRF, JWT, логирование, CORS
│   ├── urls.py             # Корневые маршруты, Swagger/ReDoc, JWT
│   ├── asgi.py
│   └── wsgi.py
├── users/                  # Кастомный пользователь и авторизация
│   ├── models.py           # CustomUser
│   ├── serializers.py
│   ├── views.py
│   ├── permissions.py      # ActiveUserPermission
│   ├── urls.py
│   └── admin.py
├── retail_chain/           # Основная бизнес-логика
│   ├── models.py           # Product, ChainLink
│   ├── serializers.py
│   ├── views.py
│   ├── services.py         # Восстановление soft-deleted записей
│   ├── urls.py
│   ├── admin.py
│   ├── tests.py
│   └── management/commands/add_all_data.py
├── logs/                   # Файл логов (logs/debug.log)
├── static/
├── manage.py
├── pyproject.toml          # Зависимости и настройки Ruff
├── uv.lock
├── .env.sample             # Шаблон переменных окружения
└── README.md
```

---

## Схема базы данных

### ER-диаграмма

```mermaid
erDiagram
    CUSTOM_USER |o--o{ CHAIN_LINK : "person (SET NULL)"
    CHAIN_LINK |o--o{ CHAIN_LINK : "level (SET NULL)"
    CHAIN_LINK ||--o{ CHAIN_LINK_PRODUCT : "products"
    PRODUCT ||--o{ CHAIN_LINK_PRODUCT : "links"

    CUSTOM_USER {
        bigint id PK
        varchar password
        timestamptz last_login
        boolean is_superuser
        varchar username "unique"
        varchar email "unique, login"
        boolean is_staff
        boolean is_active
        varchar full_name
        varchar phone_number
        boolean is_employer
        timestamptz created_at
        timestamptz updated_at
        boolean is_deleted
    }

    PRODUCT {
        bigint id PK
        varchar name "unique"
        text description
        varchar preview
        numeric price
        timestamptz created_at
        timestamptz updated_at
        boolean is_deleted
    }

    CHAIN_LINK {
        bigint id PK
        varchar name "unique"
        bigint person_id FK
        bigint level_id FK
        varchar email
        varchar country
        varchar city "index"
        varchar street
        varchar house_number
        numeric where_my_money
        timestamptz created_at
        timestamptz updated_at
        boolean is_deleted
    }

    CHAIN_LINK_PRODUCT {
        bigint id PK
        bigint chainlink_id FK
        bigint product_id FK
    }
```

### `custom_user` — пользователи

Кастомная модель `users.CustomUser`, наследник `AbstractUser`. Вход выполняется по **email** (`USERNAME_FIELD = "email"`).

| Поле | Тип | Ограничения | Описание |
|---|---|---|---|
| `id` | `bigint` | PK | Идентификатор |
| `password` | `varchar(128)` | NOT NULL | Хеш пароля |
| `last_login` | `timestamptz` | NULL | Последний вход |
| `is_superuser` | `boolean` | NOT NULL, default `false` | Суперпользователь |
| `username` | `varchar(150)` | NOT NULL, UNIQUE | Логин |
| `first_name` | `varchar(150)` | NOT NULL | Имя |
| `last_name` | `varchar(150)` | NOT NULL | Фамилия |
| `email` | `varchar(254)` | NOT NULL, UNIQUE | Email (используется для входа) |
| `is_staff` | `boolean` | NOT NULL, default `false` | Доступ в админ-панель |
| `is_active` | `boolean` | NOT NULL, default `true` | Активность учётной записи |
| `date_joined` | `timestamptz` | NOT NULL | Дата регистрации |
| `full_name` | `varchar(150)` | NOT NULL | Полное имя |
| `phone_number` | `varchar` | NULL | Телефон |
| `is_employer` | `boolean` | NOT NULL, default `false` | Признак сотрудника (доступ к API) |
| `created_at` | `timestamptz` | NOT NULL | Создан |
| `updated_at` | `timestamptz` | NOT NULL | Изменён |
| `is_deleted` | `boolean` | NOT NULL, default `false` | Флаг удаления |

Связи: `groups` → `auth_group`, `user_permissions` → `auth_permission` (многие ко многим).

### `product` — продукты

| Поле | Тип | Ограничения | Описание |
|---|---|---|---|
| `id` | `bigint` | PK | Идентификатор |
| `name` | `varchar` | NOT NULL, UNIQUE | Название продукта |
| `description` | `text` | NULL | Описание |
| `preview` | `varchar(200)` | NULL | Ссылка на изображение |
| `price` | `numeric(8,2)` | NOT NULL, default `0` | Цена |
| `created_at` | `timestamptz` | NOT NULL | Создан |
| `updated_at` | `timestamptz` | NOT NULL | Изменён |
| `is_deleted` | `boolean` | NOT NULL, default `false` | Флаг удаления |

### `chain_link` — звенья торговой сети

| Поле | Тип | Ограничения | Описание |
|---|---|---|---|
| `id` | `bigint` | PK | Идентификатор |
| `name` | `varchar(150)` | NOT NULL, UNIQUE | Название участника |
| `person_id` | `bigint` | NULL, FK → `custom_user.id`, `ON DELETE SET NULL` | Представитель |
| `level_id` | `bigint` | NULL, FK → `chain_link.id`, `ON DELETE SET NULL` | Родительский уровень (иерархия) |
| `email` | `varchar(254)` | NULL | Email |
| `country` | `varchar(150)` | NULL | Страна |
| `city` | `varchar(150)` | NULL, индекс `chain_link_city_index` | Город |
| `street` | `varchar(200)` | NULL | Улица |
| `house_number` | `varchar(10)` | NOT NULL | Номер дома |
| `where_my_money` | `numeric(8,2)` | NOT NULL, default `0` | Задолженность |
| `created_at` | `timestamptz` | NOT NULL | Создан |
| `updated_at` | `timestamptz` | NOT NULL | Изменён |
| `is_deleted` | `boolean` | NOT NULL, default `false` | Флаг удаления |

### `chain_link_product` — связь участников и продуктов

| Поле | Тип | Ограничения |
|---|---|---|
| `id` | `bigint` | PK |
| `chainlink_id` | `bigint` | FK → `chain_link.id`, NOT NULL |
| `product_id` | `bigint` | FK → `product.id`, NOT NULL |

Уникальное ограничение: `(chainlink_id, product_id)`.

### Служебные таблицы Django

Дополнительно создаются стандартные таблицы Django: `auth_group`, `auth_permission`, `auth_group_permissions`, `auth_user_groups`, `auth_user_user_permissions`, `django_admin_log`, `django_content_type`, `django_migrations`, `django_session`.

---

## API

### Аутентификация (JWT)

Получение пары токенов (вход по **email**, а не по username):

```http
POST /api/token/
Content-Type: application/json

{
  "email": "admin@admin.com",
  "password": "password"
}
```

Ответ:

```json
{
  "refresh": "<refresh_token>",
  "access": "<access_token>"
}
```

Обновление access-токена:

```http
POST /api/token/refresh/
Content-Type: application/json

{ "refresh": "<refresh_token>" }
```

Далее токен передаётся в заголовке:

```http
Authorization: Bearer <access_token>
```

Срок жизни: **access — 15 минут**, **refresh — 1 день**.

### Права доступа

- **`ActiveUserPermission`** — требуется аутентификация, `is_active=True` и `is_employer=True`. Применяется ко всем эндпоинтам `retail_chain`.
- **Пользователи** — создание доступно без авторизации, остальные операции — только авторизованному пользователю и только над собственной записью.
- **Админ-панель** — стандартные права Django (`is_staff`).

### Эндпоинты

#### Продукты

| Метод | URL | Доступ | Описание |
|---|---|---|---|
| `POST` | `/retail_chain/product_create/` | Сотрудник | Создание продукта |
| `PUT`, `PATCH` | `/retail_chain/product_update/{id}/` | Сотрудник | Изменение (только неудалённые) |
| `GET` | `/retail_chain/product_info/{id}/` | Сотрудник | Детали (только неудалённые) |
| `GET` | `/retail_chain/product_list/` | Сотрудник | Список (только неудалённые), фильтр `?name=` |
| `DELETE` | `/retail_chain/product_delete/{id}/` | Сотрудник | Soft delete (`is_deleted=True`) |
| `PUT`, `PATCH` | `/retail_chain/product_restore/{id}/` | Сотрудник | Восстановление (`is_deleted=False`) |

Поля продукта в API: `name`, `description`, `price`, `created_at`, `updated_at`, `is_deleted`. Поле `preview` в сериализатор не включено.

> Для частичного обновления используйте `PATCH`. `PUT` требует передачи полного набора обязательных полей — в частности, `name`.

#### Участники торговой сети

| Метод | URL | Доступ | Описание |
|---|---|---|---|
| `POST` | `/retail_chain/chain_create/` | Сотрудник | Создание участника |
| `PUT`, `PATCH` | `/retail_chain/chain_update/{id}/` | Сотрудник | Изменение (только неудалённые) |
| `GET` | `/retail_chain/chain_info/{id}/` | Сотрудник | Детали (только неудалённые) |
| `GET` | `/retail_chain/chain_list/` | Сотрудник | Список (только неудалённые), фильтр `?name=` |
| `DELETE` | `/retail_chain/chain_delete/{id}/` | Сотрудник | Soft delete (`is_deleted=True`) |
| `PUT`, `PATCH` | `/retail_chain/chain_restore/{id}/` | Сотрудник | Восстановление (`is_deleted=False`) |

Поля участника в API: `name`, `person`, `level`, `email`, `city`, `product` (массив ID продуктов), `where_my_money`, `created_at`, `is_deleted`.

#### Пользователи

| Метод | URL | Доступ | Описание |
|---|---|---|---|
| `POST` | `/users/create_user/` | Без авторизации | Регистрация |
| `GET`, `PUT`, `PATCH` | `/users/update_user/{id}/` | Авторизованный | Просмотр/изменение своей записи |
| `GET` | `/users/info_user/{id}/` | Авторизованный | Данные своей записи |
| `DELETE` | `/users/delete_user/{id}/` | Авторизованный | Удаление своей записи |

> В `update_user`, `info_user` и `delete_user` queryset ограничен `request.user.id`, поэтому `{id}` должен совпадать с ID текущего пользователя — иначе вернётся `404`.

Поля регистрации: `username`, `full_name`, `email`, `phone_number`, `password` (минимум 8 символов). Поле `is_employer` через API не задаётся и по умолчанию равно `false` — сотрудника назначает администратор.

#### Документация

| Метод | URL | Описание |
|---|---|---|
| `GET` | `/api/schema/` | OpenAPI-схема |
| `GET` | `/api/docs/swagger/` | Swagger UI |
| `GET` | `/api/docs/redoc/` | ReDoc |

### Пагинация и фильтрация

Для списочных эндпоинтов используется `LimitOffsetPagination` (размер страницы по умолчанию — 100):

```http
GET /retail_chain/product_list/?limit=20&offset=0
```

Ответ:

```json
{
  "count": 42,
  "next": "http://127.0.0.1:8000/retail_chain/product_list/?limit=20&offset=20",
  "previous": null,
  "results": []
}
```

Фильтрация доступна по точному значению `name`:

```http
GET /retail_chain/product_list/?name=Товар_1
GET /retail_chain/chain_list/?name=Первый%20участник
```

### Коды ответов

| Код | Значение |
|---|---|
| `200` | Успешный GET/PUT/PATCH |
| `201` | Объект создан |
| `204` | Объект удалён (soft delete) |
| `400` | Ошибка валидации |
| `401` | Токен отсутствует или недействителен |
| `403` | Пользователь не является активным сотрудником |
| `404` | Объект не найден или помечен как удалённый |

---

## Установка и запуск

### Требования

- [uv](https://docs.astral.sh/uv/) (рекомендуется) — сам скачает подходящую версию Python.
- PostgreSQL 14+ (проверено на PostgreSQL 17).
- Python 3.13+ — при использовании `uv` устанавливать вручную не обязательно.

### 1. Клонирование репозитория

```bash
git clone https://github.com/GGeo-oeGG/RETAIL_CHAIN.git
cd RETAIL_CHAIN
```

### 2. Установка зависимостей

```bash
uv sync
```

Команда создаст `.venv` и установит все зависимости из `uv.lock`.

### 3. Создание базы данных PostgreSQL

```bash
# через psql
psql -U postgres -c "CREATE DATABASE retail_chain;"

# или через createdb
createdb -U postgres retail_chain
```

### 4. Настройка переменных окружения

Скопируйте шаблон:

```bash
# Linux / macOS
cp .env.sample .env

# Windows PowerShell
Copy-Item .env.sample .env
```

Заполните `.env`:

```dotenv
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

NAME=retail_chain
USER=postgres
PASSWORD=your-postgres-password
HOST=localhost
PORT=5432

ATOMIC_REQUESTS=True
```

| Переменная | Обязательна | По умолчанию | Назначение |
|---|---|---|---|
| `SECRET_KEY` | Да | — | Секретный ключ Django |
| `DEBUG` | Нет | `False` | Режим отладки (`True`/`False`) |
| `ALLOWED_HOSTS` | Нет | `localhost,127.0.0.1` | Разрешённые хосты (через запятую) |
| `NAME` | Да | — | Имя базы данных |
| `USER` | Да | — | Пользователь PostgreSQL |
| `PASSWORD` | Да | — | Пароль PostgreSQL |
| `HOST` | Да | — | Хост PostgreSQL |
| `PORT` | Да | — | Порт PostgreSQL |
| `ATOMIC_REQUESTS` | Да | — | Обёртка запросов в транзакцию (`True`/`False`) |
| `HOST_NAME` | Нет | — | В текущей версии не используется |
| `REDIS_LOCATION` | Нет | — | В текущей версии не используется |

> **Важно:** пустые значения `DEBUG` и `ATOMIC_REQUESTS` недопустимы — environs воспримет их как ошибку валидации. Укажите явно `True` или `False`.

### 5. Миграции

В репозитории нет готовых файлов миграций, поэтому сначала нужно создать их, затем применить:

```bash
uv run python manage.py makemigrations users retail_chain
uv run python manage.py migrate
```

### 6. Заполнение тестовыми данными (необязательно)

```bash
uv run python manage.py add_all_data
```

Команда создаёт:

- администратора `admin` / `admin@admin.com` с паролем `password` и `is_employer=True`;
- два продукта `Товар_1`, `Товар_2`;
- трёх участников сети, связанных по уровням.

Свой пароль администратора:

```bash
uv run python manage.py add_all_data --password StrongPassword123
```

> Если пользователь `admin` уже существует, команда пропускает создание данных. Пароль по умолчанию `password` предназначен только для локальной разработки.

Альтернатива — создать суперпользователя вручную:

```bash
uv run python manage.py createsuperuser
```

После этого не забудьте выставить `is_employer=True` в админ-панели, иначе доступ к API `retail_chain` будет запрещён.

### 7. Запуск сервера

```bash
uv run python manage.py runserver
```

Приложение будет доступно по адресу `http://127.0.0.1:8000/`:

| URL | Назначение |
|---|---|
| `http://127.0.0.1:8000/admin/` | Админ-панель |
| `http://127.0.0.1:8000/api/docs/swagger/` | Swagger UI |
| `http://127.0.0.1:8000/api/docs/redoc/` | ReDoc |
| `http://127.0.0.1:8000/api/schema/` | OpenAPI-схема |

### Пример запроса

```bash
# Получение токена
curl -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@admin.com","password":"password"}'

# Запрос к API с токеном
curl http://127.0.0.1:8000/retail_chain/product_list/ \
  -H "Authorization: Bearer <access_token>"
```

---

## Тесты

```bash
uv run python manage.py test
```

Тестами покрыты создание, чтение, обновление и soft delete продуктов и участников сети, а также регистрация, изменение, просмотр и удаление пользователя (всего 14 тестов).

Тесты используют настройки PostgreSQL из `.env`, поэтому:

- PostgreSQL должен быть запущен;
- у пользователя БД должно быть право создавать тестовую базу (по умолчанию Django создаёт `test_retail_chain`).

Зависимость `pytest` объявлена в проекте, но `pytest-django` не настроен — для запуска тестов используйте встроенный test runner Django.

---

## Административная панель

Доступна по `/admin/` для пользователей с `is_staff=True`.

- **Участники сети**: список с фильтрами по `city` и `is_deleted`, поиск по `city`; действие **«Задолженность снята!»** обнуляет `where_my_money` у выбранных записей.
- **Продукты**: поиск по `name`.
- **Пользователи**: поиск и фильтр по `email`.

---

## Важные примечания

- **Миграции не хранятся в репозитории.** Перед первым запуском обязательно выполните `makemigrations`, как показано выше.
- **Soft Delete** реализован для `Product` и `ChainLink`. Пользовательский эндпоинт `DELETE /users/delete_user/{id}/` в текущей реализации удаляет запись физически, несмотря на наличие поля `is_deleted`.
- **Поле `where_my_money` доступно для записи через API** — отдельного ограничения на изменение задолженности в сериализаторе нет.
- **Не все поля моделей доступны через API.** `Product.preview`, а также `ChainLink.country`, `ChainLink.street`, `ChainLink.house_number` и `ChainLink.updated_at` не включены в сериализаторы; их можно редактировать через админ-панель.
- **`is_employer` не задаётся при регистрации.** Новый пользователь не получит доступ к эндпоинтам `retail_chain`, пока администратор не включит ему этот признак.
- **Redis и Pillow** объявлены в зависимостях, но в коде не используются.

---

## Лицензия

Проект распространяется под лицензией **MIT**.
