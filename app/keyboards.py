from aiogram import types
from aiogram.utils.keyboard import InlineKeyboardBuilder


def generate_options_keyboard(answer_options: list[str], correct_index: int, q_index: int):
    builder = InlineKeyboardBuilder()

    for i, option in enumerate(answer_options):
        is_right = 1 if i == correct_index else 0
        # callback_data передаём выбранный текст и результат
        data = f"ans|{option}|{is_right}|{q_index}"
        builder.add(
            types.InlineKeyboardButton(text=option, callback_data=data)
        )

    builder.adjust(1)
    return builder.as_markup()
