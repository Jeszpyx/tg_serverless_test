# tg_serverless_test

Минимальный бот на [Telegram Serverless](https://core.telegram.org/bots/serverless):
хранит пользователей в встроенной SQLite БД и на любое сообщение отвечает «привет».

## Что внутри

| Файл | Назначение |
|---|---|
| `tgcloud/schema.js` | таблица `users` |
| `tgcloud/handlers/message.js` | upsert пользователя + ответ «привет» |

## Запуск

1. В [@BotFather](https://t.me/BotFather) → твой бот → **Serverless** → включить.
2. Там же скопировать **CLI Access token** (`app:…`).
3. Локально:

```bash
cd D:\tg_serverless_test
npm install
npx tgcloud login      # вставить CLI Access token
npx tgcloud push       # задеплоить код
npx tgcloud migrate    # создать таблицу users
```

4. Напиши боту в Telegram — должен ответить «привет», запись появится в БД.
