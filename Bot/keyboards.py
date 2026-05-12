from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from config import *

class K:
    @staticmethod
    def captcha(emojis):
        kb, row = [], []
        for i, e in enumerate(emojis):
            row.append(InlineKeyboardButton(e, callback_data=f"cap_{e}"))
            if (i+1) % 3 == 0:
                kb.append(row)
                row = []
        if row: kb.append(row)
        return InlineKeyboardMarkup(kb)

    @staticmethod
    def submit():
        return InlineKeyboardMarkup([[
            InlineKeyboardButton("🪄 Подать заявку", callback_data="start_form")
        ]])

    @staticmethod
    def check_sub():
        return InlineKeyboardMarkup([
            [InlineKeyboardButton(f"📢 {CHANNEL_NAME}", url=CHANNEL_URL)],
            [InlineKeyboardButton("✅ Я подписался", callback_data="check_sub")]
        ])

    # ═══ ГЛАВНОЕ МЕНЮ ═══
    @staticmethod
    def menu(user):
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("👤 Профиль", callback_data="profile_edit")],
            [InlineKeyboardButton("📝 Создать чек", callback_data="check_start"),
             InlineKeyboardButton("📋 Мои чеки", callback_data="my_checks")],
            [InlineKeyboardButton("💰 Кошелёк", callback_data="wallet"),
             InlineKeyboardButton("🎰 Казино", callback_data="casino")],
            [InlineKeyboardButton("🪄 Инструменты", callback_data="tools"),
             InlineKeyboardButton("🤖 AI-ассистент", callback_data="ai")],
            [InlineKeyboardButton("👨‍🏫 Наставники", callback_data="mentors"),
             InlineKeyboardButton("🥋 Кланы", callback_data="clan")],
        ])

    @staticmethod
    def back(cb="menu"):
        return InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 Назад", callback_data=cb)
        ]])

    # ═══ ПРОФИЛЬ ═══
    @staticmethod
    def profile_edit():
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("🏷 Изменить тег", callback_data="edit_tag")],
            [InlineKeyboardButton("📝 Изменить био", callback_data="edit_bio")],
            [InlineKeyboardButton("👁 Скрыть статистику", callback_data="edit_hide")],
            [InlineKeyboardButton("👥 Рефералы", callback_data="ref_panel")],
            [InlineKeyboardButton("🔙 Назад", callback_data="menu")],
        ])

    # ═══ ЧЕКИ ═══
    @staticmethod
    def check_platforms():
        kb = [[InlineKeyboardButton(p, callback_data=f"check_plat_{p}")] for p in CHECK_PLATFORMS]
        kb.append([InlineKeyboardButton("🔙 Отмена", callback_data="menu")])
        return InlineKeyboardMarkup(kb)

    @staticmethod
    def check_done_menu():
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("📋 Мои чеки", callback_data="my_checks")],
            [InlineKeyboardButton("📝 Создать ещё", callback_data="check_start")],
            [InlineKeyboardButton("🔙 В меню", callback_data="menu")],
        ])

    # ═══ КОШЕЛЁК ═══
    @staticmethod
    def wallet_menu():
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("💸 Вывести USDT", callback_data="withdraw")],
            [InlineKeyboardButton("🎁 Ежедневный бонус", callback_data="daily")],
            [InlineKeyboardButton("📊 История", callback_data="history")],
            [InlineKeyboardButton("🔙 Назад", callback_data="menu")],
        ])

    # ═══ КАЗИНО ═══
    @staticmethod
    def casino_menu():
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("🎲 Дайс", callback_data="casino_dice"),
             InlineKeyboardButton("🎰 Слоты", callback_data="casino_slots")],
            [InlineKeyboardButton("🎯 Рулетка", callback_data="casino_roulette")],
            [InlineKeyboardButton("🔙 Назад", callback_data="menu")],
        ])

    @staticmethod
    def casino_bet(game):
        kb = []
        for a in [1, 5, 10, 50, 100]:
            kb.append([InlineKeyboardButton(f" {a} 🪙", callback_data=f"bet_{game}_{a}")])
        kb.append([InlineKeyboardButton("🔙 Назад", callback_data="casino")])
        return InlineKeyboardMarkup(kb)

    @staticmethod
    def roulette_bet():
        kb = [
            [InlineKeyboardButton(f"{n}", callback_data=f"rnum_{n}") for n in range(0, 37, 6)],
            [InlineKeyboardButton("🔴 Красное", callback_data="rcolor_red"),
             InlineKeyboardButton("⚫ Чёрное", callback_data="rcolor_black")],
            [InlineKeyboardButton("🔢 0", callback_data="rnum_0")],
            [InlineKeyboardButton("🔙 Назад", callback_data="casino")],
        ]
        return InlineKeyboardMarkup(kb)

    # ═══ ИНСТРУМЕНТЫ ═══
    @staticmethod
    def tools():
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("📢 Канал", url=CHANNEL_URL)],
            [InlineKeyboardButton("💬 Чат", url="https://t.me/+70ih-z2MlbdiZjIx"),
             InlineKeyboardButton("💰 Выплаты", callback_data="info_payments")],
            [InlineKeyboardButton("📖 Мануал", callback_data="info_manual"),
             InlineKeyboardButton("🎓 Инструктаж", callback_data="training")],
            [InlineKeyboardButton("🔧 Парсер", callback_data="info_parser"),
             InlineKeyboardButton("✅ Чекер", callback_data="info_checker")],
            [InlineKeyboardButton("🔙 Назад", callback_data="menu")],
        ])

    # ═══ КЛАНЫ ═══
    @staticmethod
    def clan_menu(user):
        if user.get('clan_id'):
            return InlineKeyboardMarkup([
                [InlineKeyboardButton("👥 Участники", callback_data="clan_members")],
                [InlineKeyboardButton("🔙 Назад", callback_data="menu")],
            ])
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("🏛 Создать клан", callback_data="clan_create")],
            [InlineKeyboardButton("🔙 Назад", callback_data="menu")],
        ])

    # ═══ АДМИНКА ═══
    @staticmethod
    def admin():
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("📋 Заявки", callback_data="adm_apps")],
            [InlineKeyboardButton("👥 Пользователи", callback_data="adm_users")],
            [InlineKeyboardButton("💸 Выводы", callback_data="adm_withdrawals")],
            [InlineKeyboardButton("🔍 Поиск", callback_data="adm_search")],
            [InlineKeyboardButton("📢 Рассылка", callback_data="adm_broadcast")],
            [InlineKeyboardButton("🔄 Обновить", callback_data="adm_refresh")],
        ])

    @staticmethod
    def app_actions(uid):
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Принять", callback_data=f"adm_accept_{uid}"),
             InlineKeyboardButton("❌ Отклонить", callback_data=f"adm_reject_{uid}")]
        ])

    @staticmethod
    def user_actions(uid):
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("💰 +USDT", callback_data=f"adm_addusdt_{uid}"),
             InlineKeyboardButton("🪙 +Монеты", callback_data=f"adm_addcoins_{uid}")],
            [InlineKeyboardButton("📊 Изменить %", callback_data=f"adm_setpct_{uid}")],
            
        ])
    