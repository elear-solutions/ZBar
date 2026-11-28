# Scanner-only Automake root (Conan). libzbar + headers only.

ACLOCAL_AMFLAGS = -I config
SUBDIRS = .
lib_LTLIBRARIES =

pkgconfigdir = $(libdir)/pkgconfig
pkgconfig_DATA = zbar.pc

include $(srcdir)/include/Makefile.am.inc
include $(srcdir)/zbar/Makefile.am.inc
