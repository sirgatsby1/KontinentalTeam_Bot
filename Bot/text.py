from config import *
from database import db

class T:
    @staticmethod
    def menu(user):
        refs = len(db.get_refs(user['user_id']))
        clan = db.get_clan(user.get('clan_id')) if user.get('clan_id') else None
        mentor = None
        if user.get('mentor_id'):
            m = db.get_user(user['mentor_id'])
            if m: mentor = f"@{m.get('username', m['user_id'])}"
        lvl = LEVELS.get(user.get('level', 1), LEVELS[1])
        return f"""
<b>👤 {user.get('full_name', 'Пользователь')}</b>
🏷 <b>Тег:</b> <code>#{user.get('tag','?')}</code>
📊 <b>Уровень:</b> {lvl['name']} (+{lvl['bonus']}%)

<b>💰 Кошельки:</b>
├ <b>USDT:</b> {user.get('balance_usdt',0):.2f}
├ <b>Coin:</b> 🪙{user.get('balance_coins',0)}
└ <b>Процент выплаты:</b> {user.get('percent',DEFAULT_PERCENT)}%

<b>📈 Статистика:</b>
├ <b>Заработано:</b> {user.get('total_earned',0):.2f} USDT
├ <b>Чеков создано:</b> {user.get('checks_created',0)}
├ <b>Выплачено:</b> {user.get('payments_count',0)}
└ <b>Рефералов:</b> {refs}

🥋 <b>Клан:</b> {clan['name'] if clan else '❌'}
👨‍🏫 <b>Наставник:</b> {mentor or '❌'}
"""

    AFTER_CAPTCHA = "<b>🪄 {user['full_name']} - Добро пожаловать в официальный бот топ-7 команды по Европе Kontinental Team! \n\n"
    "❗ Команда открылась недавно - Мы принимаем без опыта, но так не долго). Заполняй анкету!</b>"
    FORM_Q1 = "<b>📝 Расскажи подробно о своем опыте в других командах если он был.</b>"
    FORM_Q2 = "<b>⏰ Сколько времени готов уделять работе//день?</b>"
    FORM_Q3 = "<b>📊 Оцени свой уровень (0/10) и расскажи о себе.</b>"
    FORM_DONE = "<b>✅ Заявка отправлена! Ожидай решения модерации. </b>\n\n"
    "Рассматриваем не более чем в течении 24-x/ч"
    APPROVED = "<b>🎉 Твоя заявка была одобрена модерацией, ты в команде!\n\n" 
    "Жми /start</b>"
    REJECTED = "<b>❌ Заявка отклонена.</b>"

    @staticmethod
    def profile_edit(user):
        refs = len(db.get_refs(user['user_id']))
        return f"""
<b>⚙️ ПРОФИЛЬ</b>

👤 {user.get('full_name', '?')}
🏷 Тег: <code>#{user.get('tag','?')}</code>
📝 Био: {user.get('bio') or 'Не задано'}
👁 Статистика: {'Скрыта' if user.get('hide_stats') else 'Видна'}
👥 Рефералов: <b>{refs}</b>
"""

    @staticmethod
    def check_start():
        return f"<b>📝 СОЗДАНИЕ ЧЕКА</b>\n\nВыбери платформу для создания личной ссылки.\n\n Лимит: {CHECK_MIN} – {CHECK_MAX} USDT"

    @staticmethod
    def check_amount(p):
        return f"<b>📝 {p}</b>\n\nВведи сумму USDT:"

    @staticmethod
    def check_done(c, bot):
        return f"""
<b>✅ ЧЕК СОЗДАН</b>
├ {c['platform']} | {c['amount']} USDT
└ ID: <code>{c['id']}</code>
🔗 <code>https://t.me/{bot}?start=check_{c['id']}</code>
⏳ {CHECK_EXPIRE_HOURS}ч
"""

    @staticmethod
    def my_checks(checks):
        if not checks: return "<b>📝 Нет чеков.</b>"
        t = "<b>📝 ВАШИ ЧЕКИ:</b>\n\n"
        for c in checks[:15]:
            s = "🟢" if c['status'] == 'active' else "🔴"
            t += f"{s} {c['id'][:8]}... | {c['amount']} USDT | 👁{c.get('clicks',0)}\n"
        return t

    @staticmethod
    def wallet(user):
        return f"<b>💰 КОШЕЛЁК</b>\n├ USDT: <b>{user.get('balance_usdt',0):.2f}</b>\n├ Монет: <b>{user.get('balance_coins',0)}</b>"

    @staticmethod
    def history(txs):
        if not txs: return "<b>📊 Пусто.</b>"
        t = "<b>📊 ОПЕРАЦИИ:</b>\n\n"
        for tx in txs[:20]:
            c = "🪙" if tx['currency'] == 'coins' else "💵"
            t += f"{c} {tx['type']}: {tx['amount']:+.2f} — {tx['reason']}\n"
        return t

    CASINO = "<b>🤖 AI-АССИСТЕНТ</b>\n\nВ разработке.."

    @staticmethod
    def ref_panel(user):
        refs = db.get_refs(user['user_id'])
        code = user.get('ref_code','')
        return f"""
<b>👥 РЕФЕРАЛЫ</b>

🔗 Твоя ссылка:
<code>https://t.me/KontinentalTeam_Bot?start=ref_{code}</code>

👤 Приглашено: <b>{len(refs)}</b>
💰 Заработано: <b>{user.get('ref_earnings',0):.2f} USDT</b>
🎁 Бонус за друга: {REF_COINS} 🪙 + {REF_USDT} USDT
"""

    TOOLS = "<b>🔧 ИНСТРУМЕНТЫ</b>\n\nВыбери раздел:"
    AI = "<b>🤖 AI-АССИСТЕНТ</b>\n\nВ разработке.."
    MENTORS = "<b>👨‍🏫 НАСТАВНИКИ</b>\n\nВ разработке.."

    PAYMENTS_INFO = f"<b>💰 ВЫПЛАТЫ</b>\n├ Мин. вывод: {MIN_WITHDRAWAL} USDT\n├ Процент: {DEFAULT_PERCENT}%\n└ Пн и Чт — обработка"

    @staticmethod
    def clan_panel(user):
        clan = db.get_clan(user.get('clan_id')) if user.get('clan_id') else None
        if clan:
            m = db.get_clan_members(clan['id'])
            return f"<b>🏛 КЛАН: {clan['name']}</b>\n├ Участников: {len(m)}\n└ ID: {clan['id']}"
        return f"<b>🏛 КЛАНЫ</b>\n\nСоздать клан: {CLAN_CREATE_COST} 🪙"

    @staticmethod
    def admin_panel(s):
        return f"<b>👑 АДМИН</b>\n\n├ Юзеров: {s['total']}\n├ Активных: {s['approved']}\n├ Заявок: {s['pending']}\n├ Чеков: {s['checks']}\n└ Заработано: {s['total_earned']:.2f} USDT"

    @staticmethod
    def admin_withdraw(uid, name, amount, bal):
        return f"<b>💸 ВЫВОД</b>\n\n👤 {name}\n🆔 <code>{uid}</code>\n💰 {amount} USDT\n💳 Остаток: {bal:.2f} USDT"

    ERRORS = {
        "not_approved": "❌ Не принят.",
        "already": "✅ Заявка уже рассматривается.",
        "rejected": "❌ Отклонено.",
        "bad_amount": "❌ Введи число.",
        "too_low": f"❌ Мин: {CHECK_MIN} USDT.",
        "too_high": f"❌ Макс: {CHECK_MAX} USDT.",
        "no_balance": "❌ Недостаточно.",
        "min_withdraw": f"❌ Мин вывод: {MIN_WITHDRAWAL} USDT.",
    }