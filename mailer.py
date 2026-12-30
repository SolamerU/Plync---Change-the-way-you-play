import json
import smtplib
import socket
import ssl
import threading
from email.message import EmailMessage

from config import PENDING_MAIL_PATH, log, now, unprotect
from i18n import t


def _pc():
    return socket.gethostname()


def detect_smtp(user_email, default_host="smtp" + ".gmail.com", default_port=587):
    """이메일 도메인에 맞춰 SMTP 서버와 포트를 자동으로 선택한다."""
    domain = user_email.split("@")[-1].lower().strip()
    if domain == "naver.com":
        return "smtp" + ".naver.com", 465
    if domain in ("daum.net", "hanmail.net", "kakao.com"):
        return "smtp" + ".daum.net", 465
    return default_host, default_port



def send_message(host, port, user, password, to, subject, body):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to
    msg.set_content(body)
    ctx = ssl.create_default_context()
    port = int(port)
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=20, context=ctx) as s:
            s.login(user, password)
            s.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=20) as s:
            s.ehlo()
            s.starttls(context=ctx)
            s.ehlo()
            s.login(user, password)
            s.send_message(msg)


def send_test(host, port, user, password, to):
    """초기 설정 화면의 '테스트 메일 보내기'. (성공 여부, 오류 메시지)를 돌려준다."""
    try:
        host, port = detect_smtp(user, host, port)
        body = t("mail_test_body") + "\n\n" + t("mail_footer", pc=_pc())
        send_message(host, port, user, password, to, t("mail_test_subject"), body)
        return True, ""
    except Exception as e:
        return False, str(e)


class Mailer(threading.Thread):
    """설치/삭제 기록을 모아서 보낸다. 인터넷이 안 되면 파일에 남겨두었다가 나중에 다시 보낸다."""

    def __init__(self, cfg):
        super().__init__(daemon=True)
        self.cfg = cfg
        self._mu = threading.Lock()
        self._wake = threading.Event()
        self._halt = threading.Event()
        self.pending = self._load()

    def stop(self):
        self._halt.set()
        self._wake.set()

    def enabled(self):
        c = self.cfg
        return bool(c.get("email_enabled") and c.get("email_to") and c.get("smtp_user") and c.get("smtp_pass"))

    # ---------- 기록 ----------
    def record(self, kind, name):
        self._add({"kind": kind, "name": name})

    def record_inventory(self, names):
        self._add({"kind": "inventory", "names": list(names)})

    def _add(self, event):
        if not self.enabled():
            return
        event["t"] = now().isoformat(timespec="seconds")
        with self._mu:
            self.pending.append(event)
            self._save()
        self._wake.set()

    def _load(self):
        try:
            return json.loads(PENDING_MAIL_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []

    def _save(self):
        try:
            PENDING_MAIL_PATH.write_text(json.dumps(self.pending, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            log(f"pending mail save failed: {e!r}")

    # ---------- 전송 ----------
    def run(self):
        while not self._halt.is_set():
            self._wake.wait(60)
            self._wake.clear()
            if self._halt.is_set():
                break
            if not self.pending or not self.enabled():
                continue
            self._halt.wait(15)                 # 잠깐 모아서 한 통으로 보낸다
            with self._mu:
                batch = list(self.pending)
            try:
                self._send(batch)
            except Exception as e:
                log(f"mail failed: {e!r}")
                self._halt.wait(300)            # 실패하면 5분 뒤 다시 시도
                continue
            with self._mu:
                self.pending = self.pending[len(batch):]
                self._save()

    def _send(self, batch):
        c = self.cfg
        lines, changes, inventory = [], 0, 0
        for ev in batch:
            if ev["kind"] == "inventory":
                inventory += len(ev["names"])
                lines.append(t("mail_inventory", n=len(ev["names"])))
                lines += [f"  - {name}" for name in ev["names"]]
            else:
                changes += 1
                label = t("mail_installed") if ev["kind"] == "installed" else t("mail_uninstalled")
                lines.append(f"[{ev['t'].replace('T', ' ')}] {label}: {ev['name']}")
        if changes:
            subject = t("mail_subject", pc=_pc(), n=changes)
        else:
            subject = "[Plync] " + t("mail_inventory", n=inventory)
        body = "\n".join(lines) + "\n\n" + t("mail_footer", pc=_pc())
        host, port = detect_smtp(c["smtp_user"], c.get("smtp_host", "https://gmail.com"), c.get("smtp_port", 587))
        send_message(host, port, c["smtp_user"], unprotect(c["smtp_pass"]), c["email_to"], subject, body)
