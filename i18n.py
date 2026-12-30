"""
다국어 지원. 새 언어를 추가하려면:
  1) LANGS 에 (코드, 표시 이름) 추가
  2) STRINGS 에 같은 키로 번역 딕셔너리를 추가 (빠진 키는 한국어로 대체돼요)
"""

LANGS = [("ko", "한국어"), ("en", "English"), ("ja", "日本語")]

STRINGS = {
    "ko": {
        "tagline": "플레이 시간 관리 · 다운로드 알림 · 저장공간 경고",
        "tray_open": "열기", "tray_exit": "종료",
        "bg_t": "Plync가 백그라운드에서 실행 중입니다",
        "bg_b": "트레이 아이콘을 눌러 설정을 열 수 있어요.",
        "fmt_h": "{h}시간", "fmt_hm": "{h}시간 {m}분", "fmt_m": "{m}분", "fmt_s": "{s}초",
        "am": "오전", "pm": "오후", "tod_fmt": "{ap} {h}:{m:02d}",
        # 메인 화면
        "sec_status": "현재 상태", "st_timer": "게임 타이머", "st_rest": "쉬는 시간", "st_off": "꺼짐",
        "st_left": "{left} 남음", "st_rest_after": "타이머가 끝나면 {len} 동안 휴식",
        "sec_timer": "게임 타이머 설정", "lbl_play": "게임 시간(분)", "lbl_rest": "쉬는 시간(분)",
        "btn_start": "타이머 시작", "btn_cancel": "취소", "btn_settings": "설정",
        "m_started": "게임 타이머 {play}을(를) 시작했어요. 끝나면 {rest} 동안 쉬어요.",
        "m_cancelled": "게임 타이머를 취소했어요.",
        "e_num": "1 이상의 숫자(분)로 입력해주세요.",
        "e_max": "게임 시간은 최대 {n}분까지 설정할 수 있어요.",
        "e_minrest": "쉬는 시간은 최소 {n}분이에요.",
        "e_maxrest": "쉬는 시간은 최대 {n}분까지 설정할 수 있어요.",
        "e_resting": "지금은 쉬는 시간이에요.",
        "mail_on": "게임 설치·삭제 기록이 보호자 이메일({addr})로 전송돼요.",
        # 설정
        "set_title": "설정", "tab_general": "일반", "tab_sound": "소리", "tab_admin": "관리",
        "sec_lang": "언어", "sec_alert": "알림", "sec_sound": "효과음",
        "lbl_warn": "플레이 경고 간격(분)", "lbl_thr": "저장공간 경고 기준(GB)",
        "lbl_drives": "감시 드라이브(쉼표 구분)", "chk_auto": "Windows 시작 시 백그라운드로 자동 실행",
        "btn_save": "저장", "saved": "설정을 저장했어요.",
        "e_settings": "간격과 기준은 숫자로, 드라이브는 하나 이상 입력해주세요.",
        "chk_sound": "효과음 사용",
        "snd_click": "버튼 클릭", "snd_back": "뒤로 가기·취소", "snd_error": "오류·다운로드 정지",
        "snd_notify": "일반 알림", "snd_start": "다운로드 시작·재개", "snd_keypad": "키패드 입력",
        "snd_default": "기본값", "btn_change": "변경", "btn_reset": "초기화",
        "snd_pick": "효과음 파일 선택", "snd_files": "오디오 파일",
        "snd_need_pygame": "이 형식은 pygame-ce가 설치돼 있어야 재생돼요. (mp3, wav는 기본 지원)",
        "admin_reset": "초기 설정 다시 하기", "admin_hint": "초기 설정 비밀번호를 알아야 다시 설정할 수 있어요.",
        "reset_prompt": "초기 설정 비밀번호를 입력하세요", "reset_wrong": "비밀번호가 일치하지 않아요.",
        "btn_ok": "확인",
        # 트레이 종료 키패드
        "exit_title": "종료하려면 {n}자리 비밀번호를 입력하세요",
        "exit_wrong": "비밀번호가 일치하지 않아요. 종료할 수 없어요.",
        "key_del": "지움",
        # 쉬는 시간 화면
        "lock_title": "쉬는 시간이 되었습니다.",
        "lock_sub": "스크린에서 잠시 벗어나 휴식 시간을 가지세요.",
        "lock_until": "스크린 잠금해제 시간 까지",
        "lock_unlock_at": "잠금 해제 시각 {time}",
        "lock_shutdown": "시스템 종료", "lock_shutdown_ok": "한 번 더 누르면 종료돼요",
        # 쉬는 시간 사전 안내
        "rest_warn": "휴식 시간 {n}분 남았습니다.",
        "rest_warn_last": "휴식 시간 1분 남았습니다. 게임을 종료하고 휴식 준비를 하십시오.",
        "rest_end_t": "쉬는 시간이 끝났어요", "rest_end_b": "다시 게임 타이머를 설정할 수 있어요.",
        # 플레이 / 저장공간
        "play_warn_t": "플레이 시간 알림",
        "play_warn_b": "플레이 시간 {label}이 경과했습니다. 과도한 게임이용은 일상생활에 지장을 줄 수 있습니다.",
        "pause_on_t": "일시정지 감지",
        "pause_on_b": "입력이 없거나 게임이 멈춰서 일시정지로 판단했어요. 이 동안은 플레이 시간에서 제외돼요.",
        "pause_off_t": "플레이 재개", "pause_off_b": "플레이 시간 집계를 다시 시작했어요.",
        "storage_err": "오류!: 시스템 저장공간이 부족합니다. 용량을 확보해주세요.",
        "storage_btn": "앱 설정으로 가기",
        # 다운로드
        "dl_queued": "{name_i} 다운로드 대기열에 추가되었습니다",
        "dl_started": "{name} 다운로드를 시작했습니다",
        "dl_paused": "{name} 다운로드가 일시정지되었습니다",
        "dl_resumed": "{name} 다운로드를 다시 시작했습니다",
        "dl_cancelled": "{name} 다운로드가 취소되었습니다",
        "dl_ready": "플레이 할 준비가 되었습니다",
        "up_queued": "{name} 업데이트가 대기열에 추가되었습니다",
        "up_started": "{name} 업데이트를 시작했습니다",
        "up_done": "{name} 업데이트 완료",
        # 초기 설정
        "su_title": "Plync 초기 설정", "su_step": "{i} / {n} 단계",
        "su_lang_h": "언어를 선택하세요", "su_sec_h": "비밀번호 설정",
        "su_exit_pw": "종료 비밀번호 (숫자 {n}자리)", "su_exit_pw2": "종료 비밀번호 확인",
        "su_reset_pw": "초기 설정 비밀번호 (보호자만 아는 것)", "su_reset_pw2": "초기 설정 비밀번호 확인",
        "su_sec_note": "트레이에서 Plync를 끌 때는 종료 비밀번호가, 초기 설정을 다시 할 때는 초기 설정 비밀번호가 필요해요. 두 비밀번호는 서로 달라야 해요.",
        "su_mail_h": "이메일 알림", "su_mail_use": "게임 설치·삭제 기록을 이메일로 받기",
        "su_mail_to": "받을 이메일", "su_mail_user": "보내는 Gmail 주소", "su_mail_pass": "앱 비밀번호",
        "su_mail_note": "Google 계정에서 '앱 비밀번호'를 만들어 입력하세요. 평소 쓰는 비밀번호는 사용할 수 없어요. 이 PC의 게임 설치·삭제 기록이 위 이메일로 전송되니, PC를 쓰는 사람에게도 꼭 알려주세요.",
        "su_mail_keep": "비워두면 기존 앱 비밀번호를 유지해요",
        "su_mail_test": "테스트 메일 보내기", "su_mail_ok": "테스트 메일을 보냈어요. 받은편지함을 확인하세요.",
        "su_mail_fail": "메일을 보내지 못했어요: {err}", "su_mail_sending": "보내는 중...",
        "su_rules_h": "플레이 규칙", "su_max_play": "한 번에 설정할 수 있는 최대 게임 시간(분)",
        "su_min_rest": "최소 쉬는 시간(분)",
        "su_rules_note": "게임 타이머를 설정할 때 이 범위를 벗어나는 값은 입력할 수 없어요.",
        "su_next": "다음", "su_back": "이전", "su_finish": "완료", "su_start": "시작하기",
        "su_done": "모든 준비가 끝났습니다!\n이제 당신의 플레이 방식을 바꾸세요!",
        "su_e_pin": "종료 비밀번호는 숫자 {n}자리여야 해요.",
        "su_e_mismatch": "비밀번호 확인이 일치하지 않아요.",
        "su_e_reset_len": "초기 설정 비밀번호는 6자 이상이어야 해요.",
        "su_e_same": "두 비밀번호는 서로 달라야 해요.",
        "su_e_mail": "이메일 주소를 확인해주세요.", "su_e_apppass": "앱 비밀번호를 입력해주세요.",
        # 이메일 내용
        "mail_subject": "[Plync] {pc}: 게임 변경 {n}건",
        "mail_installed": "설치됨", "mail_uninstalled": "삭제됨",
        "mail_inventory": "처음 보고: 현재 설치된 게임 목록 ({n}개)",
        "mail_test_subject": "[Plync] 테스트 메일",
        "mail_test_body": "이 메일이 보인다면 이메일 설정이 올바르게 된 거예요.",
        "mail_footer": "Plync가 {pc}에서 보낸 자동 메일입니다.",
    },
    "en": {
        "tagline": "Play-time control · Download alerts · Storage warnings",
        "tray_open": "Open", "tray_exit": "Exit",
        "bg_t": "Plync is running in the background",
        "bg_b": "Click the tray icon to open settings.",
        "fmt_h": "{h} h", "fmt_hm": "{h} h {m} min", "fmt_m": "{m} min", "fmt_s": "{s} s",
        "am": "AM", "pm": "PM", "tod_fmt": "{h}:{m:02d} {ap}",
        "sec_status": "Status", "st_timer": "Game timer", "st_rest": "Rest time", "st_off": "Off",
        "st_left": "{left} left", "st_rest_after": "{len} break after the timer ends",
        "sec_timer": "Set game timer", "lbl_play": "Play time (min)", "lbl_rest": "Rest time (min)",
        "btn_start": "Start timer", "btn_cancel": "Cancel", "btn_settings": "Settings",
        "m_started": "Game timer set to {play}. A {rest} break starts when it ends.",
        "m_cancelled": "Game timer cancelled.",
        "e_num": "Enter a number of minutes (1 or more).",
        "e_max": "Play time can be at most {n} min.",
        "e_minrest": "Rest time must be at least {n} min.",
        "e_maxrest": "Rest time can be at most {n} min.",
        "e_resting": "It's rest time right now.",
        "mail_on": "Game install/uninstall records are emailed to {addr}.",
        "set_title": "Settings", "tab_general": "General", "tab_sound": "Sound", "tab_admin": "Admin",
        "sec_lang": "Language", "sec_alert": "Alerts", "sec_sound": "Sound effects",
        "lbl_warn": "Play reminder interval (min)", "lbl_thr": "Low-storage threshold (GB)",
        "lbl_drives": "Drives to watch (comma-separated)", "chk_auto": "Start in the background with Windows",
        "btn_save": "Save", "saved": "Settings saved.",
        "e_settings": "Enter numbers for the interval and threshold, and at least one drive.",
        "chk_sound": "Enable sound effects",
        "snd_click": "Button click", "snd_back": "Back / cancel", "snd_error": "Error / download stopped",
        "snd_notify": "Notification", "snd_start": "Download start / resume", "snd_keypad": "Keypad press",
        "snd_default": "Default", "btn_change": "Change", "btn_reset": "Reset",
        "snd_pick": "Choose a sound file", "snd_files": "Audio files",
        "snd_need_pygame": "This format needs pygame-ce installed (mp3 and wav work without it).",
        "admin_reset": "Redo initial setup", "admin_hint": "You need the setup password to redo the setup.",
        "reset_prompt": "Enter the setup password", "reset_wrong": "Wrong password.",
        "btn_ok": "OK",
        "exit_title": "Enter the {n}-digit password to exit",
        "exit_wrong": "Wrong password. Cannot exit.",
        "key_del": "Del",
        "lock_title": "It's break time.",
        "lock_sub": "Step away from the screen and take a rest.",
        "lock_until": "Until the screen unlocks",
        "lock_unlock_at": "Unlocks at {time}",
        "lock_shutdown": "Shut down", "lock_shutdown_ok": "Press again to shut down",
        "rest_warn": "{n} minutes until break time.",
        "rest_warn_last": "1 minute until break time. Quit your game and get ready to rest.",
        "rest_end_t": "Break is over", "rest_end_b": "You can set a game timer again.",
        "play_warn_t": "Play-time reminder",
        "play_warn_b": "You have played for {label}. Excessive gaming can interfere with daily life.",
        "pause_on_t": "Pause detected",
        "pause_on_b": "No input or the game is frozen, so it's treated as paused and not counted.",
        "pause_off_t": "Play resumed", "pause_off_b": "Play time is being counted again.",
        "storage_err": "Error!: System storage is low. Please free up space.",
        "storage_btn": "Open settings",
        "dl_queued": "{name} was added to the download queue",
        "dl_started": "Download started: {name}",
        "dl_paused": "Download paused: {name}",
        "dl_resumed": "Download resumed: {name}",
        "dl_cancelled": "Download cancelled: {name}",
        "dl_ready": "Ready to play",
        "up_queued": "Update queued: {name}",
        "up_started": "Update started: {name}",
        "up_done": "Update complete: {name}",
        "su_title": "Plync initial setup", "su_step": "Step {i} of {n}",
        "su_lang_h": "Choose your language", "su_sec_h": "Set passwords",
        "su_exit_pw": "Exit password ({n} digits)", "su_exit_pw2": "Confirm exit password",
        "su_reset_pw": "Setup password (parents only)", "su_reset_pw2": "Confirm setup password",
        "su_sec_note": "The exit password is needed to quit Plync from the tray. The setup password is needed to redo this setup. They must be different.",
        "su_mail_h": "Email reports", "su_mail_use": "Email me game install/uninstall records",
        "su_mail_to": "Recipient email", "su_mail_user": "Sender Gmail address", "su_mail_pass": "App password",
        "su_mail_note": "Create an 'App password' in your Google account and enter it here (your normal password won't work). Game install/uninstall records from this PC will be emailed to the address above, so please let the PC's user know.",
        "su_mail_keep": "Leave blank to keep the current app password",
        "su_mail_test": "Send test email", "su_mail_ok": "Test email sent. Check your inbox.",
        "su_mail_fail": "Could not send: {err}", "su_mail_sending": "Sending...",
        "su_rules_h": "Play rules", "su_max_play": "Max play time per timer (min)",
        "su_min_rest": "Minimum rest time (min)",
        "su_rules_note": "Values outside this range can't be entered when setting a game timer.",
        "su_next": "Next", "su_back": "Back", "su_finish": "Finish", "su_start": "Get started",
        "su_done": "You're all set!\nNow change the way you play!",
        "su_e_pin": "The exit password must be {n} digits.",
        "su_e_mismatch": "The passwords don't match.",
        "su_e_reset_len": "The setup password needs at least 6 characters.",
        "su_e_same": "The two passwords must be different.",
        "su_e_mail": "Please check the email addresses.", "su_e_apppass": "Enter the app password.",
        "mail_subject": "[Plync] {pc}: {n} game change(s)",
        "mail_installed": "Installed", "mail_uninstalled": "Uninstalled",
        "mail_inventory": "Initial report: installed games ({n})",
        "mail_test_subject": "[Plync] Test email",
        "mail_test_body": "If you can read this, your email setup works.",
        "mail_footer": "Automatic email sent by Plync on {pc}.",
    },
    "ja": {
        "tagline": "プレイ時間管理 · ダウンロード通知 · 容量警告",
        "tray_open": "開く", "tray_exit": "終了",
        "bg_t": "Plyncはバックグラウンドで実行中です",
        "bg_b": "トレイアイコンから設定を開けます。",
        "fmt_h": "{h}時間", "fmt_hm": "{h}時間{m}分", "fmt_m": "{m}分", "fmt_s": "{s}秒",
        "am": "午前", "pm": "午後", "tod_fmt": "{ap}{h}:{m:02d}",
        "sec_status": "現在の状態", "st_timer": "ゲームタイマー", "st_rest": "休憩時間", "st_off": "オフ",
        "st_left": "残り{left}", "st_rest_after": "タイマー終了後に{len}休憩",
        "sec_timer": "ゲームタイマー設定", "lbl_play": "プレイ時間(分)", "lbl_rest": "休憩時間(分)",
        "btn_start": "タイマー開始", "btn_cancel": "キャンセル", "btn_settings": "設定",
        "m_started": "ゲームタイマーを{play}に設定しました。終了後は{rest}休憩します。",
        "m_cancelled": "ゲームタイマーを取り消しました。",
        "e_num": "1以上の数字(分)で入力してください。",
        "e_max": "プレイ時間は最大{n}分までです。",
        "e_minrest": "休憩時間は最低{n}分です。",
        "e_maxrest": "休憩時間は最大{n}分までです。",
        "e_resting": "今は休憩時間です。",
        "mail_on": "ゲームのインストール・削除の記録が{addr}にメール送信されます。",
        "set_title": "設定", "tab_general": "一般", "tab_sound": "サウンド", "tab_admin": "管理",
        "sec_lang": "言語", "sec_alert": "通知", "sec_sound": "効果音",
        "lbl_warn": "プレイ時間の通知間隔(分)", "lbl_thr": "容量警告のしきい値(GB)",
        "lbl_drives": "監視ドライブ(カンマ区切り)", "chk_auto": "Windows起動時にバックグラウンドで自動実行",
        "btn_save": "保存", "saved": "設定を保存しました。",
        "e_settings": "間隔としきい値は数字で、ドライブは1つ以上入力してください。",
        "chk_sound": "効果音を使う",
        "snd_click": "ボタンクリック", "snd_back": "戻る・キャンセル", "snd_error": "エラー・ダウンロード停止",
        "snd_notify": "通常の通知", "snd_start": "ダウンロード開始・再開", "snd_keypad": "キーパッド入力",
        "snd_default": "既定", "btn_change": "変更", "btn_reset": "リセット",
        "snd_pick": "効果音ファイルを選択", "snd_files": "オーディオファイル",
        "snd_need_pygame": "この形式の再生にはpygame-ceが必要です。(mp3とwavは不要)",
        "admin_reset": "初期設定をやり直す", "admin_hint": "やり直すには初期設定パスワードが必要です。",
        "reset_prompt": "初期設定パスワードを入力してください", "reset_wrong": "パスワードが違います。",
        "btn_ok": "OK",
        "exit_title": "終了するには{n}桁のパスワードを入力してください",
        "exit_wrong": "パスワードが違います。終了できません。",
        "key_del": "削除",
        "lock_title": "休憩の時間です。",
        "lock_sub": "画面から少し離れて休憩しましょう。",
        "lock_until": "画面のロック解除まで",
        "lock_unlock_at": "ロック解除 {time}",
        "lock_shutdown": "システム終了", "lock_shutdown_ok": "もう一度押すと終了します",
        "rest_warn": "休憩まで残り{n}分です。",
        "rest_warn_last": "休憩まであと1分です。ゲームを終了して休憩の準備をしてください。",
        "rest_end_t": "休憩が終わりました", "rest_end_b": "またゲームタイマーを設定できます。",
        "play_warn_t": "プレイ時間のお知らせ",
        "play_warn_b": "プレイ時間が{label}経過しました。過度なゲーム利用は日常生活に支障をきたすおそれがあります。",
        "pause_on_t": "一時停止を検知",
        "pause_on_b": "入力がないかゲームが停止しているため一時停止とみなし、プレイ時間に含めません。",
        "pause_off_t": "プレイ再開", "pause_off_b": "プレイ時間の集計を再開しました。",
        "storage_err": "エラー!: システムの空き容量が不足しています。容量を確保してください。",
        "storage_btn": "設定を開く",
        "dl_queued": "{name}がダウンロードキューに追加されました",
        "dl_started": "{name}のダウンロードを開始しました",
        "dl_paused": "{name}のダウンロードを一時停止しました",
        "dl_resumed": "{name}のダウンロードを再開しました",
        "dl_cancelled": "{name}のダウンロードがキャンセルされました",
        "dl_ready": "プレイする準備ができました",
        "up_queued": "{name}のアップデートをキューに追加しました",
        "up_started": "{name}のアップデートを開始しました",
        "up_done": "{name}のアップデート完了",
        "su_title": "Plync 初期設定", "su_step": "ステップ {i} / {n}",
        "su_lang_h": "言語を選択してください", "su_sec_h": "パスワード設定",
        "su_exit_pw": "終了パスワード(数字{n}桁)", "su_exit_pw2": "終了パスワード(確認)",
        "su_reset_pw": "初期設定パスワード(保護者のみ)", "su_reset_pw2": "初期設定パスワード(確認)",
        "su_sec_note": "トレイからPlyncを終了するには終了パスワードが、初期設定をやり直すには初期設定パスワードが必要です。2つは異なるものにしてください。",
        "su_mail_h": "メール通知", "su_mail_use": "ゲームのインストール・削除の記録をメールで受け取る",
        "su_mail_to": "受信メール", "su_mail_user": "送信用Gmailアドレス", "su_mail_pass": "アプリパスワード",
        "su_mail_note": "Googleアカウントで「アプリパスワード」を作成して入力してください(普段のパスワードは使えません)。このPCのゲームのインストール・削除の記録が上記アドレスに送信されます。PCを使う人にも必ずお知らせください。",
        "su_mail_keep": "空欄なら現在のアプリパスワードを保持します",
        "su_mail_test": "テストメールを送信", "su_mail_ok": "テストメールを送信しました。受信トレイを確認してください。",
        "su_mail_fail": "送信できませんでした: {err}", "su_mail_sending": "送信中...",
        "su_rules_h": "プレイルール", "su_max_play": "1回に設定できる最大プレイ時間(分)",
        "su_min_rest": "最低休憩時間(分)",
        "su_rules_note": "ゲームタイマーを設定するとき、この範囲外の値は入力できません。",
        "su_next": "次へ", "su_back": "戻る", "su_finish": "完了", "su_start": "はじめる",
        "su_done": "準備がすべて整いました!\nさあ、あなたのプレイスタイルを変えましょう!",
        "su_e_pin": "終了パスワードは数字{n}桁にしてください。",
        "su_e_mismatch": "パスワードが一致しません。",
        "su_e_reset_len": "初期設定パスワードは6文字以上にしてください。",
        "su_e_same": "2つのパスワードは異なるものにしてください。",
        "su_e_mail": "メールアドレスを確認してください。", "su_e_apppass": "アプリパスワードを入力してください。",
        "mail_subject": "[Plync] {pc}: ゲームの変更 {n}件",
        "mail_installed": "インストール", "mail_uninstalled": "削除",
        "mail_inventory": "初回報告: インストール済みゲーム({n}件)",
        "mail_test_subject": "[Plync] テストメール",
        "mail_test_body": "このメールが届いていれば、メール設定は正しく完了しています。",
        "mail_footer": "{pc}のPlyncから送信された自動メールです。",
    },
}

_lang = "ko"


def set_lang(code):
    global _lang
    if code in STRINGS:
        _lang = code


def get_lang():
    return _lang


def t(key, **kw):
    text = STRINGS.get(_lang, {}).get(key) or STRINGS["ko"].get(key) or key
    return text.format(**kw) if kw else text


# ---------- 시간 표기 ----------
def fmt_minutes(total):
    total = max(0, int(total))
    h, m = divmod(total, 60)
    if h and m:
        return t("fmt_hm", h=h, m=m)
    if h:
        return t("fmt_h", h=h)
    return t("fmt_m", m=m)


def fmt_remaining(seconds):
    secs = int(seconds)
    if secs < 60:
        return t("fmt_s", s=max(secs, 0))
    return fmt_minutes(secs // 60)


def fmt_clock(seconds):
    secs = int(max(0, seconds))
    h, rem = divmod(secs, 3600)
    m, s = divmod(rem, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def fmt_tod(dt):
    ap = t("am") if dt.hour < 12 else t("pm")
    return t("tod_fmt", ap=ap, h=dt.hour % 12 or 12, m=dt.minute)
