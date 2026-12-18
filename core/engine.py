from core.entities import VoteType, VOTES, PRINCE, PRINCESS, vote_by_key
from core.responses import Response, Button, UserEvent
from core.service import VotingService
from core.state import StateStore
from DataBase.mainDB import UserDB

class BotEngine:
    """Единое ядро. Возвращает list[Response] — адаптеры их отрисовывают."""
    def __init__(self, db: UserDB, admin_ids: set[int] | None = None):
        self.db = db
        self.svc = VotingService(db)
        self.state = StateStore()
        self.admins = admin_ids or set()

    # ---------- helpers ----------
    def _main_kb(self): return Response(keyboard="main") if self.svc.voting_enabled() else Response(keyboard="main_off")

    def handle(self, ev: UserEvent) -> list[Response]:
        # callback'и
        if ev.data is not None:
            return self._on_callback(ev)
        # текстовые команды/кнопки
        return self._on_text(ev)

    # ---------- текст ----------
    def _on_text(self, ev: UserEvent) -> list[Response]:
        uid, t = ev.user_id, (ev.text or "").strip()
        st = self.state.get(uid)

        # FSM регистрации
        if st.get("step"):
            return self._reg_step(ev, st)

        if t == "/start":
            self.db.add_user(uid)
            return [Response(
                "👋 Дорогие участники! Предлагаю принять участие в голосовании за звание принца и принцессы бала.\n\n"
                "<b>📋 Основные функции:</b>\n1. 📝 Пройдите регистрацию\n2. 🗳️ Голосуйте за участников\n"
                "3. 🔄 /reset_my_votes — изменить выбор",
                keyboard="main")]

        if t == "/reset_my_votes":
            self.db.reset_user_votes(uid)
            return [Response("✅ Ваши голоса успешно аннулированы!")]

        if t == "/delete_my_account":
            return self._delete_self(uid)

        if t == "📝 Регистрация":
            u = self.db.get_user(uid)
            if u and u.get("fio"):
                return [Response(f"✅ Вы уже зарегистрированы как: {u['fio']}")]
            self.state.set(uid, step="fio")
            return [Response("Введите ваше ФИО:")]

        if t == "🗳️ Проголосовать":
            if not self.svc.is_registered(uid):
                return [Response("❌ Сначала зарегистрируйтесь!")]
            return self._hub(uid)

        # админ-команды
        if t.startswith("/admin_comand_") and uid in self.admins:
            return self._admin(uid, t)

        return []

    # ---------- регистрация ----------
    def _reg_step(self, ev: UserEvent, st: dict) -> list[Response]:
        uid, step, t = ev.user_id, st["step"], (ev.text or "")
        if step == "fio":
            self.state.set(uid, fio=t, step="description")
            return [Response("Введите описание о себе:")]
        if step == "description":
            self.state.set(uid, description=t, step="gender")
            return [Response("Выберите ваш пол:", keyboard="gender")]
        if step == "gender" and ev.data and ev.data.startswith("gender_"):
            self.state.set(uid, gender=ev.data.endswith("male"), step="photo")
            return [Response("Отправьте вашу фотографию:", edit=True)]
        if step == "photo":
            if not ev.photo:
                return [Response("Пожалуйста, отправьте фотографию!")]
            d = self.state.get(uid); self.state.clear(uid)
            ok = self.db.update_user(uid, fio=d.get("fio"), description=d.get("description",""),
                                     gender=d.get("gender", True), photo_id=ev.photo)
            return [Response("✅ Регистрация завершена!" if ok else "❌ Ошибка при регистрации.")]
        return []

    # ---------- голосование ----------
    def _hub(self, uid: int) -> list[Response]:
        if self.svc.all_voted(uid):
            u = self.db.get_user(uid)
            lines = ["✅ Вы уже проголосовали за принца и принцессу!\n\n📊 Ваши голоса:"]
            for v in VOTES:
                tid = u.get(v.source)
                if tid and (t := self.db.get_user(int(tid))):
                    lines.append(f"{v.icon} За {v.title.lower()}: {t['fio']}")
            return [Response("\n".join(lines))]
        status = "\n".join(
            f"{v.icon} Голос {v.button.lower()}: "
            f"{'✅ Проголосовано' if self.svc.has_voted(uid, v) else '❌ Не голосовал'}" for v in VOTES)
        btns = [[Button(v.button, f"vote_{'prince' if v.for_prince else 'princess'}")]
                for v in VOTES if not self.svc.has_voted(uid, v)]
        return [Response("Выберите за кого хотите проголосовать:\n\n" + status, buttons=btns)]

    def _candidates(self, uid, vote: VoteType) -> list[Response]:
        if self.svc.has_voted(uid, vote):
            return [Response(f"❌ Вы уже проголосовали за {vote.title.lower()}!", alert=True)]
        cands = self.svc.candidates(uid, vote)
        if not cands:
            return [Response(f"❌ Пока нет участников-{vote.title.lower()}ов!", alert=True)]
        key = "prince" if vote.for_prince else "princess"
        btns = [[Button(f"{vote.icon} {u['fio']} (Голосов: {u['vote_count']})", f"show_{key}_{u['id']}")]
                for u in cands]
        btns.append([Button("⬅️ Назад", "back_to_voting_menu")])
        return [Response(f"Выберите {vote.title.lower()} для просмотра:", buttons=btns, edit=True)]

    def _details(self, uid, vote: VoteType, target_id: int) -> list[Response]:
        target = self.db.get_user(target_id)
        if not target:
            return [Response("❌ Пользователь не найден!", alert=True)]
        key = "prince" if vote.for_prince else "princess"
        caption = (f"{vote.icon} <b>{vote.title}: {target['fio']}</b>\n\n"
                   f"📝 <b>О себе:</b>\n{target['description']}\n\n❤️ Голосов: {target['vote_count']}")
        btns = []
        if not self.svc.has_voted(uid, vote):
            btns.append([Button(f"✅ Проголосовать за {vote.title.lower()}", f"vote_{key}_{target_id}")])
        btns.append([Button(f"⬅️ К списку {vote.title.lower()}ов", f"vote_{key}")])
        btns.append([Button("🏠 В меню голосования", "back_to_voting_menu")])
        return [Response(caption, photo=target["photo_id"], buttons=btns, edit=True)]

    def _do_vote(self, uid, vote: VoteType, target_id: int) -> list[Response]:
        if not self.svc.vote(uid, target_id, vote):
            return [Response("❌ Не удалось проголосовать.", alert=True)]
        target = self.db.get_user(target_id)
        caption = (f"✅ Вы успешно проголосовали за {vote.title.lower()} <b>{target['fio']}</b>!\n\n"
                   f"{vote.icon} <b>{vote.title}: {target['fio']}</b>\n\n"
                   f"📝 <b>О себе:</b>\n{target['description']}\n\n❤️ Голосов: {target['vote_count']}")
        other = PRINCESS if vote is PRINCE else PRINCE
        ok = "prince" if other.for_prince else "princess"
        btns = [[Button(other.button, f"vote_{ok}")],
                [Button("🏠 В меню голосования", "back_to_voting_menu")]]
        return [Response(caption, buttons=btns, edit=True)]

    def _on_callback(self, ev: UserEvent) -> list[Response]:
        uid, d = ev.user_id, ev.data
        # регистрация (выбор пола)
        if self.state.get(uid).get("step") == "gender" and d.startswith("gender_"):
            return self._reg_step(ev, self.state.get(uid))
        if d == "back_to_voting_menu":
            return self._hub(uid)
        if d in {"vote_prince", "vote_princess"}:
            return self._candidates(uid, vote_by_key(d.split("_")[1]))
        if d.startswith("show_"):
            _, key, tid = d.split("_")
            return self._details(uid, vote_by_key(key), int(tid))
        if d.startswith("vote_") and d.count("_") == 2:
            _, key, tid = d.split("_")
            return self._do_vote(uid, vote_by_key(key), int(tid))
        # админ-удаление
        if d.startswith("delete_") and uid in self.admins:
            return self._admin_callback(uid, d)
        return []

    # ---------- админ ----------
    def _delete_self(self, uid: int) -> list[Response]:
        user = self.db.get_user(uid)
        voters = self.svc.voters_of(uid)
        if not self.db.delete_user(uid):
            return [Response("❌ Не удалось удалить аккаунт.")]
        out = [Response("✅ Ваш аккаунт успешно удалён!")]
        for v in voters:
            out.append(Response(f"⚠️ Пользователь <b>{user['fio']}</b> удален. Ваш голос аннулирован.",
                                alert=True))
        return out

    def _admin(self, uid, t) -> list[Response]:
        if t == "/admin_comand_get_state":
            return self._stats()
        if t == "/admin_comand_reset_votes":
            self.db.reset_votes(); return [Response("✅ Все голоса сброшены!")]
        if t == "/admin_comand_start_voting":
            self.svc.set_voting(True)
            return [Response("✅ Голосование началось!"),
                    Response("🎉 Голосование началось! Нажмите '🗳️ Проголосовать' в меню.", keyboard="main")]
        if t == "/admin_comand_stop_voting":
            self.svc.set_voting(False)
            return [Response("✅ Голосование завершено!"), *self._stats()]
        if t == "/admin_comand_delete_user":
            users = self.db.get_all_users()
            if not users:
                return [Response("❌ Нет пользователей для удаления.")]
            btns = [[Button(f"{'👨' if u['gender'] else '👩'} {u['fio']}", f"delete_show_user_{u['id']}")]
                    for u in users]
            return [Response("Выберите пользователя для удаления:", buttons=btns)]
        return []

    def _stats(self) -> list[Response]:
        users = self.db.get_all_users()
        if not users:
            return [Response("❌ Нет данных для статистики.")]
        lines = []
        for v in VOTES:
            group = sorted((u for u in users if bool(u["gender"]) == v.for_prince),
                           key=lambda x: x["vote_count"], reverse=True)
            lines.append(f"\n{v.icon} <b>СТАТИСТИКА ПО {v.title.upper()}АМ</b>\n")
            if group:
                for i, u in enumerate(group, 1):
                    crown = v.icon if i == 1 and u["vote_count"] > 0 else "👤"
                    lines.append(f"{i}. {crown} <b>{u['fio']}</b>: {u['vote_count']} голосов")
            else:
                lines.append(f"❌ Нет зарегистрированных {v.title.lower()}ов")
        lines.append(f"\n📊 <b>ОБЩАЯ СТАТИСТИКА:</b>\n👥 Всего участников: {len(users)}")
        return [Response("\n".join(lines))]

    def _admin_callback(self, uid, d) -> list[Response]:
        if d.startswith("delete_show_user_"):
            tid = int(d.split("_")[3]); u = self.db.get_user(tid)
            if not u: return [Response("❌ Пользователь не найден!", alert=True)]
            cap = (f"{'👨' if u['gender'] else '👩'} <b>{u['fio']}</b>\n\n"
                   f"📝 <b>О себе:</b>\n{u['description']}\n\n❤️ Голосов: {u['vote_count']}")
            btns = [[Button("🗑️ Удалить пользователя", f"delete_confirm_{tid}")],
                    [Button("⬅️ Назад к списку", "delete_back_to_list")]]
            return [Response(cap, photo=u["photo_id"], buttons=btns, edit=True)]
        if d.startswith("delete_confirm_"):
            tid = int(d.split("_")[2]); u = self.db.get_user(tid)
            if not u: return [Response("❌ Пользователь не найден!", alert=True)]
            voters = self.svc.voters_of(tid)
            if not self.db.delete_user(tid):
                return [Response("❌ Не удалось удалить пользователя.", alert=True)]
            out = [Response(f"✅ Пользователь <b>{u['fio']}</b> успешно удален!", edit=True)]
            out.append(Response("❌ Ваш аккаунт был удален администратором."))
            for v in voters:
                out.append(Response(f"⚠️ Пользователь <b>{u['fio']}</b>, за которого вы голосовали, "
                                    f"был удален. Ваш голос аннулирован."))
            return out
        if d == "delete_back_to_list":
            users = self.db.get_all_users()
            if not users: return [Response("❌ Нет пользователей для удаления.")]
            btns = [[Button(f"{'👨' if u['gender'] else '👩'} {u['fio']}", f"delete_show_user_{u['id']}")]
                    for u in users]
            return [Response("Выберите пользователя для удаления:", buttons=btns, edit=True)]
        return []