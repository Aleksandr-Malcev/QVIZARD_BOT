import asyncio
from app.bot import bot, dp
from app.db import create_table

# регистрируем хендлеры
import app.handlers  # noqa: F401


async def main():
    await create_table()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
