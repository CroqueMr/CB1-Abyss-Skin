# CB1 Abyss Skin

Install the single skin. Choose Ink, Slate, Altair, Frost or Boreal in **Configure skin**. The Kodi 22 Piers variant uses native player controls, system information and colour settings. It works independently of the CB1 engine. Classic keeps its own add-on ID, skin settings and profiles. Selecting a palette changes the active Kodi skin colour setting.

![Ink · Continue watching on the home screen](docs/screens/ink.webp)

| Slate · TV shows | Boreal · Seasons |
| --- | --- |
| ![TV shows in Slate](docs/screens/slate.webp) | ![Seasons in Boreal](docs/screens/boreal.webp) |
| **Frost · Episodes** | **Altair · Home** |
| ![Episode list in Frost](docs/screens/frost.webp) | ![Home in Altair](docs/screens/altair.webp) |

Captured in [LibreELEC × CB1](https://github.com/CroqueMr/libreelec-CB1). Classic shares the layout and colours. The built-in edition adds CB1 playback and audio controls.

## Build and verify

Use Python 3.11 or later. Download the [pinned Kodi Piers source](https://codeload.github.com/xbmc/xbmc/tar.gz/d686683a55d50e576dd282f53fb2bf9914931b38) as piers.tar.gz. The builder checks its SHA-256 before extraction.

    python3 -B build.py piers.tar.gz
    PIERS_TAR=piers.tar.gz python3 -B -m unittest -v test_classic

In Kodi select **Add-ons → Install from zip file** and choose the zip in dist. Requires xbmc.gui 5.18, Python 3 and the Kodi PIL module. Keep Estuary installed for fallback. Select it again in Interface → Skin to switch back.

## Maintenance

The common generator is shared with the built-in version. Keep device-specific actions, settings, keymaps and branding in the consuming distribution. The Classic entry point supplies the portable behaviour through variant.py. Update the upstream archive and hashes together, then verify both consumers. Keep the two runtime images as loose files because the artwork helper reads them with Pillow.

## Credits and distribution

Inspired by [Abyss for Jellyfin](https://github.com/AumGupta/abyss-jellyfin) by Om Gupta. Based on Estuary by Team Kodi. See [credits](CREDITS.md), individual notices and the licenses shipped alongside the artwork. Original Abyss Python sources are GPL-2.0-or-later. The combined skin retains the Estuary code and artwork terms. Distribute the corresponding source with the package.
