#!/bin/sh
# Shared payload for all three native Linux packages.
set -eu
dest=${1:?Usage: stage.sh DESTDIR}
case "$dest" in /|.) exit 2 ;; esac
share=$dest/usr/share
app=$share/locklemur
install -Dm755 packaging/launcher "$dest/usr/bin/locklemur"
install -Dm644 packaging/LockLemur.desktop "$share/applications/LockLemur.desktop"
install -Dm644 LICENSE "$share/licenses/locklemur/LICENSE"
install -Dm644 LICENSE "$share/doc/locklemur/copyright"
install -Dm644 README.md README.en.md -t "$share/doc/locklemur"
install -Dm644 locklemur/*.py -t "$app/locklemur"
install -Dm644 locklemur/locale/*.json -t "$app/locklemur/locale"
for size in 16 22 24 32 48 64 128 256 512; do
    file="$size-apps-com.infodatek.locklemur.png"
    install -Dm644 "icons/$file" "$app/icons/$file"
    dir="$share/icons/hicolor/${size}x${size}/apps"
    mkdir -p "$dir"
    ln -s "../../../../locklemur/icons/$file" "$dir/com.infodatek.locklemur.png"
done
