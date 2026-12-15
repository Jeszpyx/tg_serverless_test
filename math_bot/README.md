# Math Photo Bot (aiogram + Grok)

Telegram-бот: присылаешь фото задачи по математике — получает короткое решение в 2–3 шага через Grok API.

## Быстрый старт

```bash
cd math_bot
python -m venv .venv
.\.venv\Scripts\activate          # Windows
# source .venv/bin/activate       # macOS/Linux

pip install -r requirements.txt
copy .env.example .env            # Windows
# cp .env.example .env            # macOS/Linux
```

Заполни `.env`:

- `BOT_TOKEN` — токен от [@BotFather](https://t.me/BotFather)
- `XAI_API_KEY` — ключ с [console.x.ai](https://console.x.ai/)

Запуск:

```bash
python -m bot
```

## Что умеет (этап 1)

- `/start` — короткая инструкция
- фото задачи (и image-документы) → ответ от Grok
- стрим ответа: сообщение обновляется по мере генерации
- все исходящие сообщения без звука (`disable_notification`)
- решение по шагам (каждое важное преобразование, без микроспама)
- подпись к фото как уточнение
- HTML-форматирование (`<b>`, `<code>`) для читаемых ответов вроде `x = 5`
- валидация env через `pydantic-settings` при старте

## Переменные окружения

| Переменная               | Обязательно | По умолчанию           |
|--------------------------|-------------|------------------------|
| `BOT_TOKEN`              | да          | —                      |
| `XAI_API_KEY`            | да          | —                      |
| `XAI_BASE_URL`           | нет         | `https://api.x.ai/v1`  |
| `GROK_MODEL`             | нет         | `grok-4.20-non-reasoning` |
| `GROK_REASONING_EFFORT`  | нет         | `low`                     |
| `GROK_IMAGE_DETAIL`      | нет         | `auto`                    |
| `GROK_TIMEOUT_SEC`       | нет         | `45`                      |
| `GROK_FIRST_TOKEN_SEC`   | нет         | `20`                      |

По умолчанию быстрая non-reasoning модель. `grok-4.7` точнее на сложных задачах, но часто думает десятки секунд — для чата обычно слишком долго.
