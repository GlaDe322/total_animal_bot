from aiogram import types, Dispatcher
from quiz_data import QUESTIONS, RESULTS
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup

class Quiz(StatesGroup):
    answering = State()

def register_handlers(dp: Dispatcher):

    @dp.message_handler(commands=["start"])
    async def start_cmd(message: types.Message, state: FSMContext):
        await state.finish()
        await state.update_data(current_q=0, scores={})
        await message.answer("Привет! 🐾 Давай узнаем, какое у тебя тотемное животное!")
        await send_question(message.chat.id, dp.bot, 0, state)

    async def send_question(chat_id, bot, q_index, state):
        data = await state.get_data()
        if q_index >= len(QUESTIONS):
            return await show_result(chat_id, bot, data["scores"])
        question = QUESTIONS[q_index]
        markup = types.InlineKeyboardMarkup()
        for a in question["answers"]:
            markup.add(types.InlineKeyboardButton(a["text"], callback_data=a["animal"]))
        await bot.send_message(chat_id, question["question"], reply_markup=markup)
        await state.update_data(current_q=q_index)

    @dp.callback_query_handler(lambda c: c.data in RESULTS)
    async def handle_answer(callback: types.CallbackQuery, state: FSMContext):
        data = await state.get_data()
        animal = callback.data
        scores = data.get("scores", {})
        scores[animal] = scores.get(animal, 0) + 1
        q_index = data.get("current_q", 0) + 1
        await state.update_data(scores=scores, current_q=q_index)
        await callback.answer()
        await send_question(callback.message.chat.id, callback.bot, q_index, state)

    async def show_result(chat_id, bot, scores):
        if not scores:
            await bot.send_message(chat_id, "Похоже, ты не ответил на вопросы. Попробуем снова?")
            return
        animal = max(scores, key=scores.get)
        result = RESULTS[animal]
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            types.InlineKeyboardButton("Узнать об опеке", url="https://moscowzoo.ru/my-zoo/animals-care/"),
            types.InlineKeyboardButton("Поделиться", url=f"https://t.me/share/url?url=Моё%20тотемное%20животное%20—%20{animal}")
        )
        keyboard.add(types.InlineKeyboardButton("Пройти ещё раз", callback_data="restart"))
        with open(result["image"], 'rb') as photo:
            await bot.send_photo(chat_id, photo=photo, caption=f"{result['title']}\n{result['description']}", reply_markup=keyboard)

    @dp.callback_query_handler(lambda c: c.data == "restart")
    async def restart(callback: types.CallbackQuery, state: FSMContext):
        await state.finish()
        await state.update_data(current_q=0, scores={})
        await callback.answer("Начнём заново!")
        await send_question(callback.message.chat.id, callback.bot, 0, state)

    @dp.message_handler(commands=["feedback"])
    async def feedback_cmd(message: types.Message):
        await message.answer("Вы можете отправить нам письмо 📧 на zoo@example.com или написать сюда в Telegram.")

    @dp.message_handler(commands=["contact"])
    async def contact_cmd(message: types.Message, state: FSMContext):
        data = await state.get_data()
        scores = data.get("scores", {})
        animal = max(scores, key=scores.get) if scores else "неизвестно"
        await message.answer(f"Ваш результат — {animal}. Мы передали это сотруднику! Свяжитесь: +7-999-999-99-99")
