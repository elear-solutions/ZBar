# ZBar Conan — scanner only

Minimal **libzbar** build: QR image scanner, no video, zbarimg, GTK, Qt, Python, Java, or ImageMagick.

## Build

```bash
sudo apt-get install -y autoconf automake libtool pkg-config
# gettext not required (conanfile replaces AM_ICONV)
cd third-party/zbar

# one-shot
conan create . jenkins/local --build=missing

# or install + build (refresh install after recipe/export changes)
INSTALL_CHANNEL=local conan install . jenkins/local -if=build -r=conan_server
conan build . -bf=build
```

Options: `shared` (default `True`), `fPIC` (default `True`).

Static: `-o zbar:shared=False`

Used by `platform/coco/conanfile.py` as `zbar/0.10@jenkins/master`.
