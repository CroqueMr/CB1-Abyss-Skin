# CB1 Abyss Skin

Install the single skin. Choose Ink, Slate, Altair, Frost or Boreal in **Configure skin**. The Kodi 22 Piers variant uses native player controls, system information and colour settings. It works independently of the CB1 engine. Classic keeps its own add-on ID, skin settings and profiles. Selecting a palette changes the active Kodi skin colour setting.

## Ink

Captured in [LibreELEC × CB1](https://github.com/CroqueMr/libreelec-CB1). The built-in edition adds playback shortcuts to the shared Kodi skin.

[Compare all five themes in the screenshot gallery](https://croquemr.github.io/CB1-Gallery/)

### Continue watching

![Ink — Continue watching](docs/screens/ink-home.webp)

### Movie library

![Ink — Movie library](docs/screens/ink-movies.jpg)

### TV shows

![Ink — TV shows](docs/screens/ink-shows.jpg)

### Playback controls

![Ink — Playback controls](docs/screens/ink-player.jpg)

### Home menu

![Ink — Home menu](docs/screens/ink-menu.jpg)

### Power options

![Ink — Power options](docs/screens/ink-power.jpg)

### Player settings

![Ink — Player settings](docs/screens/ink-settings.jpg)

### Skin preferences

![Ink — Skin preferences](docs/screens/ink-preferences.jpg)

### Theme preview

![Ink — Theme preview](docs/screens/ink-theme.jpg)

### Quick Switch in LibreELEC × CB1

The check mark stays on the active circuit as you move through the list.

![Ink — Quick Switch in LibreELEC × CB1](docs/screens/ink-switch.jpg)

## Build and verify

Use Python 3.11 or later. Download the [pinned Kodi Piers source](https://codeload.github.com/xbmc/xbmc/tar.gz/d686683a55d50e576dd282f53fb2bf9914931b38) as piers.tar.gz. The builder checks its SHA-256 before extraction.

    python3 -B build.py piers.tar.gz
    PIERS_TAR=piers.tar.gz python3 -B -m unittest -v test_classic

In Kodi select **Add-ons → Install from zip file** and choose the zip in dist. Requires xbmc.gui 5.18, Python 3 and the Kodi PIL module. Keep Estuary installed for fallback. Select it again in Interface → Skin to switch back.

## Contributing

We accept pull requests that affect the appearance of the skin only when they fix a bug, improve performance or correct a significant UI problem. We do not accept changes to the colour palettes, visual style or art direction.

See the [contribution guidelines](CONTRIBUTING.md) before opening a pull request.

## Maintenance

The common generator is shared with the built-in version. Keep device-specific actions, settings, keymaps and branding in the consuming distribution. The Classic entry point supplies the portable behaviour through variant.py. Update the upstream archive and hashes together, then verify both consumers. Keep the two runtime images as loose files because the artwork helper reads them with Pillow.

## Credits and distribution

Inspired by [Abyss for Jellyfin](https://github.com/AumGupta/abyss-jellyfin) by Om Gupta. Based on Estuary by Team Kodi. See [credits](CREDITS.md), individual notices and the licenses shipped alongside the artwork. Original Abyss Python sources are GPL-2.0-or-later. The combined skin retains the Estuary code and artwork terms. Distribute the corresponding source with the package.
