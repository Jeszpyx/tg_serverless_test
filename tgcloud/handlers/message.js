import { api, db } from 'sdk';
import { users } from '../schema.js';

export default async function (message) {
  // Сохраняем / обновляем пользователя из любого входящего сообщения
  const from = message.from;
  if (from && from.id) {
    const now = Math.floor(Date.now() / 1000);
    await db
      .insert(users)
      .values({
        id: from.id,
        username: from.username ?? null,
        firstName: from.first_name ?? null,
        lastName: from.last_name ?? null,
        languageCode: from.language_code ?? null,
        updatedAt: now,
      })
      .onConflictDoUpdate({
        target: users.id,
        set: {
          username: from.username ?? null,
          firstName: from.first_name ?? null,
          lastName: from.last_name ?? null,
          languageCode: from.language_code ?? null,
          updatedAt: now,
        },
      })
      .run();
  }

  // На любой текст (и вообще любое сообщение) — «привет»
  if (!message.chat?.id) return;
  await api.sendMessage({
    chat_id: message.chat.id,
    text: 'привет',
  });
}
