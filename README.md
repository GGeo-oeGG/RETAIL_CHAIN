# Retail Chain

[![CI](https://github.com/GGeo-oeGG/RETAIL_CHAIN/actions/workflows/ci.yml/badge.svg)](https://github.com/GGeo-oeGG/RETAIL_CHAIN/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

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
- **Soft Delete** для продуктов, участников сети и пользователей: запись помечается `is_deleted=True`, скрывается из API и может быть восстановлена отдельным эндпоинтом (пользователь при удалении ещё и деактивируется).
- Учёт задолженности участника (`where_my_money`) и массовое действие в админ-панели «Задолженность снята!».
- Кастомная модель пользователя с авторизацией по **email**.
- Аутентификация по **JWT** (SimpleJWT): access-токен на 15 минут, refresh-токен на 1 день.
- Доступ к API — только активным сотрудникам (`is_active=True` и `is_employer=True`).
- Фильтрация списков по `name` (а участников сети — ещё и по `city`), пагинация `limit/offset`.
- Административная панель с поиском, фильтрами и действиями.
- OpenAPI-схема и документация Swagger/ReDoc.
- Команда заполнения БД тестовыми данными.

---

## Стек

| Компонент | Назначение |
|---|---|
| **Python 3.13** | Язык разработки |
| **Django 5.2** | Веб-фреймворк |
| **Django REST Framework 3.16** | REST API |
| **djangorestframework-simplejwt** | JWT-аутентификация |
| **drf-spectacular** | OpenAPI-схема, Swagger UI, ReDoc |
| **django-filter** | Фильтрация queryset |
| **django-cors-headers** | CORS-заголовки |
| **PostgreSQL + psycopg2-binary** | База данных |
| **environs / python-dotenv** | Загрузка настроек из `.env` |
| **uv** | Управление зависимостями и виртуальным окружением |
| **Ruff** | Линтер (dev-зависимость, конфигурация в `pyproject.toml`) |
| **GitHub Actions** | CI: Ruff + тесты с PostgreSQL |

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
├── .github/workflows/      # CI: линтер и тесты
├── manage.py
├── pyproject.toml          # Зависимости и настройки Ruff
├── uv.lock
├── .env.sample             # Шаблон переменных окружения
├── LICENSE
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
        varchar name "unique among active"
        text description
        varchar preview
        numeric price
        timestamptz created_at
        timestamptz updated_at
        boolean is_deleted
    }

    CHAIN_LINK {
        bigint id PK
        varchar name "unique among active"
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
| `email` | `varchar(254)` | NOT NULL, UNIQUE | Email (используется для входа) |
| `is_staff` | `boolean` | NOT NULL, default `false` | Доступ в админ-панель |
| `is_active` | `boolean` | NOT NULL, default `true` | Активность учётной записи |
| `date_joined` | `timestamptz` | NOT NULL | Дата регистрации |
| `full_name` | `varchar(150)` | NOT NULL | Полное имя |
| `phone_number` | `varchar(32)` | NULL | Телефон |
| `is_employer` | `boolean` | NOT NULL, default `false` | Признак сотрудника (доступ к API) |
| `created_at` | `timestamptz` | NOT NULL | Создан |
| `updated_at` | `timestamptz` | NOT NULL | Изменён |
| `is_deleted` | `boolean` | NOT NULL, default `false` | Флаг удаления |

Связи: `groups` → `auth_group`, `user_permissions` → `auth_permission` (многие ко многим).

> Наследуемые от `AbstractUser` поля `first_name` и `last_name` отключены — вместо них используется одно поле `full_name`.

### `product` — продукты

| Поле | Тип | Ограничения | Описание |
|---|---|---|---|
| `id` | `bigint` | PK | Идентификатор |
| `name` | `varchar(255)` | NOT NULL, UNIQUE среди активных | Название продукта |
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
| `name` | `varchar(150)` | NOT NULL, UNIQUE среди активных | Название участника |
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

> Для `product.name` и `chain_link.name` используются частичные уникальные индексы: уникальность действует только среди записей с `is_deleted=False`. Это позволяет повторно использовать имя после soft delete. `price` и `where_my_money` не могут быть отрицательными.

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

Поля продукта в API: `name`, `description`, `preview`, `price`, `created_at`, `updated_at`, `is_deleted`.

> Для частичного обновления используйте `PATCH`. `PUT` требует передачи полного набора обязательных полей — в частности, `name`. Поле `is_deleted` доступно только для чтения: удаление и восстановление выполняются отдельными эндпоинтами.

#### Участники торговой сети

| Метод | URL | Доступ | Описание |
|---|---|---|---|
| `POST` | `/retail_chain/chain_create/` | Сотрудник | Создание участника |
| `PUT`, `PATCH` | `/retail_chain/chain_update/{id}/` | Сотрудник | Изменение (только неудалённые) |
| `GET` | `/retail_chain/chain_info/{id}/` | Сотрудник | Детали (только неудалённые) |
| `GET` | `/retail_chain/chain_list/` | Сотрудник | Список (только неудалённые), фильтры `?name=`, `?city=` |
| `DELETE` | `/retail_chain/chain_delete/{id}/` | Сотрудник | Soft delete (`is_deleted=True`) |
| `PUT`, `PATCH` | `/retail_chain/chain_restore/{id}/` | Сотрудник | Восстановление (`is_deleted=False`) |

Поля участника в API: `name`, `person`, `level`, `email`, `country`, `city`, `street`, `house_number`, `product`, `where_my_money`, `created_at`, `updated_at`, `is_deleted`.

- При **создании и обновлении** `product` передаётся массивом ID продуктов.
- В **ответах** `GET /chain_info/` и `GET /chain_list/` поле `product` возвращается вложенными объектами только активных продуктов.
- `where_my_money` доступно только для чтения через API. Задолженность изменяется администратором, в том числе массовым действием «Задолженность снята!».
- Иерархия `level` проверяется на циклы: участник не может быть родителем самому себе или потомком собственного потомка.

#### Пользователи

| Метод | URL | Доступ | Описание |
|---|---|---|---|
| `POST` | `/users/create_user/` | Без авторизации | Регистрация |
| `GET`, `PUT`, `PATCH` | `/users/update_user/{id}/` | Авторизованный | Просмотр/изменение своей записи |
| `GET` | `/users/info_user/{id}/` | Авторизованный | Данные своей записи |
| `DELETE` | `/users/delete_user/{id}/` | Авторизованный | Soft delete своей записи (`is_deleted=True`, `is_active=False`) |

> В `update_user`, `info_user` и `delete_user` queryset ограничен `request.user.id`, поэтому `{id}` должен совпадать с ID текущего пользователя — иначе вернётся `404`.

Поля регистрации: `username`, `full_name`, `email`, `phone_number`, `password` (минимум 8 символов). Поле `is_employer` через API не задаётся и по умолчанию равно `false` — сотрудника назначает администратор.

При обновлении пароль передаётся в поле `password` и сохраняется через `set_password()` — в БД попадает только хеш. После soft delete пользователь деактивируется (`is_active=False`), поэтому существующий JWT-токен перестаёт проходить аутентификацию.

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

Фильтрация доступна по точному значению `name`, а для участников сети — ещё и по `city`:

```http
GET /retail_chain/product_list/?name=Товар_1
GET /retail_chain/chain_list/?name=Первый%20участник
GET /retail_chain/chain_list/?city=Москва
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

Отредактируйте `.env` под своё окружение:

```dotenv
SECRET_KEY=change-me
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:3000

NAME=retail_chain
USER=postgres
PASSWORD=postgres
HOST=localhost
PORT=5432

ATOMIC_REQUESTS=True
```

Сгенерировать `SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

| Переменная | Обязательна | По умолчанию | Назначение |
|---|---|---|---|
| `SECRET_KEY` | Да | — | Секретный ключ Django |
| `DEBUG` | Нет | `False` | Режим отладки (`True`/`False`) |
| `ALLOWED_HOSTS` | Нет | `localhost,127.0.0.1` | Разрешённые хосты (через запятую) |
| `CORS_ALLOWED_ORIGINS` | Нет | `[]` | Источники, которым разрешены CORS-запросы (через запятую) |
| `NAME` | Да | — | Имя базы данных |
| `USER` | Да | — | Пользователь PostgreSQL |
| `PASSWORD` | Да | — | Пароль PostgreSQL |
| `HOST` | Да | — | Хост PostgreSQL |
| `PORT` | Да | — | Порт PostgreSQL |
| `ATOMIC_REQUESTS` | Да | — | Обёртка запросов в транзакцию (`True`/`False`) |

> `.env.sample` уже содержит рабочие значения для локального запуска. Обязательно замените `SECRET_KEY` и пароль PostgreSQL. Пустые значения `DEBUG` и `ATOMIC_REQUESTS` недопустимы — environs воспримет их как ошибку валидации.

### 5. Миграции

Миграции уже хранятся в репозитории — достаточно применить их:

```bash
uv run python manage.py migrate
```

Если вы меняли модели, создайте новую миграцию:

```bash
uv run python manage.py makemigrations users retail_chain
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

Тестами покрыты CRUD и soft delete продуктов и участников сети, восстановление записей, уникальность имён среди активных записей, фильтрация, проверка иерархии, регистрация, просмотр, изменение и удаление пользователя, а также хеширование пароля и права доступа (всего 26 тестов).

Тесты используют настройки PostgreSQL из `.env`, поэтому:

- PostgreSQL должен быть запущен;
- у пользователя БД должно быть право создавать тестовую базу (при `NAME=retail_chain` Django создаёт `test_retail_chain`).

Дополнительно в CI (GitHub Actions) автоматически запускаются `ruff check .` и `python manage.py test` на PostgreSQL.

---

## Административная панель

Доступна по `/admin/` для пользователей с `is_staff=True`.

- **Участники сети**: фильтры по `country`, `city` и `is_deleted`, поиск по `name`, `city`, `email`; действие **«Задолженность снята!»** обнуляет `where_my_money` у выбранных записей.
- **Продукты**: поиск по `name`, фильтр по `is_deleted`.
- **Пользователи**: поиск по `email`, `full_name`, `username`; фильтры по `is_employer`, `is_active`, `is_staff`, `is_deleted`.

---

## Важные примечания

- **Миграции хранятся в репозитории.** Для первого запуска достаточно выполнить `migrate`.
- **Soft Delete** реализован для `Product`, `ChainLink` и `CustomUser`. Для пользователя дополнительно выставляется `is_active=False`, поэтому существующий JWT-токен перестаёт проходить аутентификацию.
- **Поле `where_my_money` доступно только для чтения через API.** Изменять задолженность может администратор, в том числе массовым действием в админ-панели.
- **Поля `is_deleted`, `created_at` и `updated_at` доступны только для чтения.** Удаление и восстановление выполняются отдельными эндпоинтами.
- **Все содержательные поля моделей доступны через API**, включая `Product.preview`, `ChainLink.country`, `ChainLink.street`, `ChainLink.house_number` и `ChainLink.updated_at`.
- **`is_employer` не задаётся при регистрации.** Новый пользователь не получит доступ к эндпоинтам `retail_chain`, пока администратор не включит ему этот признак.
- **Уникальность названий действует только среди активных записей.** После soft delete имя можно использовать повторно.
- **Иерархия участников проверяется на циклы** — участник не может быть родителем самому себе или своему предку.
- **CORS настраивается через `CORS_ALLOWED_ORIGINS`.** Если переменная пуста, CORS-заголовки не добавляются.
- **Неиспользуемые зависимости удалены.** В проекте остались только библиотеки, которые действительно используются.

---

## Лицензия

Проект распространяется под лицензией **MIT**. Полный текст — в файле [LICENSE](LICENSE).
