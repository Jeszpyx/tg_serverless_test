import { table, integer, text } from 'sdk/db';

// Пользователи, которые писали боту
export const users = table('users', {
  id: integer('id').primaryKey(), // Telegram user id
  username: text('username'),
  firstName: text('first_name'),
  lastName: text('last_name'),
  languageCode: text('language_code'),
  updatedAt: integer('updated_at').notNull(),
});
