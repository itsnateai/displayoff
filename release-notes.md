Double-clicking the tray icon works again, auto-blank stops re-firing while your screens are already off, and the hotkey no longer relies on a keyboard hook.

### Fixed

- **Double-clicking the tray icon blanks your displays again.** Broken since v1.7.9: every click cleared the record of the one before it, so a double-click was never recognised.
- **Auto-blank no longer re-fires every minute while you're away.** The app took "still idle" to mean the last blank had failed, and kept rewriting the power settings all night. It now asks Windows whether the display is actually on, and only retries if it is.
- **The trigger key alone can no longer blank your displays.** If Windows hid the release of Ctrl/Alt from the app (lock screen, Ctrl+Alt+Del), pressing F12 on its own could fire the hotkey.
- **Ctrl+letter hotkeys are saved with readable names**, so the warning about replacing Copy, Paste and similar shortcuts now appears.

### Changed

- **The hotkey is now registered with Windows instead of using a keyboard hook.** The app no longer sees your other keystrokes, except while you record a new hotkey in Settings. Holding the hotkey down blanks once.
- **Hotkey conflicts are reported.** Settings refuses a combination another app already owns and keeps your current one. If yours is taken at startup, you get a notification and the app keeps retrying.
- **The combination must now match exactly.** For example, Ctrl+Alt+Shift+F12 no longer triggers Ctrl+Alt+F12.
