from db.manage_system import ShelveDatabaseManager
from bot.core import TelegramBot

from langchain_google_genai import ChatGoogleGenerativeAI

import asyncio
import os

image_path = './testing/eda.png'
db_path = './testing/food_tracker_db.db'

google_api_key = os.getenv('GEMENI_API_KEY')
tg_token = os.getenv('TGB_TOKEN')

models = [
    "gemini-1.5-flash-latest",
    "gemini-2.5-flash-preview-05-20"
]


async def main():
    llm = ChatGoogleGenerativeAI(
        model=models[1],
        google_api_key=google_api_key
    )

    if os.path.exists(db_path):
        os.remove(db_path)

    dbm = ShelveDatabaseManager(db_path)

    bot = TelegramBot(llm, dbm, tg_token)
    await bot.start()


if __name__ == '__main__':
    asyncio.run(main())
