Security and maintenance update: newer versions of the libraries bundled with the app.

### Security

- **Pillow updated from 12.2.0 to 13.0.0**, which fixes a large number of published vulnerabilities in image formats. Display Off only opens its own icon, so the practical risk was low.
- **Python runtime updated from 3.14.5 to 3.14.11**, including security fixes to the networking and zip code the updater uses.
- **The tray icon loader only accepts icon files.** Other image formats renamed to `.ico` are refused.

### Changed

- **Removed the "hotkey may not work while an elevated window has focus" warning** and the background check behind it. Since v1.7.29 the hotkey works there too.

### Internal

- pynput 1.8.2, Nuitka 4.4.4. Pull requests that change the bundle now get a test build.
