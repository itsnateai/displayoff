### Fixed

- **The hotkey works while a game is the active window.** Some games stop Windows from turning the display off while they have focus. The hotkey now moves focus to the desktop while blanking, then gives it back.
- **Updating from inside the app finishes properly.** The new version was left running from a `displayoff.new` folder while the old one stayed in place, so the old version came back at the next launch.

### Security

- **Windows tools are started by their full path,** so a look-alike program in another folder can't be run by mistake.
- **Start with Windows handles curly quotes in folder names.** They could break the shortcut or be read as part of a command.

