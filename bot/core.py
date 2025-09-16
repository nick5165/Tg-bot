import os

import aiofiles
import logging
from datetime import datetime
from PIL import Image

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove



from calorie_assessment.core import get_calories
from meal_plan.core import get_meal_plan
from src.strih import Barcode_decoding
from db.manage_system import ShelveDatabaseManager

logging.basicConfig(level=logging.INFO)


class Form(StatesGroup):
    waiting_for_food_photo = State()
    waiting_for_barcode_photo = State()
    waiting_for_product_grams = State()
    waiting_for_get_diet_plan = State()
    barcode_session = State()


class Registration(StatesGroup):
    waiting_for_name = State()
    waiting_for_age = State()
    waiting_for_gender = State()
    waiting_for_height = State()
    waiting_for_weight = State()
    waiting_for_goal = State()
    waiting_for_activity_level = State()
    waiting_for_allergies = State()
    waiting_for_diet_type = State()


class TelegramBot:
    def __init__(self, llm, db: ShelveDatabaseManager, token: str):
        self.llm = llm
        self.db = db
        self.bot = Bot(token=token)
        storage = MemoryStorage()
        self.dp = Dispatcher(storage=storage)

        # Регистрация
        # Гендер
        btn_gender_male = KeyboardButton(text='Мужчина')
        btn_gender_female = KeyboardButton(text='Женщина')
        self.gender_menu = ReplyKeyboardMarkup(
            keyboard=[[btn_gender_male, btn_gender_female]],
            resize_keyboard=True,
            one_time_keyboard=True
        )

        # Цель
        btn_gain_weight = KeyboardButton(text='Набрать вес')
        btn_lose_weight = KeyboardButton(text='Потерять вес')
        btn_maintain_weight = KeyboardButton(text='Поддерживать вес')
        self.goal_menu = ReplyKeyboardMarkup(
            keyboard=[
                [btn_gain_weight, btn_lose_weight],
                [btn_maintain_weight]
            ],
            resize_keyboard=True,
            one_time_keyboard=True
        )

        # Уровень активности
        btn_high_activity = KeyboardButton(text='Высокий уровень')
        btn_moderate_activity = KeyboardButton(text='Средний уровень')
        btn_low_activity = KeyboardButton(text='Низкий уровень')
        self.activity_level_menu = ReplyKeyboardMarkup(
            keyboard=[
                [btn_high_activity],
                [btn_moderate_activity],
                [btn_low_activity]
            ],
            resize_keyboard=True,
            one_time_keyboard=True
        )

        # Главное меню
        btn_record = KeyboardButton(text="Записать прием пищи")
        btn_plan = KeyboardButton(text="Составить план питания")
        self.main_menu = ReplyKeyboardMarkup(
            keyboard=[[btn_record, btn_plan]],
            resize_keyboard=True
        )
        self.exit_from_scanning = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Завершить сканирование")],
            ],
            resize_keyboard=True
        )
        # Подменю «Записать прием пищи»
        btn_calories = KeyboardButton(text="Оценка калорий")
        btn_barcode = KeyboardButton(text="Сканирование штрихкода")
        btn_back = KeyboardButton(text="Назад")
        self.record_menu = ReplyKeyboardMarkup(
            keyboard=[
                [btn_calories, btn_barcode],
                [btn_back]
            ],
            resize_keyboard=True
        )

        # Регистрация обработчиков register
        self.dp.message.register(self.start_registration, Command("reg"))
        self.dp.message.register(
            self.process_name,
            Registration.waiting_for_name,
            F.text
        )
        self.dp.message.register(
            self.process_age,
            Registration.waiting_for_age,
            F.text
        )
        self.dp.message.register(
            self.process_gender,
            Registration.waiting_for_gender,
            F.text
        )
        self.dp.message.register(
            self.process_height,
            Registration.waiting_for_height,
            F.text
        )
        self.dp.message.register(
            self.process_weight,
            Registration.waiting_for_weight,
            F.text
        )
        self.dp.message.register(
            self.process_goal,
            Registration.waiting_for_goal,
            F.text
        )
        self.dp.message.register(
            self.process_activity_level,
            Registration.waiting_for_activity_level,
            F.text
        )
        self.dp.message.register(
            self.process_allergies,
            Registration.waiting_for_allergies,
            F.text
        )
        self.dp.message.register(
            self.process_diet_type,
            Registration.waiting_for_diet_type,
            F.text
        )

        # Регистрация обработчиков start
        self.dp.message.register(self.send_welcome, Command("start"))
        self.dp.message.register(
            self.handle_main_menu,
            F.text.in_(["Записать прием пищи","Составить план питания"])
        )
        self.dp.message.register(
            self.get_diet_plan,
            Form.waiting_for_get_diet_plan,
            F.text
        )
        self.dp.message.register(
            self.handle_record_menu,
            F.text.in_(["Оценка калорий", "Сканирование штрихкода", "Назад"])
        )


        self.dp.message.register(self.handle_product_grams_input, Form.waiting_for_product_grams, F.text)
        self.dp.message.register(self.handle_photo, F.content_type == "photo")
        self.dp.message.register(self.finish_scanning, F.text == "Завершить сканирование",
                                 Form.waiting_for_barcode_photo)
        self.dp.message.register(self.invalid_input, lambda msg: msg.content_type != "photo")

    async def send_welcome(self, message: types.Message):
        await message.answer(
            "Здравствуйте! Что вы хотите сделать?",
            reply_markup=self.main_menu
        )

    async def start_registration(self, message: types.Message, state: FSMContext):
        await message.answer("Пожалуйста, введите ваше имя:")
        await state.set_state(Registration.waiting_for_name)

    async def process_name(self, message: types.Message, state: FSMContext):
        await state.update_data(name=message.text.strip())
        await message.answer('Введите ваш возраст:')
        await state.set_state(Registration.waiting_for_age)

    async def process_age(self, message: types.Message, state: FSMContext):
        if message.text.strip().isnumeric():
            await state.update_data(age=message.text.strip())
            await message.answer('Ваш пол:', reply_markup=self.gender_menu)
            await state.set_state(Registration.waiting_for_gender)
        else:
            await message.answer('Введите ваш возраст:')

    async def process_gender(self, message: types.Message, state: FSMContext):
        if str(message.text.strip()) in ["Мужчина", "Женщина"]:
            await state.update_data(gender=message.text.strip())
            await message.answer('Введите ваш рост в см:')
            await state.set_state(Registration.waiting_for_height)
        else:
            await message.answer('Ваш пол:', reply_markup=self.gender_menu)

    async def process_height(self, message: types.Message, state: FSMContext):
        if message.text.strip().isnumeric():
            await state.update_data(height=message.text.strip())
            await message.answer('Введите ваш вес в кг:')
            await state.set_state(Registration.waiting_for_weight)
        else:
            await message.answer('Введите ваш рост в см:')

    async def process_weight(self, message: types.Message, state: FSMContext):
        if message.text.strip().isnumeric():
            await state.update_data(weight=message.text.strip())
            await message.answer('Какую цель вы преследуете:', reply_markup=self.goal_menu)
            await state.set_state(Registration.waiting_for_goal)
        else:
            await message.answer('Введите ваш вес в кг:')

    async def process_goal(self, message: types.Message, state: FSMContext):
        if str(message.text.strip()) in ["Набрать вес", "Потерять вес", "Поддерживать вес"]:
            await state.update_data(goal=message.text.strip())
            await message.answer('Какой у вас уровень физической нагрузки:', reply_markup=self.activity_level_menu)
            await state.set_state(Registration.waiting_for_activity_level)
        else:
            await message.answer('Какую цель вы преследуете:', reply_markup=self.goal_menu)

    async def process_activity_level(self, message: types.Message, state: FSMContext):
        if str(message.text.strip()) in ["Высокий уровень", "Средний уровень", "Низкий уровень"]:
            await state.update_data(activity_level=message.text.strip())
            await message.answer('Назовите ваши пищевые аллергены:')
            await state.set_state(Registration.waiting_for_allergies)
        else:
            await message.answer('Какой у вас уровень физической нагрузки:', reply_markup=self.activity_level_menu)

    async def process_allergies(self, message: types.Message, state: FSMContext):
        await state.update_data(allergies=message.text.strip())
        await message.answer('Назовите ваш тип диеты:')
        await state.set_state(Registration.waiting_for_diet_type)

    async def process_diet_type(self, message: types.Message, state: FSMContext):
        diet_type = str(message.text.strip())

        data = await state.get_data()
        print('data')
        user_data = {'name': str(data['name']),
                     'age': int(data['age']),
                     'gender': str(data['gender']),
                     'height': int(data['height']),
                     'weight': int(data['weight']),
                     'goal': str(data['goal']),
                     'activity_level': str(data['activity_level']),
                     'allergies': str(data['allergies']),
                     'diet_type': diet_type}

        with self.db as db:
            chatid = message.chat.id
            user = db.get_user(str(chatid))

            if user is None:
                success = db.create_user(
                    user_id=str(chatid),
                    username=str(chatid)
                )

                if success:
                    user = db.get_user(str(chatid))

            if user:
                user.user_data = user_data

            else:
                logging.error(f"Не удалось получить или создать пользователя для chatid: {chatid}")
        await message.answer(
            #f'Регистрация завершена!\nИмя: {user_data['name']}\nВозраст: {user_data['age']}\nПол: {user_data['gender']}\nРост: {user_data['height']}\nВес: {user_data['weight']}\nЦель: {user_data['goal']}\nУровень активности: {user_data['activity_level']}\nАллергия: {user_data['allergies']}\nТип диеты: {user_data['diet_type']}', reply_markup=self.main_menu)
            f"Регистрация завершена!\nИмя: {user_data['name']}\nВозраст: {user_data['age']}\nПол: {user_data['gender']}\nРост: {user_data['height']}\nВес: {user_data['weight']}\nЦель: {user_data['goal']}\nУровень активности: {user_data['activity_level']}\nАллергия: {user_data['allergies']}\nТип диеты: {user_data['diet_type']}", reply_markup=self.main_menu)
        await state.clear()

    async def handle_main_menu(self, message: types.Message, state: FSMContext):
        if message.text == "Записать прием пищи":
            await message.answer("Выберите режим:", reply_markup=self.record_menu)
        if message.text == "Составить план питания":
            with self.db as db:
                user = db.get_user(str(message.chat.id))
            if user is None:
                await message.answer("Сначала зарегистрируйтесь\nДля регистрации введите /reg")
            else:
                await message.answer("Введите количество дней на которое вы хотите получить план питания")
                await state.set_state(Form.waiting_for_get_diet_plan)


    async def handle_record_menu(self, message: types.Message, state: FSMContext):
        if message.text == "Оценка калорий":
            await message.answer(
                "Пожалуйста, отправьте фото с едой для анализа.",
                reply_markup=ReplyKeyboardRemove()
            )
            await state.set_state(Form.waiting_for_food_photo)

        elif message.text == "Сканирование штрихкода":


            await message.answer(
                "Режим сканирования штрихкодов.\nОтправляйте фото штрихкодов\nНажмите 'Завершить сканирование' когда закончите.",
                reply_markup=self.exit_from_scanning
            )
            await state.set_state(Form.waiting_for_barcode_photo)
            await state.update_data(products=[])

        elif message.text == "Назад":
            await message.answer("Возвращаемся в главное меню.", reply_markup=self.main_menu)
            await state.clear()

    async def handle_photo(self, message: types.Message, state: FSMContext):
        current_state = await state.get_state()
        chat_id = message.chat.id
        photo = message.photo[-1]

        if current_state == Form.waiting_for_food_photo.state:
            text = await self.process_food_photo(photo, chat_id)
            await self.send_long_message(message, text, reply_markup=self.main_menu)
            await state.clear()

        elif current_state == Form.waiting_for_barcode_photo.state:
            await self.process_barcode_photo(photo, chat_id, message, state)

    async def invalid_input(self, message: types.Message, state: FSMContext):
        current_state = await state.get_state()

        if (current_state in (Form.waiting_for_food_photo.state, Form.waiting_for_barcode_photo.state)
                and message.content_type != "photo"
                and message.text != "Завершить сканирование"):
            await message.answer("Пожалуйста, отправьте фото.")

    async def process_food_photo(self, photo: types.PhotoSize, chatid: int) -> str:
        file_info = await self.bot.get_file(photo.file_id)
        data = await self.bot.download_file(file_info.file_path)
        tmp_path = f"./temp/{chatid}.jpg"

        async with aiofiles.open(tmp_path, "wb") as f:
            await f.write(data.getvalue())

        calorie = get_calories(self.llm, tmp_path)

        with self.db as db:
            user = db.get_user(str(chatid))

            if user is None:
                success = db.create_user(
                    user_id=str(chatid),
                    username=str(chatid)
                )

                if success:
                    user = db.get_user(str(chatid))

            if user:
                user.add_meal(datetime.now(), calorie)

            else:
                logging.error(f"Не удалось получить или создать пользователя для chatid: {chatid}")

        os.remove(tmp_path)
        return await self.format_calorie_result(calorie)

    async def process_barcode_photo(self, photo: types.PhotoSize, chatid: int, message: types.Message,
                                    state: FSMContext):
        tmp_path = f"./temp/{chatid}.jpg"

        try:
            file_info = await self.bot.get_file(photo.file_id)
            data = await self.bot.download_file(file_info.file_path)
            async with aiofiles.open(tmp_path, "wb") as f:
                await f.write(data.getvalue())

            image = Image.open(tmp_path)
            info = Barcode_decoding(image).call()
            os.remove(tmp_path)

            if "Ошибка" in info:
                await message.answer(f"Ошибка: {info['Ошибка']}")
                return

            await state.update_data(temp_product=info)
            await state.set_state(Form.waiting_for_product_grams)

            product_info_text = "\n".join(f"_{k}_: {v}" for k, v in info.items())
            await message.answer(product_info_text, parse_mode="Markdown")
            await message.answer("Введите количество продукта в граммах:")

        except Exception as e:
            logging.exception(f"Ошибка при обработке штрихкода: {e}")
            await message.answer("Произошла ошибка при обработке штрихкода")

    async def handle_product_grams_input(self, message: types.Message, state: FSMContext):
        try:
            txt = message.text
            if not(txt.isnumeric()):
                await message.answer("Пожалуйста, введите положительное число для веса.")
                return
            grams = float(txt)
            if grams <= 0:
                await message.answer("Пожалуйста, введите положительное число для веса.")
                return

            state_data = await state.get_data()
            logging.info(f"Полученные данные состояния: {state_data}")

            temp_product = state_data.get('temp_product')
            products = state_data.get('products', [])

            calorie = temp_product["Калории (на 100 г)"]
            all_calorie = grams / 100 * float(calorie)

            product_info = {
                'info': temp_product,
                'grams': grams,
                'calories': all_calorie
            }

            products.append(product_info)
            logging.info(f"Добавлен продукт: {product_info}")
            logging.info(f"Обновленный список продуктов: {products}")

            await state.update_data(products=products)
            await state.set_state(Form.waiting_for_barcode_photo)
            await message.answer(
                "Продукт добавлен!\n Отправьте следующий штрихкод или нажмите 'Завершить сканирование'", reply_markup=self.exit_from_scanning)

        except Exception as e:
            logging.error(f"Ошибка при обработке ввода грамм: {e}")
            await message.answer("Произошла ошибка при обработке вашего запроса. Попробуйте еще раз.", reply_markup=self.exit_from_scanning)

    async def finish_scanning(self, message: types.Message, state: FSMContext):
        logging.info("Начало метода finish_scanning")

        state_data = await state.get_data()
        logging.info(f"Полученные данные состояния: {state_data}")

        products = state_data.get('products', [])
        logging.info(f"Список продуктов: {products}")

        if not products:
            logging.info("Список продуктов пуст")
            await message.answer("Вы не отсканировали ни одного продукта.", reply_markup=self.main_menu)
            await state.clear()
            return

        try:
            report = ["📋 Итоговый список продуктов:"]
            total_calories = 0

            for p in products:
                logging.info(f"Обработка продукта: {p}")

                if isinstance(p, (int, float)):
                    total_calories += p
                    report.append(f"• Продукт: {p:.1f} ккал")

                else:
                    total_calories += p['calories']
                    report.append(
                        f"• {p['info']['Название']}: {p['grams']}г, {p['calories']:.1f} ккал"
                    )

            report.append(f"\n🔥 Общая калорийность: {total_calories:.1f} ккал")

            with self.db as db:
                user = db.get_user(str(message.chat.id))

                if user is None:
                    success = db.create_user(
                        user_id=str(message.chat.id),
                        username=str(message.chat.id)
                    )

                    if success:
                        user = db.get_user(str(message.chat.id))

                if user:
                    meal_data = {
                        'products': products,
                        'total_calories': total_calories,
                        'timestamp': datetime.now()
                    }
                    user.add_meal(datetime.now(), meal_data)
                    logging.info("ДАННЫЕ УСПЕШНО СОХРАНЕНЫ")

            await message.answer("\n".join(report), reply_markup=self.main_menu)

        except Exception as e:
            logging.error(f"Ошибка при формировании отчета: {e}")
            await message.answer("Произошла ошибка при формировании отчета.", reply_markup=self.main_menu)

        finally:
            await state.clear()

    async def get_diet_plan(self, message: types.Message, state: FSMContext):

        if message.text.strip().isnumeric() and int(message.text.strip()) > 0:
            days = int(message.text.strip())
            with self.db as db:
                user = db.get_user(str(message.chat.id))
                user_data = user.user_data
            user_data['days'] = days

            result = get_meal_plan(self.llm, user_data)


            for day in result["daily_plans"]:
                res: list[str] = []
                res.append(f"\nДень №{day['day_number']}:\n")
                meals = day["meals"]

                # Завтрак
                breakfast = next((m for m in meals if m["meal_type"] == "Завтрак"), None)
                if breakfast:
                    res.append(f"🌅 Завтрак: {breakfast['name']}\n")
                    res.append(
                        f"🔥 Калории: {breakfast['calories']} ккал, \n"
                        f"Б–{breakfast['protein']:.1f}г, \n"
                        f"Ж–{breakfast['fat']:.1f}г, \n"
                        f"У–{breakfast['carbs']:.1f}г\n\n"
                    )

                # Перекусы
                snacks = [m for m in meals if m["meal_type"] == "Перекус"]
                if len(snacks) >= 1:
                    s1 = snacks[0]
                    res.append(f"🍎 Перекус 1: {s1['name']}\n")
                    res.append(
                        f"🔥 Калории: {s1['calories']} ккал, \n"
                        f"Б–{s1['protein']:.1f}г, \n"
                        f"Ж–{s1['fat']:.1f}г, \n"
                        f"У–{s1['carbs']:.1f}г\n\n"
                    )
                if len(snacks) >= 2:
                    s2 = snacks[1]
                    res.append(f"🍐 Перекус 2: {s2['name']}\n")
                    res.append(
                        f"🔥 Калории: {s2['calories']} ккал, \n"
                        f"Б–{s2['protein']:.1f}г, \n"
                        f"Ж–{s2['fat']:.1f}г, \n"
                        f"У–{s2['carbs']:.1f}г\n\n"
                    )

                # Обед
                lunch = next((m for m in meals if m["meal_type"] == "Обед"), None)
                if lunch:
                    res.append(f"🍲 Обед: {lunch['name']}\n")
                    res.append(
                        f"🔥 Калории: {lunch['calories']} ккал, \n"
                        f"Б–{lunch['protein']:.1f}г, \n"
                        f"Ж–{lunch['fat']:.1f}г, \n"
                        f"У–{lunch['carbs']:.1f}г\n\n"
                    )

                # Ужин
                dinner = next((m for m in meals if m["meal_type"] == "Ужин"), None)
                if dinner:
                    res.append(f"🌙 Ужин: {dinner['name']}\n")
                    res.append(
                        f"🔥 Калории: {dinner['calories']} ккал, \n"
                        f"Б–{dinner['protein']:.1f}г, \n"
                        f"Ж–{dinner['fat']:.1f}г, \n"
                        f"У–{dinner['carbs']:.1f}г"
                    )

                await message.answer("".join(res), reply_markup=self.main_menu)
            await state.clear()
        else:
            await message.answer("Введите количество дней на которое вы хотите получить план питания")


    async def format_calorie_result(self, calorie: dict) -> str:
        lines = []
        lines.append("🍽️ *Общая информация о блюдах:*")
        lines.append(f"🔻 *Минимальная калорийность:* {calorie['min_calorie']} ккал")
        lines.append(f"🔺 *Максимальная калорийность:* {calorie['max_calorie']} ккал")
        lines.append(f"⭐ *Наиболее вероятная калорийность:* {calorie['likely_calorie']} ккал\n")

        for dish in calorie['dishes']:
            lines.append(f"🍲 *{dish['dish_name']}*")
            lines.append(f"_{dish['description']}_")
            lines.append(f"  • Минимум: {dish['min_calorie']} ккал")
            lines.append(f"  • Максимум: {dish['max_calorie']} ккал")
            lines.append(f"  • Вероятно: {dish['likely_calorie']} ккал")
            lines.append("  Состав:")

            for comp in dish['components']:
                lines.append(
                    f"    - {comp['component_name']}: "
                    f"{comp['min_calorie']}-{comp['max_calorie']} ккал "
                    f"(вероятно {comp['likely_calorie']})"
                )
                lines.append(f"      {comp['description']}")
            lines.append("")

        return '\n'.join(lines)

    async def send_long_message(
            self,
            message_obj: types.Message,
            text: str,
            parse_mode: str = "Markdown",
            reply_markup=None
    ):
        try:
            await message_obj.answer(text, parse_mode=parse_mode, reply_markup=reply_markup)

        except Exception:
            if len(text) <= 10:
                raise
            mid = len(text) // 2
            split_pos = text.rfind('\n', 0, mid)

            if split_pos == -1:
                split_pos = text.rfind(' ', 0, mid)

            if split_pos == -1:
                split_pos = mid

            part1 = text[:split_pos].rstrip()
            part2 = text[split_pos:]
            await self.send_long_message(message_obj, part1, parse_mode=parse_mode, reply_markup=reply_markup)
            await self.send_long_message(message_obj, part2, parse_mode=parse_mode, reply_markup=None)

    async def start(self):
        while(True):
            try:
                await self.dp.start_polling(self.bot)
            except:
                pass
