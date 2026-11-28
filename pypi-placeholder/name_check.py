"""Whose is a project name on PyPI? Read from what PyPI itself publishes.

  python name_check.py <name> <owner> ours           exit 0 only if it is ours
  python name_check.py <name> <owner> free-or-ours   exit 0 if it is free or ours

It prints one word first (free, ours or theirs) and then the reason.

A name is "ours" when every file of the project's newest version was uploaded
by a workflow of a repository of <owner> on GitHub. PyPI records that itself
when a file arrives through a trusted publisher (its provenance), so the
answer does not rest on anything the uploader wrote into the package: a name,
an author or an address in a description proves nothing. No token and no
sign-in is used; both addresses are public.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

INDEX = "https://pypi.org"


def get(url):
    """The JSON at `url`, or None if there is nothing there (404)."""
    request = urllib.request.Request(url, headers={
        "User-Agent": "pypi-name-check", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def verdict(project, provenance, owner):
    """("free" | "ours" | "theirs", why).

    project: PyPI's JSON for the name, or None if the name is not registered.
    provenance: {file name: PyPI's provenance JSON for that file, or None}.
    """
    if project is None:
        return "free", "the name is not registered on PyPI"
    version = str((project.get("info") or {}).get("version") or "?")
    files = [str(entry.get("filename") or "") for entry in project.get("urls") or []]
    if not files:
        return "theirs", "version %s has no files, so nothing says who uploaded it" % version
    for name in files:
        bundles = (provenance.get(name) or {}).get("attestation_bundles") or []
        if not bundles:
            return "theirs", "%s carries no record of where it was uploaded from" % name
        for bundle in bundles:
            publisher = bundle.get("publisher") or {}
            repository = str(publisher.get("repository") or "")
            if publisher.get("kind") != "GitHub" or "/" not in repository \
                    or repository.split("/", 1)[0].lower() != owner.lower():
                return "theirs", "%s was uploaded from %s, which is not a repository of %s" % (
                    name, repository or "an unnamed place", owner)
    return "ours", "version %s: every file was uploaded from a repository of %s" % (version, owner)


def look(name, owner):
    quoted = urllib.parse.quote(name, safe="")
    project = get("%s/pypi/%s/json" % (INDEX, quoted))
    provenance = {}
    if project is not None:
        version = urllib.parse.quote(str(project["info"]["version"]), safe="")
        for entry in project.get("urls") or []:
            provenance[entry["filename"]] = get("%s/integrity/%s/%s/%s/provenance" % (
                INDEX, quoted, version, urllib.parse.quote(entry["filename"], safe="")))
    return verdict(project, provenance, owner)


def main(argv):
    if len(argv) != 3 or argv[2] not in ("ours", "free-or-ours"):
        print(__doc__)
        return 2
    name, owner, wanted = argv
    try:
        state, why = look(name, owner)
    except Exception as exc:                       # no answer is not a yes
        print("unknown\nPyPI could not be asked: %s" % exc)
        return 1
    print(state)
    print("%s on PyPI: %s" % (name, why))
    good = ("ours",) if wanted == "ours" else ("free", "ours")
    return 0 if state in good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
