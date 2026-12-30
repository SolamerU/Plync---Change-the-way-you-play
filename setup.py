import re
import threading
import tkinter as tk

from config import EXIT_PIN_LEN, hash_secret, protect, save_config, unprotect
from i18n import LANGS, set_lang, t
from mailer import send_test
from sounds import play_sound
from theme import (ACCENT, BAD, CARD, ENTRY_BG, GOOD, HOVER, PANEL, SUB, TEXT, F, center, label,
                   make_button, make_entry)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
LAST = 4    # 완료 화면의 단계 번호 (0: 언어, 1: 비밀번호, 2: 이메일, 3: 규칙, 4: 완료)


class SetupWizard:
    """첫 실행 때 한 번만 나오는 초기 설정. 이후에는 '초기 설정 다시 하기'(비밀번호 필요)로만 다시 열 수 있다."""

    def __init__(self, root, cfg, on_done=None, reset=False):
        self.root, self.cfg, self.on_done, self.reset = root, cfg, on_done, reset
        self.step = 0
        self.win = tk.Toplevel(root)
        self.win.configure(bg=PANEL)
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)
        self.win.protocol("WM_DELETE_WINDOW", self._close)
        w = self.win
        self.v = {
            "lang": tk.StringVar(master=w, value=cfg.get("language", "ko")),
            "exit1": tk.StringVar(master=w), "exit2": tk.StringVar(master=w),
            "rst1": tk.StringVar(master=w), "rst2": tk.StringVar(master=w),
            "mail_on": tk.BooleanVar(master=w, value=bool(cfg.get("email_enabled")) if reset else True),
            "to": tk.StringVar(master=w, value=cfg.get("email_to", "")),
            "user": tk.StringVar(master=w, value=cfg.get("smtp_user", "")),
            "pw": tk.StringVar(master=w),
            "max_play": tk.StringVar(master=w, value=str(cfg.get("max_play_min", 120))),
            "min_rest": tk.StringVar(master=w, value=str(cfg.get("min_rest_min", 10))),
        }
        self.body = tk.Frame(w, bg=PANEL)
        self.body.pack(fill="both", expand=True, padx=30, pady=(20, 6))
        self.nav = tk.Frame(w, bg=PANEL)
        self.nav.pack(fill="x", padx=30, pady=(0, 22))
        self.mail_result = None
        self.render()
        center(w, 620, 720)
        try:
            w.grab_set()
        except tk.TclError:
            pass

    # ---------- 화면 그리기 ----------
    def render(self):
        self.win.title(t("su_title"))
        for frame in (self.body, self.nav):
            for child in frame.winfo_children():
                child.destroy()
        if self.step < LAST:
            label(self.body, t("su_step", i=self.step + 1, n=LAST), bg=PANEL).pack(anchor="w")
        [self._s_lang, self._s_security, self._s_mail, self._s_rules, self._s_done][self.step]()
        if self.step < LAST:
            self.msg = label(self.body, "", bg=PANEL, fg=BAD, wraplength=550, justify="left")
            self.msg.pack(anchor="w", pady=(10, 0))
        self._nav()

    def _head(self, text):
        label(self.body, text, bg=PANEL, fg=TEXT, size=16, bold=True).pack(anchor="w", pady=(10, 8))

    def _field(self, text, var, show=None):
        label(self.body, text, bg=PANEL).pack(anchor="w", pady=(10, 2))
        make_entry(self.body, width=34, show=show, var=var).pack(anchor="w", ipady=5)

    def _note(self, text):
        label(self.body, text, bg=PANEL, wraplength=550, justify="left").pack(anchor="w", pady=(14, 0))

    def _s_lang(self):
        self._head(t("su_lang_h"))
        for code, name in LANGS:
            tk.Radiobutton(self.body, text=name, value=code, variable=self.v["lang"], indicatoron=False,
                           command=self._on_lang, font=F(12), bg=CARD, fg=TEXT, selectcolor=ACCENT,
                           activebackground=HOVER[CARD], activeforeground=TEXT, relief="flat", bd=0,
                           pady=10, cursor="hand2").pack(fill="x", pady=4)

    def _s_security(self):
        self._head(t("su_sec_h"))
        self._field(t("su_exit_pw", n=EXIT_PIN_LEN), self.v["exit1"], show="•")
        self._field(t("su_exit_pw2"), self.v["exit2"], show="•")
        self._field(t("su_reset_pw"), self.v["rst1"], show="•")
        self._field(t("su_reset_pw2"), self.v["rst2"], show="•")
        self._note(t("su_sec_note"))

    def _s_mail(self):
        self._head(t("su_mail_h"))
        tk.Checkbutton(self.body, text=t("su_mail_use"), variable=self.v["mail_on"], font=F(11), fg=TEXT,
                       bg=PANEL, selectcolor=ENTRY_BG, activebackground=PANEL, activeforeground=TEXT,
                       cursor="hand2").pack(anchor="w", pady=(4, 0))
        self._field(t("su_mail_to"), self.v["to"])
        self._field(t("su_mail_user"), self.v["user"])
        self._field(t("su_mail_pass"), self.v["pw"], show="•")
        if self.cfg.get("smtp_pass"):
            label(self.body, t("su_mail_keep"), bg=PANEL, size=9).pack(anchor="w")
        r = tk.Frame(self.body, bg=PANEL)
        r.pack(fill="x", pady=(12, 0))
        make_button(r, t("su_mail_test"), self._test_mail, kind="card").pack(side="left")
        self.mail_result = label(r, "", bg=PANEL, wraplength=330, justify="left")
        self.mail_result.pack(side="left", padx=12)
        self._note(t("su_mail_note"))

    def _s_rules(self):
        self._head(t("su_rules_h"))
        self._field(t("su_max_play"), self.v["max_play"])
        self._field(t("su_min_rest"), self.v["min_rest"])
        self._note(t("su_rules_note"))

    def _s_done(self):
        label(self.body, t("su_done"), bg=PANEL, fg=TEXT, size=22, bold=True,
              justify="center", wraplength=540).pack(expand=True)

    def _nav(self):
        if self.step == LAST:
            make_button(self.nav, t("su_start"), self._finish).pack(side="right")
            return
        if self.step > 0:
            make_button(self.nav, t("su_back"), self._back, kind="secondary").pack(side="left")
        make_button(self.nav, t("su_finish") if self.step == LAST - 1 else t("su_next"),
                    self._next).pack(side="right")

    # ---------- 동작 ----------
    def _on_lang(self):
        play_sound("click")
        set_lang(self.v["lang"].get())
        self.render()

    def _back(self):
        self.step -= 1
        self.render()

    def _next(self):
        err = self._validate()
        if err:
            play_sound("error")
            self.msg.config(text=err)
            return
        if self.step == LAST - 1:
            self._apply()
        self.step += 1
        self.render()

    def _validate(self):
        v = self.v
        if self.step == 1:
            e1, e2, r1, r2 = (v[k].get() for k in ("exit1", "exit2", "rst1", "rst2"))
            if not (e1.isascii() and e1.isdigit() and len(e1) == EXIT_PIN_LEN):
                return t("su_e_pin", n=EXIT_PIN_LEN)
            if e1 != e2 or r1 != r2:
                return t("su_e_mismatch")
            if len(r1) < 6:
                return t("su_e_reset_len")
            if r1 == e1:
                return t("su_e_same")
        elif self.step == 2 and v["mail_on"].get():
            if not (EMAIL_RE.match(v["to"].get().strip()) and EMAIL_RE.match(v["user"].get().strip())):
                return t("su_e_mail")
            if not v["pw"].get().strip() and not self.cfg.get("smtp_pass"):
                return t("su_e_apppass")
        elif self.step == 3:
            for key in ("max_play", "min_rest"):
                text = v[key].get().strip()
                if not (text.isascii() and text.isdigit() and int(text) >= 1):
                    return t("e_num")
        return None

    def _apply(self):
        c, v = self.cfg, self.v
        c["language"] = v["lang"].get()
        set_lang(c["language"])
        c["exit_pw"] = hash_secret(v["exit1"].get())
        c["reset_pw"] = hash_secret(v["rst1"].get())
        on = bool(v["mail_on"].get())
        c["email_enabled"] = on
        if on:
            c["email_to"] = v["to"].get().strip()
            c["smtp_user"] = v["user"].get().strip()
            pw = v["pw"].get().replace(" ", "").strip()    # 구글 앱 비밀번호는 4자씩 공백이 섞여 있다
            if pw:
                c["smtp_pass"] = protect(pw)
        c["inventory_sent"] = False
        c["max_play_min"] = int(v["max_play"].get())
        c["min_rest_min"] = int(v["min_rest"].get())
        c["setup_done"] = True
        save_config(c)

    def _finish(self):
        self.win.destroy()
        if self.on_done:
            self.on_done()

    def _close(self):
        if self.step == LAST:
            self._finish()
        else:
            self.win.destroy()

    # ---------- 테스트 메일 ----------
    def _result(self, text, color):
        try:
            self.mail_result.config(text=text, fg=color)
        except (tk.TclError, AttributeError):
            pass

    def _test_mail(self):
        to, user = self.v["to"].get().strip(), self.v["user"].get().strip()
        pw = self.v["pw"].get().replace(" ", "").strip()
        if not pw and self.cfg.get("smtp_pass"):
            try:
                pw = unprotect(self.cfg["smtp_pass"])
            except Exception:
                pw = ""
        if not (EMAIL_RE.match(to) and EMAIL_RE.match(user)):
            return self._result(t("su_e_mail"), BAD)
        if not pw:
            return self._result(t("su_e_apppass"), BAD)
        self._result(t("su_mail_sending"), SUB)
        host, port = self.cfg.get("smtp_host", "https://gmail.com"), self.cfg.get("smtp_port", 587)
        box = {}
        threading.Thread(target=lambda: box.update(r=send_test(host, port, user, pw, to)), daemon=True).start()

        def poll():
            if "r" not in box:
                self.win.after(250, poll)
                return
            ok, err = box["r"]
            self._result(t("su_mail_ok") if ok else t("su_mail_fail", err=err), GOOD if ok else BAD)

        self.win.after(250, poll)
