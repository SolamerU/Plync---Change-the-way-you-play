# 🎮 Plync (Ver 1.0)

Plync is a Windows desktop application designed to promote healthy PC gaming habits by managing playtime and enforcing scheduled breaks.
When the allotted gaming time expires, Plync gracefully closes open windows, terminates active games, locks the screen for the duration of the break, and optionally notifies parents via email whenever games are installed or uninstalled.

✨ Key Features

• ⏱️ Smart Game Timer
	• Tracks playtime only when supported game processes (Steam, Minecraft, and user-defined executables) are actively running.
	• Automatically pauses the timer when the PC is idle (no keyboard or mouse input).
	• Displays top-screen warning banners at 10, 5, 3, and 1 minute(s) before break time begins.
• 🔒 Full-Screen Break Lock
	• Closes open windows, terminates running games, and covers the display with a full-screen lock overlay once the timer hits zero.
	• Blocks system shortcuts (Alt+Tab, Win key, etc.) and disables Task Manager during breaks. If the PC is rebooted mid-break, the lock automatically resumes for the remaining duration.
• 📧 Game Install & Uninstall Email Alerts (Optional)
	• Monitors Steam and Minecraft directories and sends automated email summaries when games are installed or removed.
	• Supports Gmail, Naver, and Daum mail servers out of the box.
• 🔐 Dual-Password Protection
	• Protects app termination with a 6-digit Exit PIN and prevents unauthorized configuration resets with a separate Admin Reset Password.
• 💾 Low Storage Alerts & Customization
	• Notifies you when monitored drives run low on free space.
	• Supports multiple languages, custom sound effects, and a customizable break-screen wallpaper (assets\lock_bg.jpg).

📥 Installation & Quick Start

1. Go to the Releases page and download the latest Plync.exe.
2. Move Plync.exe to your preferred folder and double-click to launch.
	• If Windows SmartScreen appears, click More info → Run anyway.
3. Complete the one-time Setup Wizard to configure your language, passwords, optional email alerts, and playtime rules.

Email Alert Setup Guide

• Gmail: Enable 2-Step Verification on a standard adult Google account (Family Link child accounts do not support App Passwords) and generate an App Password.
• Naver / Daum: Enable POP3/SMTP in your webmail settings and enter your account password (or application-specific password if 2FA is enabled).
• To skip email notifications, simply uncheck the email alert box during setup.

🛠️ Build from Source

bash
pip install -r requirements.txt
build.bat

The standalone executable will be generated at dist\Plync.exe.

⚠️ Disclaimer & Tips

• Plync is designed to prevent impulsive time extensions and accidental configuration changes.
• For the strongest protection on a shared or child's PC, assign the child a Windows Standard User account and keep administrator privileges exclusively on the parent account.
