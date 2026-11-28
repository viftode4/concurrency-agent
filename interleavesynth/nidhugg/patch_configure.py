"""Patch nidhugg configure.ac for autoconf 2.71 compatibility.

AC_CHECK_HEADERS([ \ on its own line generates a spurious backslash-space
token as the first loop iteration in the generated configure script, causing
#include < > which fails with 'expected >'.
"""
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "configure.ac"
txt = open(path).read()
txt_new = txt.replace('AC_CHECK_HEADERS([ \\\n', 'AC_CHECK_HEADERS([\n')
n = (txt.count('AC_CHECK_HEADERS([ \\') - txt_new.count('AC_CHECK_HEADERS([ \\'))
open(path, 'w').write(txt_new)
print(f"Patched {path}: {n} replacement(s)")
