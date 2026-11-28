"""An empty placeholder package for one project name on PyPI.

It holds the name, version 0.0.0, the MIT licence, and one line saying that
the real release is coming and where the project's repository is. No code of
any product is in it: the package has no module at all.

  python make.py write  <name> <owner> <folder>   write the package's source
  python make.py verify <name> <folder>           check what was built from it

The name is given when the workflow is started; nothing here names a project.
"""
import os
import re
import shutil
import sys
import tarfile
import zipfile

VERSION = "0.0.0"
HOLDER = "Ninth Lantern LLC"
HERE = os.path.dirname(os.path.abspath(__file__))
# A project name as it is written here: lower case, digits, single hyphens.
NAME = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")
OWNER = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*")


def repository(name, owner):
    return "https://github.com/%s/%s" % (owner, name)


def summary(name, owner):
    return ("Placeholder: the real release of %s is coming. Repository: %s"
            % (name, repository(name, owner)))


def check_words(name, owner):
    if not NAME.fullmatch(name) or len(name) > 60:
        raise SystemExit("not a project name this workflow takes: %r" % name)
    if not OWNER.fullmatch(owner):
        raise SystemExit("not an owner's name: %r" % owner)


def write(name, owner, folder):
    """The source of the placeholder: three small files, and no module."""
    check_words(name, owner)
    os.makedirs(folder)
    with open(os.path.join(folder, "pyproject.toml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            '[build-system]\n'
            'requires = ["setuptools==84.2.1"]\n'
            'build-backend = "setuptools.build_meta"\n'
            '\n'
            '[project]\n'
            'name = "%(name)s"\n'
            'version = "%(version)s"\n'
            'description = "%(summary)s"\n'
            'readme = "README.md"\n'
            'authors = [{ name = "%(holder)s" }]\n'
            'license = "MIT"\n'
            'license-files = ["LICENSE"]\n'
            'classifiers = ["Development Status :: 1 - Planning"]\n'
            '\n'
            '[project.urls]\n'
            'Repository = "%(repository)s"\n'
            '\n'
            '# No module and no package: the distribution holds its own description only.\n'
            '[tool.setuptools]\n'
            'packages = []\n'
            'py-modules = []\n'
            % {"name": name, "version": VERSION, "summary": summary(name, owner),
               "holder": HOLDER, "repository": repository(name, owner)})
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# %s\n\n%s\n" % (name, summary(name, owner)))
    shutil.copyfile(os.path.join(HERE, "LICENSE"), os.path.join(folder, "LICENSE"))


def problems(name, folder):
    """What is wrong with the built files in `folder`; an empty list if nothing is."""
    found = []
    stem = "%s-%s" % (name.replace("-", "_"), VERSION)
    wheel, sdist = stem + "-py3-none-any.whl", stem + ".tar.gz"
    if sorted(os.listdir(folder)) != sorted([wheel, sdist]):
        return ["expected %s and %s, found %s" % (sdist, wheel, sorted(os.listdir(folder)))]

    with zipfile.ZipFile(os.path.join(folder, wheel)) as archive:
        names = archive.namelist()
        info = stem + ".dist-info/"
        outside = [n for n in names if not n.startswith(info)]
        if outside:
            found.append("the wheel holds more than its own description: %s" % outside)
        metadata = archive.read(info + "METADATA").decode("utf-8")
        licence = [n for n in names if n.endswith("/LICENSE")]
        if len(licence) != 1 or HOLDER not in archive.read(licence[0]).decode("utf-8"):
            found.append("the wheel does not carry the licence of %s" % HOLDER)
    head = metadata.split("\n\n", 1)[0]
    for line in ("Name: %s" % name, "Version: %s" % VERSION, "License-Expression: MIT",
                 "Author: %s" % HOLDER):
        if line not in head.splitlines():
            found.append("the wheel's description lacks the line %r" % line)
    if not any(l.startswith("Summary: Placeholder: the real release of %s is coming." % name)
               for l in head.splitlines()):
        found.append("the wheel's description does not say that it is a placeholder")

    with tarfile.open(os.path.join(folder, sdist)) as archive:
        members = [m.name for m in archive.getmembers() if m.isfile()]
    for both in (names, members):
        code = [n for n in both if n.endswith((".py", ".pyc", ".pyd", ".so", ".dll", ".exe"))]
        if code:
            found.append("there is code in it: %s" % code)
    allowed = {"pyproject.toml", "README.md", "LICENSE", "PKG-INFO", "setup.cfg"}
    extra = [m for m in members
             if m.split("/", 1)[-1] not in allowed and ".egg-info/" not in m]
    if extra:
        found.append("the source archive holds more than the placeholder: %s" % extra)
    return found


def main(argv):
    if len(argv) == 4 and argv[0] == "write":
        write(argv[1], argv[2], argv[3])
        print("wrote the placeholder for %s into %s" % (argv[1], argv[3]))
        return 0
    if len(argv) == 3 and argv[0] == "verify":
        found = problems(argv[1], argv[2])
        for line in found:
            print("problem: " + line)
        if not found:
            print("the built files are the placeholder for %s and nothing else" % argv[1])
        return 1 if found else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
