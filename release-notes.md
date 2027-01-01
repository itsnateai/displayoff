### Fixed

- **The little progress window during an in-app update now shows up.** It was silently failing to open (a padding value Tk wouldn't accept), so the update ran with no visible "Updating…" window. The update itself always worked — now you can see it happening.

### Changed

- **Calmer log message during the folder swap.** One step of the self-update used to log a scary "likely a junction/symlink loop — inspect the layout" warning on a completely normal update. It now explains plainly that the just-swapped folder is skipped on purpose and cleaned up on the next launch.
