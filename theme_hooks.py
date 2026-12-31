# SPDX-License-Identifier: GPL-2.0-or-later
# The setting is per skin and "SKINDEFAULT" maps to defaults.xml.
THEMES = {"SKINDEFAULT": "Ink", "Slate": "Slate", "Altair": "Altair", "Frost": "Frost", "Boreal": "Boreal"}


def current_theme():
    current = rpc("Settings.GetSettingValue", setting="lookandfeel.skincolors").get("value", "SKINDEFAULT")
    return THEMES.get(current.rsplit(".xml", 1)[0], "Ink")


def apply_theme(name):
    key = next(k for k, title in THEMES.items() if title == name)
    return rpc("Settings.SetSettingValue", setting="lookandfeel.skincolors", value=key)


def choose_theme():
    names = list(THEMES)
    setting = "lookandfeel.skincolors"
    active = rpc("Settings.GetSettingValue", setting=setting).get("value", names[0])
    active = active.rsplit(".xml", 1)[0]
    current = names.index(active) if active in names else 0
    home = xbmcgui.Window(10000)
    home.setProperty("Abyss.ChoosingPalette", "1")
    try:
        index = xbmcgui.Dialog().select(xbmc.getLocalizedString(31751), list(THEMES.values()), preselect=current)
    finally:
        home.clearProperty("Abyss.ChoosingPalette")
    if not 0 <= index < len(names) or current == index:
        return
    appearance = xbmc.getCondVisibility("Window.IsVisible(1125)")
    drawer = xbmc.getCondVisibility("Window.IsVisible(1120)")
    if appearance:
        xbmc.executebuiltin("Dialog.Close(1125,true)", True)
        if drawer:
            xbmc.executebuiltin("Dialog.Close(1120,true)", True)
    changed = rpc("Settings.SetSettingValue", setting=setting, value=names[index])
    if not appearance:
        return
    if changed:
        monitor = xbmc.Monitor()
        for _ in range(80):
            if monitor.waitForAbort(.05) or xbmc.getSkinDir() != ADDON:
                return
            if xbmc.getInfoLabel("Skin.CurrentColourTheme") == names[index]:
                break
    if drawer:
        xbmc.executebuiltin("ActivateWindow(1120)")
    xbmc.executebuiltin("ActivateWindow(1125)")
