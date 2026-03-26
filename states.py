from aiogram.fsm.state import State, StatesGroup

class Register(StatesGroup):
    waiting_phone = State()

class SellFlow(StatesGroup):
    waiting_category = State()
    waiting_photos = State()
    waiting_description = State()
    waiting_template_field = State()
    waiting_payment = State()
