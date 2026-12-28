# Sarovar

A lotus-lake look for the Cinnamon desktop: deep ink-teal, copper and rose.

[![The Sarovar desktop at night](docs/img/preview.jpg)](https://cchait.github.io/sarovar/)

**[See it in full on the project page](https://cchait.github.io/sarovar/)**

| Menu | Terminal |
|---|---|
| ![Menu](docs/img/menu.webp) | ![Terminal](docs/img/terminal.webp) |
| **Files** | **Light version** |
| ![Files](docs/img/files.webp) | ![Light version](docs/img/light-files.webp) |

Screenshots use made-up files and events.

## Install

You need Cinnamon 6.6 or newer. Built and tested on one Ubuntu laptop with X11, so treat it as a beta. Please [open an issue](https://github.com/cchait/sarovar/issues) if something looks off on yours.

    git clone --depth 1 https://github.com/cchait/sarovar.git
    cd sarovar
    ./install.sh

Or download the `.tar.gz` from the [latest release](https://github.com/cchait/sarovar/releases/latest), unpack it and run `./install.sh`.

Run it as your normal user. It offers to install any missing fonts and base icons with `sudo apt`, and asks before changing anything.

## What you get

- **Bar and menu:** one slim bar on the left. Your pinned apps, favourites and tray items stay. The lotus opens a full-height frosted menu. Its search finds apps (typos are fine), settings pages, folders, files and power actions, and works out sums. Clicking an open app goes to it; right-click for another window or to add or remove a favourite. With two screens, each gets a bar.
- **Clock:** a large desktop clock with your next events. Click **Connect Google Calendar** below it to sign in through your system's Online Accounts; click an event for its details.
- **Theme and icons:** apps, windows, notifications and calendar, plus 86 icon designs. Well-known apps keep their own logo on a Sarovar tile; other apps use Papirus.
- **Terminal:** a separate "Sarovar" profile for GNOME Terminal, and an optional prompt showing folder, git branch and command time. With the prompt, each new terminal opens on the lotus lake at that hour, with a fortune if `fortune` is installed.
- **Living wallpaper:** the lake at dawn, day, dusk and moonlight, fading with sunrise and sunset. Times are estimated from your time zone; for your exact place run `python3 ~/.local/share/sarovar-theme/sky.py --place LATITUDE LONGITUDE`.
- **Fonts on websites and in apps:** when a site or app asks for a font you don't have (Segoe UI, Roboto, Georgia…), a close modern one stands in. After installing more fonts, run `python3 ~/.local/share/sarovar-theme/fonts.py on` so the real ones are used.
- **Window buttons:** copper rings with a clear sign for minimise, maximise and close.
- **Files:** about 300 file types drawn in the same palette as the folders, rounder buttons and roomier rows.
- **Control panel:** Wi-Fi, Bluetooth, sound, microphone, brightness, battery and music in one frosted popup; other tray icons tuck behind an arrow. The bar shows a sign while an app is using the microphone and while Do Not Disturb is on. Headphone battery shows when the headphones report it.
- **Calendar popup:** the next two weeks at a glance, with a Join button for Meet, Zoom and Teams calls. An entry that sits in two calendars shows once. Add more Google accounts by right-clicking the desktop clock → Calendar accounts…
- **Notifications:** frosted cards with the app name, time and clear buttons. Turn them off in the control panel applet's settings.
- **Pop-ups:** frosted volume, brightness and shutdown windows, with icons on the shutdown choices. Same place to turn them off.
- **Motion:** soft, quick window effects (Extensions > Sarovar motion turns them off).
- **VS Code:** matching colours, unless you already set your own. For Chrome choose Settings > Appearance > Use GTK.
- **Pointer:** 35 matching pointers in teal with a copper edge.
- **Lock screen:** a night version of the lake with the clock and password field, on by default.
- **Startup screen (optional):** a lotus opens while the computer starts and closes when it shuts down. It rebuilds a startup file, so it is separate: `sudo bash startup-screen.sh`, and `sudo bash startup-screen.sh remove` to undo. Needs plymouth and initramfs-tools; if a step fails it puts the old screen back.
- **Login screen (optional):** the same scene for LightDM with slick-greeter. It changes a system file, so it is separate: `sudo bash login-screen.sh`, and `sudo bash login-screen.sh remove` to undo.
- **Wallpaper:** the lotus lake, 3840×2400.

- **Window switcher**: Alt+Tab with large live previews. Keep Alt held and type to find a window.
- **Workspace overview**: a grid with the lake behind it and names you can click to change.
- **Daylight**: a light version of the whole look, by hand or from sunrise to sunset (control panel settings).
- **Focus**: one tile dims everything but your current window, silences alerts and counts down on the clock.
- **Evening warmth** in step with the wallpaper, and **soft sounds** with one switch.
- **Browsers**: Firefox is styled for you at its next start. For Chrome, open `chrome://extensions`, turn on Developer mode, choose *Load unpacked* and pick `~/.local/share/sarovar-theme/chrome/dark` (or `daylight`).
- **Touchpad swipes** (optional): `sudo bash gestures.sh` lets your own programs read the touchpad, and only the touchpad. Three fingers left or right change workspace, up shows all workspaces, down all windows.
- **Faster start** (optional): `sudo bash faster-start.sh` stops startup waiting for the network.

## Good to know

- Extra panels are folded into the one left bar, and separate "show desktop" and window-list applets are replaced.
- If you use a dock such as Plank, turn it off yourself if you don't want both.
- Dark mode is switched on, so some websites go dark too.
- To adjust the menu: right-click the lotus → Configure.
- For a slider that dims an external monitor: `sudo apt install ddcutil`, then log out and in. It appears only if the monitor supports it.
- To turn the second screen's bar on or off: right-click the control panel → Configure.
- Super+L locks the screen. The developer console it used to open is Alt+F2, then `lg`.

## Undo

    sudo bash login-screen.sh remove   # only if you turned on the login screen
    sudo bash startup-screen.sh remove # only if you turned on the startup screen
    ./uninstall.sh

This restores your previous settings and removes the theme's files. Settings changed by Sarovar go back to how they were before installing, including panel changes you made since.

## Licence

GNU GPL v3. See [LICENSE](LICENSE) and [CREDITS.md](CREDITS.md).
