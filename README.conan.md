# ZBar Conan — scanner only

Minimal **libzbar** build: QR image scanner, no video, zbarimg, GTK, Qt, Python, Java, or ImageMagick.
Static-only (`--disable-shared`). `configure.ac` defaults match that (video/GTK/Python/Qt off).

## Build

```bash
sudo apt-get install -y autoconf automake libtool pkg-config
cd third-party/ZBar

conan create . jenkins/local --build=missing
```

Option: `fPIC` (default `True`).

Used by `platform/coco/conanfile.py` as `zbar/0.10@jenkins/master`.
