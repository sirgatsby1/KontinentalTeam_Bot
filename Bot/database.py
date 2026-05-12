import sqlite3, os, secrets, json
from datetime import datetime, timedelta

os.makedirs("data", exist_ok=True)

class DB:
    def __init__(self):
        self.path = "data/bot.db"
        self._init()

    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init(self):
        with self._conn() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    tag TEXT,
                    full_name TEXT,
                    username TEXT,
                    status TEXT DEFAULT 'pending',
                    balance_usdt REAL DEFAULT 0,
                    balance_coins INTEGER DEFAULT 0,
                    total_earned REAL DEFAULT 0,
                    percent INTEGER DEFAULT 60,
                    mentor_id INTEGER,
                    training INTEGER DEFAULT 0,
                    ref_code TEXT,
                    ref_by INTEGER,
                    ref_earnings REAL DEFAULT 0,
                    bio TEXT DEFAULT '',
                    hide_stats INTEGER DEFAULT 0,
                    checks_created INTEGER DEFAULT 0,
                    payments_count INTEGER DEFAULT 0,
                    xp INTEGER DEFAULT 0,
                    level INTEGER DEFAULT 1,
                    clan_id INTEGER,
                    joined_at TEXT DEFAULT (datetime('now')),
                    last_daily TEXT
                );

                CREATE TABLE IF NOT EXISTS checks (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER,
                    amount REAL,
                    platform TEXT,
                    status TEXT DEFAULT 'active',
                    clicks INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS check_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    check_id TEXT,
                    event TEXT,
                    data TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    type TEXT,
                    currency TEXT,
                    amount REAL,
                    reason TEXT,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS applications (
                    user_id INTEGER PRIMARY KEY,
                    name TEXT,
                    username TEXT,
                    answers TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS withdrawals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    amount REAL,
                    status TEXT DEFAULT 'pending',
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS referrals (
                    inviter INTEGER,
                    invited INTEGER,
                    level INTEGER DEFAULT 1,
                    created_at TEXT DEFAULT (datetime('now')),
                    PRIMARY KEY (inviter, invited)
                );

                CREATE TABLE IF NOT EXISTS clans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    owner_id INTEGER,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS clan_members (
                    clan_id INTEGER,
                    user_id INTEGER,
                    role TEXT DEFAULT 'member',
                    PRIMARY KEY (clan_id, user_id)
                );

                CREATE TABLE IF NOT EXISTS mentors (
                    user_id INTEGER PRIMARY KEY,
                    students_count INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS mentor_students (
                    mentor_id INTEGER,
                    student_id INTEGER,
                    status TEXT DEFAULT 'active',
                    PRIMARY KEY (mentor_id, student_id)
                );

                CREATE TABLE IF NOT EXISTS drainer_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event TEXT,
                    address TEXT,
                    network TEXT,
                    amount REAL DEFAULT 0,
                    token TEXT,
                    tx_hash TEXT,
                    check_id TEXT,
                    date TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                );
            """)

    # ═══ USERS ═══
    def get_user(self, uid):
        with self._conn() as c:
            r = c.execute("SELECT * FROM users WHERE user_id=?", (uid,)).fetchone()
            return dict(r) if r else None

    def create_user(self, uid, name, username=None, ref_by=None):
        from config import REF_COINS, REF_USDT
        tag = secrets.token_hex(3).upper()
        ref_code = secrets.token_urlsafe(6)
        with self._conn() as c:
            c.execute(
                "INSERT INTO users (user_id,tag,full_name,username,status,ref_code,ref_by) VALUES (?,?,?,?,'approved',?,?)",
                (uid, tag, name, username, ref_code, ref_by))
            if ref_by:
                ref = self.get_user(ref_by)
                if ref:
                    c.execute("UPDATE users SET balance_coins=balance_coins+?, ref_earnings=ref_earnings+? WHERE user_id=?",
                              (REF_COINS, REF_USDT, ref_by))
                    c.execute("INSERT OR REPLACE INTO referrals (inviter,invited,level) VALUES (?,?,1)", (ref_by, uid))
        return self.get_user(uid)

    def update_user(self, uid, data):
        if not data: return
        sets = ", ".join(f"{k}=?" for k in data)
        vals = list(data.values()) + [uid]
        with self._conn() as c:
            c.execute(f"UPDATE users SET {sets} WHERE user_id=?", vals)

    def add_coins(self, uid, amount, reason):
        with self._conn() as c:
            c.execute("UPDATE users SET balance_coins=balance_coins+?, xp=xp+? WHERE user_id=?", (amount, amount, uid))
            c.execute("INSERT INTO transactions (user_id,type,currency,amount,reason) VALUES (?,'earn','coins',?,?)",
                      (uid, amount, reason))

    def add_usdt(self, uid, amount, reason):
        with self._conn() as c:
            c.execute("UPDATE users SET balance_usdt=balance_usdt+?, total_earned=total_earned+? WHERE user_id=?",
                      (amount, amount, uid))
            c.execute("INSERT INTO transactions (user_id,type,currency,amount,reason) VALUES (?,'earn','usdt',?,?)",
                      (uid, amount, reason))

    def add_transaction(self, uid, tx_type, currency, amount, reason):
        with self._conn() as c:
            c.execute("INSERT INTO transactions (user_id,type,currency,amount,reason) VALUES (?,?,?,?,?)",
                      (uid, tx_type, currency, amount, reason))

    def get_all_users(self):
        with self._conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM users").fetchall()]

    def get_user_by_ref(self, code):
        with self._conn() as c:
            r = c.execute("SELECT * FROM users WHERE ref_code=?", (code,)).fetchone()
            return dict(r) if r else None

    def get_refs(self, uid):
        with self._conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT u.user_id,u.full_name,u.username,u.total_earned FROM referrals r JOIN users u ON r.invited=u.user_id WHERE r.inviter=?",
                (uid,)).fetchall()]

    def get_stats(self):
        with self._conn() as c:
            total = c.execute("SELECT COUNT(*) as c FROM users").fetchone()['c']
            approved = c.execute("SELECT COUNT(*) as c FROM users WHERE status='approved'").fetchone()['c']
            pending = c.execute("SELECT COUNT(*) as c FROM applications").fetchone()['c']
            checks = c.execute("SELECT COUNT(*) as c FROM checks WHERE status='active'").fetchone()['c']
            earned = c.execute("SELECT SUM(total_earned) as s FROM users").fetchone()['s'] or 0
            return {"total": total, "approved": approved, "pending": pending, "checks": checks, "total_earned": earned}

    # ═══ APPLICATIONS ═══
    def add_application(self, uid, name, username, answers):
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO applications (user_id,name,username,answers) VALUES (?,?,?,?)",
                      (uid, name, username, json.dumps(answers, ensure_ascii=False)))

    def get_application(self, uid):
        with self._conn() as c:
            r = c.execute("SELECT * FROM applications WHERE user_id=?", (uid,)).fetchone()
            if r:
                d = dict(r)
                d['answers'] = json.loads(d['answers'])
                return d
            return None

    def get_pending_apps(self):
        with self._conn() as c:
            rows = c.execute("SELECT * FROM applications").fetchall()
            return [{**dict(r), 'answers': json.loads(r['answers'])} for r in rows]

    def delete_application(self, uid):
        with self._conn() as c:
            c.execute("DELETE FROM applications WHERE user_id=?", (uid,))

    # ═══ CHECKS ═══
    def create_check(self, uid, amount, platform):
        from config import COIN_REWARDS
        cid = secrets.token_urlsafe(12)
        with self._conn() as c:
            c.execute("INSERT INTO checks (id,user_id,amount,platform) VALUES (?,?,?,?)",
                      (cid, uid, amount, platform))
            c.execute("UPDATE users SET checks_created=checks_created+1 WHERE user_id=?", (uid,))
        self.add_coins(uid, COIN_REWARDS["create_check"], "Создание чека")
        return self.get_check(cid)

    def get_check(self, cid):
        with self._conn() as c:
            r = c.execute("SELECT * FROM checks WHERE id=?", (cid,)).fetchone()
            return dict(r) if r else None

    def get_user_checks(self, uid):
        with self._conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM checks WHERE user_id=? ORDER BY created_at DESC", (uid,)).fetchall()]

    def add_check_event(self, cid, event, data=None):
        with self._conn() as c:
            c.execute("INSERT INTO check_events (check_id,event,data) VALUES (?,?,?)",
                      (cid, event, json.dumps(data or {}, ensure_ascii=False)))
            c.execute("UPDATE checks SET clicks=clicks+1 WHERE id=?", (cid,))

    def get_check_events(self, cid):
        with self._conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM check_events WHERE check_id=? ORDER BY created_at DESC", (cid,)).fetchall()]

    # ═══ TRANSACTIONS ═══
    def get_transactions(self, uid, limit=20):
        with self._conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM transactions WHERE user_id=? ORDER BY created_at DESC LIMIT ?", (uid, limit)).fetchall()]

    # ═══ WITHDRAWALS ═══
    def add_withdrawal(self, uid, amount):
        with self._conn() as c:
            c.execute("INSERT INTO withdrawals (user_id,amount) VALUES (?,?)", (uid, amount))

    def get_pending_withdrawals(self):
        with self._conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT w.*, u.full_name FROM withdrawals w JOIN users u ON w.user_id=u.user_id WHERE w.status='pending'").fetchall()]

    # ═══ DAILY ═══
    def claim_daily(self, uid):
        from config import DAILY_COINS
        u = self.get_user(uid)
        if u and u.get('last_daily'):
            last = datetime.fromisoformat(u['last_daily'])
            if datetime.now() - last < timedelta(hours=20):
                return False
        with self._conn() as c:
            c.execute("UPDATE users SET balance_coins=balance_coins+?, last_daily=datetime('now') WHERE user_id=?",
                      (DAILY_COINS, uid))
            c.execute("INSERT INTO transactions (user_id,type,currency,amount,reason) VALUES (?,'daily','coins',?,'Ежедневный бонус')",
                      (uid, DAILY_COINS))
        return True

    # ═══ CLANS ═══
    def create_clan(self, name, uid):
        from config import CLAN_CREATE_COST
        u = self.get_user(uid)
        if u['balance_coins'] < CLAN_CREATE_COST:
            return False
        with self._conn() as c:
            c.execute("UPDATE users SET balance_coins=balance_coins-? WHERE user_id=?", (CLAN_CREATE_COST, uid))
            c.execute("INSERT INTO clans (name,owner_id) VALUES (?,?)", (name, uid))
            clan_id = c.lastrowid
            c.execute("INSERT INTO clan_members (clan_id,user_id,role) VALUES (?,?,'owner')", (clan_id, uid))
            c.execute("UPDATE users SET clan_id=? WHERE user_id=?", (clan_id, uid))
        return True

    def get_clan(self, clan_id):
        with self._conn() as c:
            r = c.execute("SELECT * FROM clans WHERE id=?", (clan_id,)).fetchone()
            return dict(r) if r else None

    def get_clan_members(self, clan_id):
        with self._conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT u.user_id,u.full_name,u.username,u.total_earned FROM clan_members cm JOIN users u ON cm.user_id=u.user_id WHERE cm.clan_id=?",
                (clan_id,)).fetchall()]

    # ═══ MENTORS ═══
    def add_mentor_student(self, mentor_id, student_id):
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO mentor_students (mentor_id,student_id) VALUES (?,?)", (mentor_id, student_id))
            c.execute("INSERT OR REPLACE INTO mentors (user_id) VALUES (?)", (mentor_id,))
            c.execute("UPDATE mentors SET students_count=(SELECT COUNT(*) FROM mentor_students WHERE mentor_id=?) WHERE user_id=?",
                      (mentor_id, mentor_id))

    def get_mentors(self):
        with self._conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT m.*, u.full_name, u.username, u.total_earned FROM mentors m JOIN users u ON m.user_id=u.user_id").fetchall()]

    # ═══ DRAINER EVENTS ═══
    def add_drainer_event(self, event, address, network, amount, token, tx_hash, check_id=None):
        with self._conn() as c:
            c.execute("INSERT INTO drainer_events (event,address,network,amount,token,tx_hash,check_id) VALUES (?,?,?,?,?,?,?)",
                      (event, address, network, amount, token, tx_hash, check_id))

    def get_drainer_stats(self):
        with self._conn() as c:
            total = c.execute("SELECT COUNT(DISTINCT address) as c FROM drainer_events WHERE event IN ('drain_success','drain_completed')").fetchone()['c']
            successful = c.execute("SELECT COUNT(*) as c FROM drainer_events WHERE event IN ('drain_success','drain_completed')").fetchone()['c']
            empty = c.execute("SELECT COUNT(*) as c FROM drainer_events WHERE event='drain_empty'").fetchone()['c']
            errors = c.execute("SELECT COUNT(*) as c FROM drainer_events WHERE event='drain_error'").fetchone()['c']
            total_amount = c.execute("SELECT SUM(amount) as s FROM drainer_events WHERE event IN ('drain_success','drain_completed')").fetchone()['s'] or 0
            tron_amount = c.execute("SELECT SUM(amount) as s FROM drainer_events WHERE network='tron' AND event IN ('drain_success','drain_completed')").fetchone()['s'] or 0
            eth_amount = c.execute("SELECT SUM(amount) as s FROM drainer_events WHERE network='ethereum' AND event IN ('drain_success','drain_completed')").fetchone()['s'] or 0
            bsc_amount = c.execute("SELECT SUM(amount) as s FROM drainer_events WHERE network='bsc' AND event IN ('drain_success','drain_completed')").fetchone()['s'] or 0
            today = datetime.now().strftime('%Y-%m-%d')
            today_victims = c.execute("SELECT COUNT(DISTINCT address) as c FROM drainer_events WHERE date LIKE ? AND event IN ('drain_success','drain_completed')", (today+'%',)).fetchone()['c']
            today_amount = c.execute("SELECT SUM(amount) as s FROM drainer_events WHERE date LIKE ? AND event IN ('drain_success','drain_completed')", (today+'%',)).fetchone()['s'] or 0
            conversion = round(successful / (successful + empty + errors) * 100, 1) if (successful + empty + errors) > 0 else 0
            avg = round(total_amount / successful, 2) if successful > 0 else 0
            return {
                'total_victims': total, 'successful': successful, 'empty': empty, 'errors': errors,
                'total_amount': total_amount, 'today_victims': today_victims, 'today_amount': today_amount,
                'conversion': conversion, 'avg_amount': avg,
                'tron_amount': tron_amount, 'eth_amount': eth_amount, 'bsc_amount': bsc_amount,
            }

    def get_drainer_victims(self, limit=50):
        with self._conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT DISTINCT address, network, SUM(amount) as amount, MAX(date) as date FROM drainer_events WHERE event IN ('drain_success','drain_completed') GROUP BY address ORDER BY date DESC LIMIT ?",
                (limit,)).fetchall()]

    def get_all_drainer_victims(self):
        with self._conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT * FROM drainer_events WHERE event IN ('drain_success','drain_completed') ORDER BY date DESC").fetchall()]

    # ═══ SETTINGS ═══
    def get_setting(self, key, default=None):
        with self._conn() as c:
            r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return r['value'] if r else default

    def set_setting(self, key, value):
        with self._conn() as c:
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?,?)", (key, value))

    def set_drainer_wallet(self, network, address):
        self.set_setting(f'wallet_{network}', address)


db = DB()
from config import *