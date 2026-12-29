# LockLemur

**Nederlands** · [English](README.en.md)

<img src="icons/256-apps-com.infodatek.locklemur.png" width="64" alt="LockLemur-icoon">

Vergeten je computer te vergrendelen? LockLemur doet het alsnog als je met je telefoon wegloopt. Het meet daarvoor
het Bluetooth-signaal van je telefoon. Op de telefoon zelf hoef je niets te installeren.

![LockLemur met de status, de instellingen en de geschiedenis](docs/screenshots/window.png)

[Aftellen](docs/screenshots/countdown.png)

## Wat het kan

**Vergrendelen**
- Vergrendelt als het signaal van je telefoon zwak blijft of wegvalt en je de muis en het toetsenbord niet gebruikt.
- Telt eerst af. Beweeg de muis of druk op een toets om te annuleren.
- Vergrendelt één keer en wacht daarna tot je telefoon weer dichtbij is.
- Ontgrendelt nooit. LockLemur is een vangnet naast de gewone schermvergrendeling.

**Afstellen**
- Begint in de **proefstand**. LockLemur vergrendelt dan niet, maar houdt bij wanneer het dat gedaan zou hebben.
- Stel per telefoon in onder welk signaal je computer vergrendelt, en hoelang LockLemur wacht en aftelt.
- In de geschiedenis zie je wanneer LockLemur vergrendelde en wanneer het signaal zwak was terwijl je bezig was.

## Installeren

### Linux

Download het pakket voor jouw distributie bij de nieuwste [release](https://github.com/rene-timmermans/LockLemur/releases/latest). Voer het
installatiecommando uit in de downloadmap en vervang `<versie>` door het versienummer op het pakket.
De pakketbeheerder installeert Python, Qt, BlueZ en de andere benodigde onderdelen. Start LockLemur daarna via
het toepassingenmenu of met `locklemur`.

| Distributie | Installeren | Verwijderen |
|---|---|---|
| Arch Linux | `sudo pacman -U ./locklemur-<versie>-1-any.pkg.tar.zst` | `sudo pacman -R locklemur` |
| Debian 13 en Ubuntu 26.04 | `sudo apt install ./locklemur_<versie>-1_all.deb` | `sudo apt remove locklemur` |
| Fedora | `sudo dnf install ./locklemur-<versie>-1.noarch.rpm` | `sudo dnf remove locklemur` |

Op Ubuntu is de pakketbron *universe* nodig. Vanuit de broncode start je LockLemur met `./locklemur.sh`.

LockLemur is gemaakt voor KDE Plasma op Wayland. Op desktops zonder `ext-idle-notify-v1`, zoals GNOME en alles op
X11, ziet LockLemur niet of je bezig bent. Annuleer het aftellen daar met de knop.

### Eerste start

1. Koppel je telefoon in de Bluetooth-instellingen van je desktop. Zet audio voor de computer uit op je telefoon als
   je het geluid niet via je computer wilt horen.
2. Kies de telefoon in LockLemur en zet **Starten bij aanmelden** aan.
3. Laat de proefstand een paar dagen aan staan en kijk daarna in de geschiedenis. Zou LockLemur vergrendeld hebben
   terwijl je er nog zat, of was het signaal vaak zwak terwijl je bezig was? Kies dan een lager getal bij
   **Vergrendelen onder signaal**.
4. Zet de proefstand uit.

Het signaal is een relatieve waarde. Dichtbij is die meestal rond 0, verderop wordt het getal negatief. De waarden
verschillen per telefoon en per Bluetooth-adapter.

## Taal

LockLemur is er in het Nederlands en Engels en start in het Nederlands. Kies een andere taal bij **Taal**.

## Wat er nieuw is

**[0.1.0](https://github.com/rene-timmermans/LockLemur/releases/tag/v0.1.0)** De eerste versie.

Alle versies staan bij de [releases](https://github.com/rene-timmermans/LockLemur/releases).

## Licentie

LockLemur is vrije software onder de [GNU General Public License v3.0 of later](LICENSE).

---

[Bekijk alle programma’s en downloads op OddWare](https://oddware.homelinux.com/)
