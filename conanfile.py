import os

from conans import ConanFile, AutoToolsBuildEnvironment
from conans.errors import ConanException

# Public automake include_HEADERS minus GTK/Qt bindings (HAVE_GTK/HAVE_QT are off).
_PUBLIC_HEADERS = (
    "zbar.h",
    "zbar/Scanner.h",
    "zbar/Decoder.h",
    "zbar/Exception.h",
    "zbar/Symbol.h",
    "zbar/Image.h",
    "zbar/ImageScanner.h",
    "zbar/Video.h",
    "zbar/Window.h",
    "zbar/Processor.h",
)

# libzbar image scanner only — no zbarcam/zbarimg, UI, bindings, or ImageMagick.
_SCANNER_CONFIGURE_ARGS = [
    "--disable-video",
    "--without-jpeg",
    "--without-imagemagick",
    "--without-gtk",
    "--without-python",
    "--without-qt",
    "--without-java",
    "--without-xshm",
    "--without-xv",
    "--enable-codes=qrcode",
    "--disable-shared",
    "--enable-static",
]


class ZbarConan(ConanFile):
    name = "zbar"
    version = "0.10"
    license = "LGPL-2.1"
    author = "Elear Solutions Tech Private Limited"
    url = "https://github.com/elear-solutions/zbar"
    homepage = "https://github.com/mchehab/zbar"
    description = "ZBar libzbar scanner core static only (QR decode, no X/video/UI)"
    topics = ("barcode", "qrcode", "scanner")
    settings = "os", "compiler", "build_type", "arch"
    options = {"fPIC": [True, False]}
    default_options = {"fPIC": True}
    generators = "make"

    # config/ is not exported wholesale — it holds Linux-only symlinks.
    # autoreconf generates the rest; only config.rpath is shipped.
    exports_sources = (
        "configure.ac",
        "Makefile.am",
        "zbar.pc.in",
        "config/config.rpath",
        "include",
        "zbar",
    )

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def configure(self):
        del self.settings.compiler.libcxx
        del self.settings.compiler.cppstd

    def build(self):
        autotools = AutoToolsBuildEnvironment(self)
        if self.options.get_safe("fPIC", True):
            autotools.fpic = True
        self.run("rm -rf autom4te.cache && autoreconf -fsi")

        autotools.configure(args=list(_SCANNER_CONFIGURE_ARGS), use_default_install_dirs=True)
        autotools.make()
        autotools.install()

    def package(self):
        install_prefix = os.path.join(self.build_folder, "package")
        if os.path.isdir(install_prefix):
            include_src = os.path.join("package", "include")
            lib_src = os.path.join("package", "lib")
        else:
            include_src = "include"
            lib_src = "lib"

        for header in _PUBLIC_HEADERS:
            self.copy(os.path.basename(header),
                      dst=os.path.join("include", os.path.dirname(header)),
                      src=os.path.join(include_src, os.path.dirname(header) or "."))
        self.copy("libzbar.a", dst="lib", src=lib_src, keep_path=False)

        pkg_lib = os.path.join(self.package_folder, "lib")
        static_lib = os.path.join(pkg_lib, "libzbar.a")
        if not os.path.isfile(static_lib):
            raise ConanException(
                "zbar package is missing libzbar.a under %s (static build failed)" % pkg_lib
            )

        if os.path.isdir(pkg_lib) and any(
            name.startswith("libzbar.so") for name in os.listdir(pkg_lib)
        ):
            raise ConanException(
                "zbar package must be static-only; found libzbar.so* under %s" % pkg_lib
            )

        self.output.info("Packaged libzbar.a (static only)")

    def package_info(self):
        self.cpp_info.libdirs = ["lib"]
        self.cpp_info.libs = ["zbar"]
        libs = []
        if self.settings.os in ("Linux", "FreeBSD", "SunOS"):
            libs.extend(["m", "pthread"])
        if self.settings.os == "Macos":
            libs.append("pthread")
        # glibc has iconv in libc; macOS / some BSDs need -liconv for static libzbar.a
        if self.settings.os in ("Macos", "FreeBSD", "SunOS"):
            libs.append("iconv")
        if libs:
            self.cpp_info.system_libs = libs
