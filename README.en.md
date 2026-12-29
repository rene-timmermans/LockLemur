# LockLemur

[Nederlands](README.md) · **English**

<img src="icons/256-apps-com.infodatek.locklemur.png" width="64" alt="LockLemur icon">

Forgot to lock your computer? LockLemur does it for you when you walk away with your phone. It measures the
Bluetooth signal of your phone. You do not have to install anything on the phone itself.

![LockLemur with the status, the settings and the history](docs/screenshots/window.png)

[Countdown](docs/screenshots/countdown.png)

## What it does

**Locking**
- Locks when the signal of your phone stays weak or disappears and you are not using the mouse or keyboard.
- Counts down first. Move the mouse or press a key to cancel.
- Locks once, then waits until your phone is near again.
- Never unlocks. LockLemur is a safety net next to the regular screen lock.

**Tuning**
- Starts in **trial mode**. LockLemur does not lock then, but records when it would have done so.
- Set for each phone below which signal your computer locks, and how long LockLemur waits and counts down.
- The history shows when LockLemur locked and when the signal was weak while you were working.

## Installation

### Linux

Download the package for your distribution from the latest [release](https://github.com/rene-timmermans/LockLemur/releases/latest). Run the
installation command in the download folder and replace `<version>` with the version number on the package.
The package manager installs Python, Qt, BlueZ and the other parts it needs. Then start LockLemur from the
application menu or with `locklemur`.

| Distribution | Install | Remove |
|---|---|---|
| Arch Linux | `sudo pacman -U ./locklemur-<version>-1-any.pkg.tar.zst` | `sudo pacman -R locklemur` |
| Debian 13 and Ubuntu 26.04 | `sudo apt install ./locklemur_<version>-1_all.deb` | `sudo apt remove locklemur` |
| Fedora | `sudo dnf install ./locklemur-<version>-1.noarch.rpm` | `sudo dnf remove locklemur` |

Ubuntu needs the *universe* package source. From the source code, start LockLemur with `./locklemur.sh`.

LockLemur is made for KDE Plasma on Wayland. On desktops without `ext-idle-notify-v1`, such as GNOME and everything on
X11, LockLemur cannot see whether you are working. Cancel the countdown with the button there.

### First start

1. Pair your phone in the Bluetooth settings of your desktop. Turn off audio for the computer on your phone if you do
   not want its sound to play through your computer.
2. Choose the phone in LockLemur and turn on **Start at login**.
3. Leave trial mode on for a few days, then look at the history. Would LockLemur have locked while you were still
   there, or was the signal often weak while you were working? Then choose a lower number for **Lock below signal**.
4. Turn off trial mode.

The signal is a relative value. Nearby it is usually around 0, further away the number becomes negative. The values
differ between phones and Bluetooth adapters.

## Language

LockLemur is available in Dutch and English and starts in Dutch. Choose another language under **Taal**.

## What's new

**[0.1.0](https://github.com/rene-timmermans/LockLemur/releases/tag/v0.1.0)** The first version.

All versions are on the [releases](https://github.com/rene-timmermans/LockLemur/releases) page.

## License

LockLemur is free software under the [GNU General Public License v3.0 or later](LICENSE).

---

[See all programs and downloads on OddWare](https://oddware.homelinux.com/)
