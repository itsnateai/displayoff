### Fixed

- **Blanking works on non-English Windows.** The app read your display timeout from `powercfg` text that Windows translates, so the default blanking method failed on other languages. It now reads the values directly from Windows. ([#4](https://github.com/itsnateai/displayoff/issues/4))

