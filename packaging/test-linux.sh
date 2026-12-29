#!/bin/sh
# Run in a clean container, outside the build environment.
set -eu
family=$1
export DEBIAN_FRONTEND=noninteractive
case "$family" in
    debian)
        if ! apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=2 update; then
            test -f /etc/apt/sources.list.d/ubuntu.sources
            sed -i -E 's#https?://(archive|security)\.ubuntu\.com/ubuntu/?#http://mirrors.edge.kernel.org/ubuntu/#g' /etc/apt/sources.list.d/ubuntu.sources
            apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=3 update
        fi
        apt-get -o Acquire::Retries=3 install -y ./locklemur_*_all.deb
        ;;
    fedora) dnf install -y ./locklemur-*.rpm ;;
    arch)
        pacman -Syu --noconfirm
        pacman -U --noconfirm ./locklemur-*.pkg.tar.zst
        ;;
    *) exit 2 ;;
esac
cd /tmp
test -x /usr/bin/locklemur
grep -Fxq 'Categories=Qt;KDE;Utility;' /usr/share/applications/LockLemur.desktop
test -s /usr/share/icons/hicolor/256x256/apps/com.infodatek.locklemur.png
test -s /usr/share/licenses/locklemur/LICENSE
command -v bluetoothctl
locklemur --selftest
case "$family" in
    debian) apt-get remove -y locklemur ;;
    fedora) dnf remove -y locklemur ;;
    arch) pacman -R --noconfirm locklemur ;;
esac
test ! -e /usr/bin/locklemur
test ! -e /usr/share/applications/LockLemur.desktop
test ! -L /usr/share/icons/hicolor/256x256/apps/com.infodatek.locklemur.png
