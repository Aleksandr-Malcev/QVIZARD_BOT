from aiogram import types, F
from aiogram.filters.command import Command

from app.bot import bot, dp
from app.keyboards import generate_options_keyboard
from app.db import (
    create_table,
    get_quiz_index,
    update_quiz_index,
    reset_state,
    add_answer,
    get_counters,
    save_result,
    get_last_results,
)
from app.quiz_data import quiz_data


# /start
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    kb = types.ReplyKeyboardMarkup(
        keyboard=[[types.KeyboardButton(text="Начать игру")]],
        resize_keyboard=True,
    )
    await message.answer("Добро пожаловать в квиз!", reply_markup=kb)


# запуск нового квиза
async def new_quiz(message: types.Message):
    user_id = message.from_user.id
    await reset_state(user_id)
    await get_question(message, user_id)


# отправка следующего вопроса
async def get_question(message: types.Message, user_id: int):
    q_index = await get_quiz_index(user_id)
    if q_index >= len(quiz_data):
        await message.answer("Это был последний вопрос. Квиз завершен!")
        return

    q = quiz_data[q_index]
    kb = generate_options_keyboard(q["options"], q["correct_option"], q_index)
    await message.answer(q["question"], reply_markup=kb)


# запуск через кнопку и /quiz
@dp.message(F.text == "Начать игру")
@dp.message(Command("quiz"))
async def cmd_quiz(message: types.Message):
    await message.answer("Начинаем квиз!")
    await new_quiz(message)


# статистика
@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    rows = await get_last_results(limit=10)
    if not rows:
        await message.answer("Пока нет результатов.")
        return

    lines = []
    for username, first_name, correct, total, updated_at in rows:
        who = f"@{username}" if username else (first_name or "Игрок")
        lines.append(f"{who}: {correct}/{total}")

    await message.answer("Последние результаты:\n" + "\n".join(lines))


# обработка ответа
@dp.callback_query(F.data.startswith("ans|"))
async def on_answer(callback: types.CallbackQuery):
    try:
        _, option_text, is_right_str, q_index_str = callback.data.split("|", 3)
    except Exception:
        await callback.answer("Некорректные данные.", show_alert=True)
        return

    # убираем кнопки
    await callback.bot.edit_message_reply_markup(
        chat_id=callback.from_user.id,
        message_id=callback.message.message_id,
        reply_markup=None,
    )

    user_id = callback.from_user.id
    q_index = int(q_index_str)
    is_right = is_right_str == "1"

    # обновляем статистику
    await add_answer(user_id, is_right)

    # правильный ответ
    correct_option_index = quiz_data[q_index]["correct_option"]
    correct_text = quiz_data[q_index]["options"][correct_option_index]

    # пишем в чат
    if is_right:
        await callback.message.answer(f"Ваш ответ: {option_text}\nВерно!")
    else:
        await callback.message.answer(
            f"Ваш ответ: {option_text}\nНеправильно. Правильный ответ: {correct_text}"
        )

    # следующий вопрос
    next_index = q_index + 1
    await update_quiz_index(user_id, next_index)

    if next_index < len(quiz_data):
        await get_question(callback.message, user_id)
    else:
        correct, total = await get_counters(user_id)
        await save_result(
            user_id=user_id,
            username=callback.from_user.username,
            first_name=callback.from_user.first_name,
            correct=correct,
            total=total,
        )
        await callback.message.answer(f"Квиз завершён! Результат: {correct}/{total}")
