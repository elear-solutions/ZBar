import os
import shutil

from conans import ConanFile, AutoToolsBuildEnvironment, tools
from conans.errors import ConanException

# libzbar image scanner only — no zbarcam/zbarimg, UI, bindings, or ImageMagick.
_SCANNER_MAKEFILE_AM = """\
# Scanner-only Automake root (Conan). libzbar + headers only.

ACLOCAL_AMFLAGS = -I config
SUBDIRS = .
lib_LTLIBRARIES =

pkgconfigdir = $(libdir)/pkgconfig
pkgconfig_DATA = zbar.pc

include $(srcdir)/include/Makefile.am.inc
include $(srcdir)/zbar/Makefile.am.inc
"""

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
    "--enable-shared",
    "--disable-static",
]


class ZbarConan(ConanFile):
    name = "zbar"
    version = "0.10"
    license = "LGPL-2.1"
    author = "Elear Solutions Tech Private Limited"
    url = "https://github.com/elear-solutions/zbar"
    homepage = "https://github.com/mchehab/zbar"
    description = "ZBar libzbar scanner core shared only (QR decode, no X/video/UI)"
    topics = ("barcode", "qrcode", "scanner")
    settings = "os", "compiler", "build_type", "arch"
    options = {"fPIC": [True, False]}
    default_options = {"fPIC": True}
    generators = "make"

    exports_sources = (
        "configure.ac",
        "Makefile.am.scanner",
        "zbar.pc.in",
        "COPYING",
        "config",
        "include",
        "zbar",
    )

    def export_sources(self):
        self.copy("configure.ac")
        self.copy("Makefile.am.scanner")
        self.copy("zbar.pc.in")
        self.copy("COPYING")
        self.copy("*", src="config", dst="config")
        self.copy("*", src="include", dst="include")
        self.copy("*", src="zbar", dst="zbar")

    def _write_scanner_makefile(self, dest_dir):
        path = os.path.join(dest_dir, "Makefile.am.scanner")
        with open(path, "w") as f:
            f.write(_SCANNER_MAKEFILE_AM)

    def _sync_sources_to_build_folder(self):
        """conan install -if=build + conan build may not copy sources; use recipe tree."""
        if os.path.isfile(os.path.join(self.build_folder, "configure.ac")):
            return

        self.output.warn(
            "Sources missing in build folder; copying from %s (re-run "
            "'conan install . jenkins/local -if=build' after recipe changes)"
            % self.recipe_folder
        )
        for name in ("configure.ac", "zbar.pc.in", "COPYING"):
            shutil.copy2(os.path.join(self.recipe_folder, name), self.build_folder)
        scanner_src = os.path.join(self.recipe_folder, "Makefile.am.scanner")
        if os.path.isfile(scanner_src):
            shutil.copy2(scanner_src, self.build_folder)
        else:
            self._write_scanner_makefile(self.build_folder)
        for subdir in ("config", "include", "zbar"):
            src = os.path.join(self.recipe_folder, subdir)
            dst = os.path.join(self.build_folder, subdir)
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst)

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def configure(self):
        del self.settings.compiler.libcxx
        del self.settings.compiler.cppstd

    def _patch_configure_ac(self):
        path = "configure.ac"
        tools.replace_in_file(
            path,
            "AM_INIT_AUTOMAKE([1.10 -Wall -Werror foreign subdir-objects std-options dist-bzip2])",
            "AM_INIT_AUTOMAKE([1.10 foreign subdir-objects])",
            strict=False,
        )
        tools.replace_in_file(
            path,
            'AM_CFLAGS="-Wall -Wno-parentheses -Werror"',
            'AM_CFLAGS="-Wall -Wno-parentheses -Wno-unused-but-set-variable -Wno-unused-variable"',
            strict=False,
        )
        tools.replace_in_file(path, "AC_PROG_CXX\n", "", strict=False)
        tools.replace_in_file(
            path,
            "AM_PROG_CC_C_O\n",
            "AM_PROG_CC_C_O\nAM_PROG_AR\n",
            strict=False,
        )
        # Avoid gettext/autopoint (AM_ICONV); libc or GNU libiconv provides iconv.
        tools.replace_in_file(
            path,
            "AM_ICONV()",
            """AC_CHECK_HEADERS([iconv.h], [], [AC_MSG_FAILURE([iconv.h required])])
AC_CHECK_LIB([iconv], [libiconv_open], [LTLIBICONV=-liconv], [LTLIBICONV=])
AC_SUBST([LTLIBICONV])""",
            strict=False,
        )
        tools.replace_in_file(
            path,
            "AC_CHECK_LIB([iconv], [iconv_open], [LTLIBICONV=-liconv], [LTLIBICONV=])",
            "AC_CHECK_LIB([iconv], [libiconv_open], [LTLIBICONV=-liconv], [LTLIBICONV=])",
            strict=False,
        )
        tools.replace_in_file(
            path,
            """AC_CONFIG_FILES([
Makefile
java/Makefile
zbar.pc
zbar-gtk.pc
zbar-qt.pc
doc/doxygen.conf
])""",
            """AC_CONFIG_FILES([
Makefile
zbar.pc
])""",
            strict=False,
        )
        # Scanner-only: no X11 window/processor (no -lX11 in libzbar.so).
        tools.replace_in_file(
            path,
            """AS_IF([test "x$win32" != "xno"],
  [have_x="no"],
  [AC_PATH_XTRA
   AH_BOTTOM([#ifndef X_DISPLAY_MISSING
# define HAVE_X
#endif
])])""",
            """have_x="no" """,
            strict=False,
        )
        content = tools.load(path)
        for block in (
            "dnl avoid doc rebuilds unless revision info changes\nAC_CONFIG_COMMANDS([doc/version.xml]",
            "AC_CONFIG_COMMANDS([doc/reldate.xml]",
        ):
            start = content.find(block)
            if start == -1:
                continue
            end = content.find(")\n", start) + 2
            content = content[:start] + content[end:]
        tools.save(path, content)

    def build(self):
        self._sync_sources_to_build_folder()
        if not os.path.isfile(os.path.join(self.build_folder, "Makefile.am.scanner")):
            self._write_scanner_makefile(self.build_folder)
        self.run("cp -f Makefile.am.scanner Makefile.am")
        self._patch_configure_ac()

        autotools = AutoToolsBuildEnvironment(self)
        if self.options.get_safe("fPIC", True):
            autotools.fpic = True
        if self.settings.os == "Macos":
            # libzbar.so must link iconv explicitly (QR text uses iconv_open).
            autotools.flags.append("-liconv")
            autotools.ldflags.append("-liconv")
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

        self.copy("*.h", dst="include", src=include_src)
        if self.settings.os == "Macos":
            self.copy("libzbar*.dylib", dst="lib", src=lib_src)
        else:
            self.copy("libzbar.so*", dst="lib", src=lib_src)
        self.copy("COPYING", dst="licenses")

        pkg_lib = os.path.join(self.package_folder, "lib")
        if not os.path.isdir(pkg_lib):
            raise ConanException("zbar package is missing lib/ under %s" % self.package_folder)
        names = os.listdir(pkg_lib)
        has_shared = any(
            name.startswith("libzbar.so") or name.endswith(".dylib") for name in names
        )
        if not has_shared:
            raise ConanException(
                "zbar package is missing libzbar.so* or libzbar.dylib under %s" % pkg_lib
            )
        if os.path.isfile(os.path.join(pkg_lib, "libzbar.a")):
            raise ConanException(
                "zbar package must be shared-only; found libzbar.a under %s" % pkg_lib
            )

        self.output.info("Packaged libzbar shared library (LGPL, no static archive)")

    def package_info(self):
        self.cpp_info.libdirs = ["lib"]
        self.cpp_info.libs = ["zbar"]
        if self.settings.os in ("Linux", "FreeBSD", "SunOS"):
            self.cpp_info.system_libs = ["m", "pthread"]