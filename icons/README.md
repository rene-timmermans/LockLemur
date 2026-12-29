# LockLemur icon

The full-size artwork is `locklemur.png`. To regenerate the application and
desktop icons, run this from the repository root with ImageMagick 7.

```sh
for size in 16 22 24 32 48 64 128 256 512; do
    magick icons/locklemur.png -filter Lanczos -resize "${size}x${size}" -strip \
        "PNG32:icons/${size}-apps-com.infodatek.locklemur.png"
done
```
