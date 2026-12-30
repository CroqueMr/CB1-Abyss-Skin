# CB1 Abyss Skin · Kodi Vanilla 0.6.0

[**Download CB1 Abyss Skin for Kodi**](https://github.com/CroqueMr/CB1-Abyss-Skin/releases/download/v0.6.0/skin.abyss.classic-0.6.0.zip) · [Installation and screenshots](https://github.com/CroqueMr/CB1-Abyss-Skin/tree/v0.6.0#install)

Bring the Abyss home screen, animated rows and film library to a standard Kodi installation. One skin includes **Ink, Slate, Altair, Frost and Boreal**. Your playback settings stay in Kodi.

![Ink home screen with 1917 in Continue watching](docs/screens/ink-home.webp)

## Install

1. Download **skin.abyss.classic-0.6.0.zip** from this release. Leave it zipped.
2. In Kodi, open **Add-ons → Add-on browser → Install from zip file** and select the file. If prompted, enable **Unknown sources** for the installation and turn it off afterwards.
3. Accept the skin change and confirm that you want to keep it. To switch back, choose **Settings → Interface → Skin → Skin → Estuary**.

The two GitHub source archives are for developers. The installable ZIP uses Kodi’s Python and Pillow modules. No custom Kodi build, separate service or CB1 engine is required.

## Choose how the home screen moves

Open the top-left menu and select **Configure skin → Home rows**. **Carousel** keeps the artwork large and displays one row at a time. **Scroller** makes room for a second row as you move down. Both previews animate, and you can switch at any time.

![Carousel and Scroller in Configure skin](docs/screens/ink-rows.png)

## Browse your library

Switch between posters and a list, open movie details, and browse seasons and episodes with the remote.

![Movies in Ink](docs/screens/ink-movies.jpg)
![TV shows in Ink](docs/screens/ink-shows.webp)

## Watch with Kodi’s own controls

The Abyss playback bar uses Kodi’s timeline, chapter navigation, bookmarks, stream selector and settings. Available actions depend on the video.

![Playback controls on standard Kodi](docs/screens/ink-player.png)

## Choose a colour theme

Preview the five palettes in **Configure skin → Colour theme**.

![Ink in the colour selector](docs/screens/ink-theme.png)

## Home menu and skin settings

![Home menu](docs/screens/ink-menu.jpg)
![Configure skin](docs/screens/ink-preferences.png)

## Compatibility

Tested at 1920 × 1080 on stock LibreELEC virtual machines running **Kodi 21.3 Omega** and **Kodi 22 RC2 Piers**. Checks covered ZIP installation, palette changes, both home layouts, library navigation, playback, seeking and switching back to Estuary. Live TV and other operating systems have not been verified.

The home and library images come from the shared Abyss gallery. The layout picker, playback bar and colour picker were captured on standard Kodi. Artwork and available rows depend on your library and Kodi settings.

## Build and verify

Use Python 3.11 or later. Download the [pinned Kodi Piers source](https://codeload.github.com/xbmc/xbmc/tar.gz/d686683a55d50e576dd282f53fb2bf9914931b38) as piers.tar.gz. The builder checks its SHA-256 before extraction.

    python3 -B build.py piers.tar.gz
    PIERS_TAR=piers.tar.gz python3 -B -m unittest -v test_classic

## Contributing

We accept pull requests that affect the appearance of the skin only when they fix a bug, improve performance or correct a significant UI problem. We do not accept changes to the colour palettes, visual style or art direction.

See the [contribution guidelines](CONTRIBUTING.md) before opening a pull request.

## Maintenance

The common generator is shared with the built-in version. Keep device-specific actions, settings, keymaps and branding in the consuming distribution. The Classic entry point supplies the portable behaviour through variant.py. Update the upstream archive and hashes together, then verify both consumers. Keep the two runtime images as loose files because the artwork helper reads them with Pillow.

## Credits and distribution

Inspired by [Abyss for Jellyfin](https://github.com/AumGupta/abyss-jellyfin) by Om Gupta. Based on Estuary by Team Kodi. See [credits](CREDITS.md), individual notices and the licenses shipped alongside the artwork. Original Abyss Python sources are GPL-2.0-or-later. The combined skin retains the Estuary code and artwork terms. Distribute the corresponding source with the package.
