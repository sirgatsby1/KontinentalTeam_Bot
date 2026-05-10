import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ConversationHandler
from telegram.constants import ParseMode

from config import *
from database import db
from text import T
from keyboards import K

CAPTCHA, FORM_Q1, FORM_Q2, FORM_Q3, FORM_SUB = range(5)
CHECK_AMOUNT = 10
WITHDRAW_AMOUNT = 11
EDIT_TAG, EDIT_BIO = 12, 13
CLAN_CREATE_NAME = 14
ADM_SEARCH = 15
ADM_ADDUSDT, ADM_ADDCOINS, ADM_PCT = 16, 17, 18
ADM_BROADCAST = 19
ROULETTE_AMOUNT = 20

EMOJI_SETS = [
    {"ok": "🍎", "bad": ["🍋","🍇","🥕","🍊","🍓","🍒"]},
    {"ok": "🐱", "bad": ["🐶","🐸","🦊","🐼","🐨","🐯"]},
    {"ok": "⭐", "bad": ["🌙","☀️","🌈","💎","🔥","⚡"]},
    {"ok": "🎸", "bad": ["🎹","🥁","🎺","🎻","🎷","🎵"]},
]

def is_admin(uid):
    return uid in ADMIN_IDS

async def safe_edit(query, text, **kw):
    try:
        await query.message.edit_text(text, **kw)
    except:
        pass

async def notify_admins(context, text):
    for aid in ADMIN_IDS:
        try:
            await context.bot.send_message(aid, text, parse_mode=ParseMode.HTML)
        except:
            pass

# ═══════════════════════════════════════
# /start
# ═══════════════════════════════════════
async def start(update: Update, context):
    uid = update.effective_user.id
    user = db.get_user(uid)
    args = context.args

    if args and args[0].startswith('ref_'):
        ref_code = args[0].replace('ref_', '')
        ref_user = db.get_user_by_ref(ref_code)
        if ref_user and ref_user['user_id'] != uid and not user:
            context.user_data['ref_by'] = ref_user['user_id']
            await update.message.reply_text(
                f"🔗 Вы перешли по реферальной ссылке пользователя @{ref_user.get('username', ref_user['user_id'])}",
                parse_mode=ParseMode.HTML
            )

    if args and args[0].startswith('check_'):
        cid = args[0].replace('check_', '')
        check = db.get_check(cid)
        if check:
            db.add_check_event(cid, "page_open")
            creator = db.get_user(check['user_id'])
            if creator:
                db.add_coins(creator['user_id'], COIN_REWARDS['check_click'], 'Переход по чеку')
                try:
                    await context.bot.send_message(creator['user_id'], f"🔗 Переход по чеку {cid[:8]}...")
                except:
                    pass
            await update.message.reply_text(f"🔗 Чек: {check['amount']} USDT | {check['platform']}")
            return ConversationHandler.END
        await update.message.reply_text("❌ Чек не найден")
        return ConversationHandler.END

    if user and user['status'] == 'approved':
        return await show_menu(update, context)

    if user and user['status'] == 'rejected':
        await update.message.reply_text(T.ERRORS['rejected'])
        return ConversationHandler.END

    if db.get_application(uid):
        await update.message.reply_text(T.ERRORS['already'])
        return ConversationHandler.END

    eset = random.choice(EMOJI_SETS)
    correct = eset['ok']
    emojis = [correct] + eset['bad']
    random.shuffle(emojis)
    context.user_data['cap_ok'] = correct

    await update.message.reply_text(
        f"<b>🤖 Нажми {correct}:</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=K.captcha(emojis)
    )
    return CAPTCHA

async def captcha_check(update: Update, context):
    q = update.callback_query
    await q.answer()
    if q.data.replace('cap_', '') == context.user_data.get('cap_ok'):
        await q.message.delete()
        await q.message.chat.send_message(T.AFTER_CAPTCHA, parse_mode=ParseMode.HTML, reply_markup=K.submit())
    else:
        await q.message.delete()
        await q.message.chat.send_message("<b>❌ /start</b>", parse_mode=ParseMode.HTML)
    return ConversationHandler.END

# ═══════════════════════════════════════
# АНКЕТА
# ═══════════════════════════════════════
async def form_start(update: Update, context):
    q = update.callback_query
    await q.answer()
    await q.message.delete()
    msg = await q.message.chat.send_message(T.FORM_Q1, parse_mode=ParseMode.HTML)
    context.user_data['msg_id'] = msg.message_id
    return FORM_Q1

async def form_q1(update: Update, context):
    context.user_data['a1'] = update.message.text
    await update.message.delete()
    try: await context.bot.delete_message(update.effective_chat.id, context.user_data['msg_id'])
    except: pass
    msg = await update.message.chat.send_message(T.FORM_Q2, parse_mode=ParseMode.HTML)
    context.user_data['msg_id'] = msg.message_id
    return FORM_Q2

async def form_q2(update: Update, context):
    context.user_data['a2'] = update.message.text
    await update.message.delete()
    try: await context.bot.delete_message(update.effective_chat.id, context.user_data['msg_id'])
    except: pass
    msg = await update.message.chat.send_message(T.FORM_Q3, parse_mode=ParseMode.HTML)
    context.user_data['msg_id'] = msg.message_id
    return FORM_Q3

async def form_q3(update: Update, context):
    context.user_data['a3'] = update.message.text
    await update.message.delete()
    try: await context.bot.delete_message(update.effective_chat.id, context.user_data['msg_id'])
    except: pass
    await update.message.chat.send_message(
        "<b>📢 Подпишись на канал!</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=K.check_sub()
    )
    return FORM_SUB

async def form_sub_check(update: Update, context):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    try:
        member = await context.bot.get_chat_member(CHANNEL_ID, uid)
        if member.status in ["creator", "administrator", "member"]:
            await q.message.delete()
            answers = {
                "exp": context.user_data.get('a1', ''),
                "time": context.user_data.get('a2', ''),
                "info": context.user_data.get('a3', '')
            }
            db.add_application(uid, q.from_user.full_name, q.from_user.username, answers)
            for aid in ADMIN_IDS:
                try:
                    await context.bot.send_message(aid,
                        f"<b>📩 ЗАЯВКА!</b>\n👤 {q.from_user.full_name}\n🆔 <code>{uid}</code>\n📎 @{q.from_user.username or 'нет'}\n📝 Опыт: {answers['exp']}\n⏰ Время: {answers['time']}\n💬 О себе: {answers['info']}",
                        parse_mode=ParseMode.HTML, reply_markup=K.app_actions(uid))
                except: pass
            await q.message.chat.send_message(T.FORM_DONE, parse_mode=ParseMode.HTML)
            return ConversationHandler.END
        else:
            await q.answer("❌ Не подписан!", show_alert=True)
            return FORM_SUB
    except:
        await q.answer("❌ Ошибка", show_alert=True)
        return FORM_SUB

# ═══════════════════════════════════════
# МЕНЮ
# ═══════════════════════════════════════
async def show_menu(update: Update, context):
    uid = update.effective_user.id
    user = db.get_user(uid)
    if not user:
        ref = context.user_data.get('ref_by')
        user = db.create_user(uid, update.effective_user.full_name, update.effective_user.username, ref)
    txt = T.menu(user)
    kb = K.menu(user)
    if update.message:
        await update.message.reply_text(txt, parse_mode=ParseMode.HTML, reply_markup=kb)
    else:
        q = update.callback_query
        await q.answer()
        await q.message.edit_text(txt, parse_mode=ParseMode.HTML, reply_markup=kb)

# ═══════════════════════════════════════
# ОБРАБОТЧИК КНОПОК
# ═══════════════════════════════════════
async def menu_handler(update: Update, context):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    u = db.get_user(uid)
    d = q.data

    if d == "menu":
        return await show_menu(update, context)

    # Профиль
    elif d == "profile_edit":
        await safe_edit(q, T.profile_edit(u), parse_mode=ParseMode.HTML, reply_markup=K.profile_edit())

    elif d == "edit_tag":
        await safe_edit(q, "🏷 Введи новый тег:", reply_markup=K.back("profile_edit"))
        context.user_data['edit'] = 'tag'
        return EDIT_TAG

    elif d == "edit_bio":
        await safe_edit(q, "📝 Введи описание:", reply_markup=K.back("profile_edit"))
        context.user_data['edit'] = 'bio'
        return EDIT_BIO

    elif d == "edit_hide":
        new = 0 if u.get('hide_stats') else 1
        db.update_user(uid, {"hide_stats": new})
        await q.answer(f"{'Скрыта' if new else 'Видна'}!")
        return await q.message.edit_text(T.profile_edit(u), parse_mode=ParseMode.HTML, reply_markup=K.profile_edit())

    elif d == "profile_back":
        return await show_menu(update, context)

    # Чеки
    elif d == "check_start":
        await safe_edit(q, T.check_start(), parse_mode=ParseMode.HTML, reply_markup=K.check_platforms())

    elif d.startswith("check_plat_"):
        p = d.replace("check_plat_", "")
        context.user_data['check_platform'] = p
        await safe_edit(q, T.check_amount(p), parse_mode=ParseMode.HTML, reply_markup=K.back("check_start"))
        return CHECK_AMOUNT

    elif d == "my_checks":
        checks = db.get_user_checks(uid)
        await safe_edit(q, T.my_checks(checks), parse_mode=ParseMode.HTML, reply_markup=K.back("menu"))

    # Кошелёк
    elif d == "wallet":
        await safe_edit(q, T.wallet(u), parse_mode=ParseMode.HTML, reply_markup=K.wallet_menu())

    elif d == "wallet_back":
        return await show_menu(update, context)

    elif d == "daily":
        if db.claim_daily(uid):
            await q.answer(f"+{DAILY_COINS} 🪙!")
        else:
            await q.answer("Уже получал!")
        return await q.message.edit_text(T.wallet(u), parse_mode=ParseMode.HTML, reply_markup=K.wallet_menu())

    elif d == "history":
        txs = db.get_transactions(uid)
        await safe_edit(q, T.history(txs), parse_mode=ParseMode.HTML, reply_markup=K.back("wallet"))

    elif d == "withdraw":
        bal = u.get('balance_usdt', 0)
        await safe_edit(q,
            f"💸 <b>ВЫВОД</b>\n\nБаланс: <b>{bal:.2f} USDT</b>\nМин: <b>{MIN_WITHDRAWAL}</b>\n\nВведи сумму:",
            parse_mode=ParseMode.HTML, reply_markup=K.back("wallet"))
        return WITHDRAW_AMOUNT

    # Казино
    elif d == "casino":
        await safe_edit(q, T.CASINO, parse_mode=ParseMode.HTML, reply_markup=K.casino_menu())

    elif d == "casino_back":
        return await show_menu(update, context)

    elif d in ("casino_dice", "casino_slots"):
        game = "dice" if d == "casino_dice" else "slots"
        context.user_data['casino_game'] = game
        await safe_edit(q, f"🎯 Ставка ({game}):", reply_markup=K.casino_bet(game))

    elif d == "casino_roulette":
        context.user_data['casino_game'] = 'roulette'
        await safe_edit(q, "🎯 Выбери число или цвет:", reply_markup=K.roulette_bet())

    elif d.startswith("rnum_") or d.startswith("rcolor_"):
        context.user_data['roulette_bet'] = d
        await safe_edit(q, "💰 Введи сумму ставки:", reply_markup=K.back("casino"))
        return ROULETTE_AMOUNT

    elif d.startswith("bet_"):
        _, game, amt = d.split("_")
        amt = int(amt)
        coins = u.get('balance_coins', 0)
        if coins < amt:
            await q.answer("❌ Мало монет!", show_alert=True)
            return

        db.update_user(uid, {"balance_coins": coins - amt})

        if game == "dice":
            p, b = random.randint(1, 6), random.randint(1, 6)
            if p > b:
                win = amt * 2
                db.update_user(uid, {"balance_coins": coins - amt + win})
                await q.answer(f"🎲 {p} vs {b} | +{win} 🪙", show_alert=True)
            elif p == b:
                db.update_user(uid, {"balance_coins": coins})
                await q.answer(f"🤝 {p}={b} | 0", show_alert=True)
            else:
                await q.answer(f"🎲 {p} vs {b} | -{amt} 🪙", show_alert=True)

        elif game == "slots":
            s = [random.choice(["🍒","🍋","⭐","💎","7️⃣"]) for _ in range(3)]
            if len(set(s)) == 1:
                win = amt * 5
                db.update_user(uid, {"balance_coins": coins - amt + win})
                await q.answer(f"🎰 {' '.join(s)} | +{win} 🪙", show_alert=True)
            elif len(set(s)) == 2:
                win = int(amt * 1.5)
                db.update_user(uid, {"balance_coins": coins - amt + win})
                await q.answer(f"🎰 {' '.join(s)} | +{win} 🪙", show_alert=True)
            else:
                await q.answer(f"🎰 {' '.join(s)} | -{amt} 🪙", show_alert=True)

        return await show_menu(update, context)

    # Рефералы
    elif d == "ref_panel":
        await safe_edit(q, T.ref_panel(u), parse_mode=ParseMode.HTML, reply_markup=K.back("profile_edit"))

    # Полезная информация
    elif d == "useful":
        await safe_edit(q, T.USEFUL, parse_mode=ParseMode.HTML, reply_markup=K.useful())

    elif d == "useful_back":
        return await show_menu(update, context)

    elif d == "info_payments":
        await safe_edit(q, T.PAYMENTS_INFO, parse_mode=ParseMode.HTML, reply_markup=K.back("useful"))

    elif d in ("info_manual", "info_parser", "info_checker"):
        await safe_edit(q, "🔧 Раздел в разработке", reply_markup=K.back("useful"))

    # Кланы
    elif d == "clan":
        await safe_edit(q, T.clan_panel(u), parse_mode=ParseMode.HTML, reply_markup=K.clan_menu(u))

    elif d == "clan_back":
        return await show_menu(update, context)

    elif d == "clan_create":
        await safe_edit(q, "🏛 Введи название клана:", reply_markup=K.back("clan"))
        return CLAN_CREATE_NAME

    elif d == "clan_members":
        clan = db.get_clan(u.get('clan_id'))
        if clan:
            members = db.get_clan_members(clan['id'])
            txt = "<b>👥 УЧАСТНИКИ:</b>\n\n"
            for m in members:
                txt += f"├ @{m.get('username') or m['user_id']} | {m.get('total_earned', 0):.1f} USDT\n"
            await safe_edit(q, txt, parse_mode=ParseMode.HTML, reply_markup=K.back("clan"))

# ═══════════════════════════════════════
# СУММА ЧЕКА
# ═══════════════════════════════════════
async def check_amount(update: Update, context):
    uid = update.effective_user.id
    platform = context.user_data.get('check_platform', 'Heleket')
    try:
        amount = float(update.message.text.replace(',', '.'))
        if amount < CHECK_MIN:
            await update.message.reply_text(T.ERRORS['too_low'])
            return CHECK_AMOUNT
        if amount > CHECK_MAX:
            await update.message.reply_text(T.ERRORS['too_high'])
            return CHECK_AMOUNT
        check = db.create_check(uid, amount, platform)
        bot_name = (await context.bot.get_me()).username
        await update.message.reply_text(T.check_done(check, bot_name), parse_mode=ParseMode.HTML, reply_markup=K.check_done_menu())
        return ConversationHandler.END
    except ValueError:
        await update.message.reply_text(T.ERRORS['bad_amount'])
        return CHECK_AMOUNT

# ═══════════════════════════════════════
# СУММА ВЫВОДА
# ═══════════════════════════════════════
async def withdraw_amount(update: Update, context):
    uid = update.effective_user.id
    u = db.get_user(uid)
    try:
        amount = float(update.message.text.replace(',', '.'))
        if amount < MIN_WITHDRAWAL:
            await update.message.reply_text(T.ERRORS['min_withdraw'])
            return WITHDRAW_AMOUNT
        if amount > u.get('balance_usdt', 0):
            await update.message.reply_text(T.ERRORS['no_balance'])
            return WITHDRAW_AMOUNT
        db.add_withdrawal(uid, amount)
        db.update_user(uid, {"balance_usdt": u['balance_usdt'] - amount, "payments_count": u.get('payments_count',0) + 1})
        db.add_coins(uid, COIN_REWARDS['withdraw'], 'Вывод')
        await notify_admins(context, T.admin_withdraw(uid, u.get('full_name','?'), amount, u['balance_usdt'] - amount))
        await update.message.reply_text(f"✅ Заявка на {amount} USDT отправлена!", reply_markup=K.back("wallet"))
        return ConversationHandler.END
    except ValueError:
        await update.message.reply_text(T.ERRORS['bad_amount'])
        return WITHDRAW_AMOUNT

# ═══════════════════════════════════════
# РУЛЕТКА - СУММА
# ═══════════════════════════════════════
async def roulette_amount(update: Update, context):
    uid = update.effective_user.id
    u = db.get_user(uid)
    bet_type = context.user_data.get('roulette_bet', '')
    try:
        amt = int(update.message.text.strip())
        if amt < CASINO_MIN or amt > CASINO_MAX:
            await update.message.reply_text(f"❌ Ставка от {CASINO_MIN} до {CASINO_MAX}")
            return ROULETTE_AMOUNT
        if u.get('balance_coins', 0) < amt:
            await update.message.reply_text("❌ Мало монет!")
            return ROULETTE_AMOUNT

        db.update_user(uid, {"balance_coins": u['balance_coins'] - amt})
        number = random.randint(0, 36)
        red_numbers = {1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}
        color = "red" if number in red_numbers else ("black" if number != 0 else "zero")
        result_text = f"🎯 Выпало: {number} {'🔴' if color == 'red' else '⚫' if color == 'black' else '🟢'}"

        win = 0
        if bet_type.startswith("rnum_") and int(bet_type.replace("rnum_","")) == number:
            win = amt * 36
        elif bet_type == "rcolor_red" and color == "red":
            win = amt * 2
        elif bet_type == "rcolor_black" and color == "black":
            win = amt * 2

        if win > 0:
            db.update_user(uid, {"balance_coins": u['balance_coins'] - amt + win})
            await update.message.reply_text(f"{result_text}\n🎉 Выигрыш: +{win} 🪙", reply_markup=K.back("casino"))
        else:
            await update.message.reply_text(f"{result_text}\n😢 Проигрыш: -{amt} 🪙", reply_markup=K.back("casino"))
        return ConversationHandler.END
    except ValueError:
        await update.message.reply_text("❌ Введи число")
        return ROULETTE_AMOUNT

# ═══════════════════════════════════════
# ПРОФИЛЬ
# ═══════════════════════════════════════
async def edit_profile(update: Update, context):
    uid = update.effective_user.id
    what = context.user_data.get('edit')
    text = update.message.text.strip()
    if what == 'tag':
        db.update_user(uid, {"tag": text.replace('#','').upper()[:12]})
        await update.message.reply_text(f"✅ Тег: #{text.replace('#','').upper()[:12]}", reply_markup=K.back("profile_edit"))
    elif what == 'bio':
        db.update_user(uid, {"bio": text[:200]})
        await update.message.reply_text("✅ Био обновлено!", reply_markup=K.back("profile_edit"))
    context.user_data['edit'] = None
    return ConversationHandler.END

# ═══════════════════════════════════════
# КЛАН
# ═══════════════════════════════════════
async def clan_create(update: Update, context):
    name = update.message.text.strip()[:30]
    uid = update.effective_user.id
    if db.create_clan(name, uid):
        await update.message.reply_text(f"✅ Клан <b>{name}</b> создан!", parse_mode=ParseMode.HTML, reply_markup=K.back("clan"))
    else:
        await update.message.reply_text(f"❌ Нужно {CLAN_CREATE_COST} 🪙", reply_markup=K.back("clan"))
    return ConversationHandler.END

# ═══════════════════════════════════════
# АДМИНКА
# ═══════════════════════════════════════
async def admin_cmd(update: Update, context):
    if not is_admin(update.effective_user.id):
        return
    stats = db.get_stats()
    await update.message.reply_text(T.admin_panel(stats), parse_mode=ParseMode.HTML, reply_markup=K.admin())

async def admin_handler(update: Update, context):
    q = update.callback_query
    await q.answer()
    if not is_admin(q.from_user.id):
        return
    d = q.data

    if d == "adm_refresh":
        stats = db.get_stats()
        await q.message.edit_text(T.admin_panel(stats), parse_mode=ParseMode.HTML, reply_markup=K.admin())

    elif d == "adm_apps":
        apps = db.get_pending_apps()
        if apps:
            txt = "<b>📋 ЗАЯВКИ:</b>\n\n"
            for a in apps:
                txt += f"├ <code>{a['user_id']}</code> — {a['name']}\n├ Опыт: {a['answers'].get('exp','?')}\n├ Время: {a['answers'].get('time','?')}\n└ О себе: {a['answers'].get('info','?')}\n\n"
        else:
            txt = "📋 Нет заявок."
        await safe_edit(q, txt, parse_mode=ParseMode.HTML, reply_markup=K.back("adm_refresh"))

    elif d.startswith("adm_accept_"):
        uid = int(d.split("_")[2])
        app = db.get_application(uid)
        if app: db.create_user(uid, app['name'], app['username'])
        db.delete_application(uid)
        try: await context.bot.send_message(uid, T.APPROVED, parse_mode=ParseMode.HTML)
        except: pass
        await q.message.edit_text(f"✅ {uid} одобрен!")

    elif d.startswith("adm_reject_"):
        uid = int(d.split("_")[2])
        db.delete_application(uid)
        try: await context.bot.send_message(uid, T.REJECTED, parse_mode=ParseMode.HTML)
        except: pass
        await q.message.edit_text(f"❌ {uid} отклонён")

    elif d == "adm_users":
        users = db.get_all_users()
        txt = f"<b>👥 ПОЛЬЗОВАТЕЛИ ({len(users)}):</b>\n\n"
        for u in users[:30]:
            txt += f"├ <code>{u['user_id']}</code> {u['full_name'][:20]} | {u['balance_usdt']:.1f}$ | {u['balance_coins']}🪙\n"
        await safe_edit(q, txt, parse_mode=ParseMode.HTML, reply_markup=K.back("adm_refresh"))

    elif d == "adm_withdrawals":
        wds = db.get_pending_withdrawals()
        if wds:
            txt = "<b>💸 ВЫВОДЫ:</b>\n\n"
            for w in wds:
                txt += f"├ #{w['id']} <code>{w['user_id']}</code> {w.get('full_name','?')} — {w['amount']} USDT\n"
        else:
            txt = "💸 Нет заявок."
        await safe_edit(q, txt, parse_mode=ParseMode.HTML, reply_markup=K.back("adm_refresh"))

    elif d == "adm_search":
        await safe_edit(q, "🔍 ID:", reply_markup=K.back("adm_refresh"))
        return ADM_SEARCH

    elif d == "adm_broadcast":
        await safe_edit(q, "📢 Текст:", reply_markup=K.back("adm_refresh"))
        return ADM_BROADCAST

    elif d.startswith("adm_addusdt_"):
        uid = int(d.split("_")[2])
        context.user_data['adm_target'] = uid
        context.user_data['adm_state'] = 'usdt'
        await safe_edit(q, f"💰 Сумма USDT для <code>{uid}</code>:", parse_mode=ParseMode.HTML, reply_markup=K.back("adm_refresh"))
        return ADM_ADDUSDT

    elif d.startswith("adm_addcoins_"):
        uid = int(d.split("_")[2])
        context.user_data['adm_target'] = uid
        context.user_data['adm_state'] = 'coins'
        await safe_edit(q, f"🪙 Монет для <code>{uid}</code>:", parse_mode=ParseMode.HTML, reply_markup=K.back("adm_refresh"))
        return ADM_ADDCOINS

    elif d.startswith("adm_setpct_"):
        uid = int(d.split("_")[2])
        context.user_data['adm_target'] = uid
        context.user_data['adm_state'] = 'pct'
        await safe_edit(q, f"📊 Новый % для <code>{uid}</code>:", parse_mode=ParseMode.HTML, reply_markup=K.back("adm_refresh"))
        return ADM_PCT

async def adm_search_user(update: Update, context):
    try:
        uid = int(update.message.text.strip())
        u = db.get_user(uid)
        if u:
            txt = f"<b>👤 {u['full_name']}</b>\n🆔 <code>{uid}</code>\n🏷 #{u.get('tag','?')}\n💰 {u['balance_usdt']:.2f} | 🪙 {u['balance_coins']}\n📊 {u['percent']}%"
            await update.message.reply_text(txt, parse_mode=ParseMode.HTML, reply_markup=K.user_actions(uid))
        else:
            await update.message.reply_text("❌ Не найден", reply_markup=K.back("adm_refresh"))
    except:
        await update.message.reply_text("❌ ID число")
    return ConversationHandler.END

async def adm_add_value(update: Update, context):
    uid = context.user_data.get('adm_target')
    what = context.user_data.get('adm_state')
    txt = update.message.text.strip()
    try:
        val = float(txt)
        u = db.get_user(uid)
        if what == 'usdt':
            db.update_user(uid, {"balance_usdt": u['balance_usdt'] + val})
            db.add_transaction(uid, "admin_add", "usdt", val, "Админ")
            await update.message.reply_text(f"✅ +{val} USDT", reply_markup=K.back("adm_refresh"))
        elif what == 'coins':
            db.update_user(uid, {"balance_coins": u['balance_coins'] + int(val)})
            db.add_transaction(uid, "admin_add", "coins", int(val), "Админ")
            await update.message.reply_text(f"✅ +{int(val)} 🪙", reply_markup=K.back("adm_refresh"))
        elif what == 'pct':
            db.update_user(uid, {"percent": int(val)})
            await update.message.reply_text(f"✅ % изменён на {int(val)}", reply_markup=K.back("adm_refresh"))
    except ValueError:
        await update.message.reply_text("❌ Число!")
    context.user_data['adm_target'] = None
    context.user_data['adm_state'] = None
    return ConversationHandler.END

async def adm_broadcast_msg(update: Update, context):
    text = update.message.text
    users = [u for u in db.get_all_users() if u.get('status') == 'approved']
    sent = 0
    for u in users:
        try:
            await context.bot.send_message(u['user_id'], text, parse_mode=ParseMode.HTML)
            sent += 1
        except: pass
    await update.message.reply_text(f"📢 {sent}/{len(users)}", reply_markup=K.back("adm_refresh"))
    return ConversationHandler.END

# ═══════════════════════════════════════
# ЗАПУСК
# ═══════════════════════════════════════
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={CAPTCHA: [CallbackQueryHandler(captcha_check, "cap_")]}, fallbacks=[]))

    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(form_start, "start_form")],
        states={
            FORM_Q1: [MessageHandler(filters.TEXT & ~filters.COMMAND, form_q1)],
            FORM_Q2: [MessageHandler(filters.TEXT & ~filters.COMMAND, form_q2)],
            FORM_Q3: [MessageHandler(filters.TEXT & ~filters.COMMAND, form_q3)],
            FORM_SUB: [CallbackQueryHandler(form_sub_check, "check_sub")]
        }, fallbacks=[]))

    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(menu_handler, "check_plat_")],
        states={CHECK_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, check_amount)]},
        fallbacks=[CallbackQueryHandler(menu_handler, "menu")]))

    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(menu_handler, "withdraw")],
        states={WITHDRAW_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, withdraw_amount)]},
        fallbacks=[CallbackQueryHandler(menu_handler, "wallet")]))

    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(menu_handler, "edit_tag"), CallbackQueryHandler(menu_handler, "edit_bio")],
        states={
            EDIT_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_profile)],
            EDIT_BIO: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_profile)]
        }, fallbacks=[CallbackQueryHandler(menu_handler, "profile_edit")]))

    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(menu_handler, "rnum_"), CallbackQueryHandler(menu_handler, "rcolor_")],
        states={ROULETTE_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, roulette_amount)]},
        fallbacks=[CallbackQueryHandler(menu_handler, "casino")]))

    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(menu_handler, "clan_create")],
        states={CLAN_CREATE_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, clan_create)]},
        fallbacks=[CallbackQueryHandler(menu_handler, "clan")]))

    app.add_handler(CommandHandler("admin", admin_cmd))

    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_handler, "adm_search")],
        states={ADM_SEARCH: [MessageHandler(filters.TEXT & ~filters.COMMAND, adm_search_user)]}, fallbacks=[]))

    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_handler, "adm_broadcast")],
        states={ADM_BROADCAST: [MessageHandler(filters.TEXT & ~filters.COMMAND, adm_broadcast_msg)]}, fallbacks=[]))

    app.add_handler(ConversationHandler(
        entry_points=[
            CallbackQueryHandler(admin_handler, "adm_addusdt_"),
            CallbackQueryHandler(admin_handler, "adm_addcoins_"),
            CallbackQueryHandler(admin_handler, "adm_setpct_")
        ],
        states={
            ADM_ADDUSDT: [MessageHandler(filters.TEXT & ~filters.COMMAND, adm_add_value)],
            ADM_ADDCOINS: [MessageHandler(filters.TEXT & ~filters.COMMAND, adm_add_value)],
            ADM_PCT: [MessageHandler(filters.TEXT & ~filters.COMMAND, adm_add_value)]
        }, fallbacks=[]))

    app.add_handler(CallbackQueryHandler(menu_handler, pattern="^(menu|profile_edit|edit_tag|edit_bio|edit_hide|profile_back|check_start|my_checks|wallet|wallet_back|daily|history|withdraw|casino|casino_back|casino_dice|casino_slots|casino_roulette|bet_|ref_panel|useful|useful_back|info_|clan|clan_back|clan_create|clan_members)$"))
    app.add_handler(CallbackQueryHandler(admin_handler, pattern="^adm_"))

    print("KONTINENTAL TEAM BOT v7.0 — ЗАПУЩЕН")
    app.run_polling()

if __name__ == "__main__":
    main()