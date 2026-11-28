"""Tests for the placeholder and the name check. They need no network.

  python -B -m unittest discover -s pypi-placeholder -v
"""
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make  # noqa: E402
import name_check  # noqa: E402

OWNER = "example-org"


def project(*files, version="0.0.0"):
    return {"info": {"version": version}, "urls": [{"filename": name} for name in files]}


def uploaded_from(repository, kind="GitHub"):
    return {"version": 1, "attestation_bundles": [
        {"publisher": {"kind": kind, "repository": repository, "workflow": "any.yml"},
         "attestations": []}]}


class NameCheck(unittest.TestCase):
    def test_a_name_nobody_registered_is_free(self):
        self.assertEqual(name_check.verdict(None, {}, OWNER)[0], "free")

    def test_ours_when_every_file_came_from_a_repository_of_the_owner(self):
        files = {"a.whl": uploaded_from("example-org/one"), "a.tar.gz": uploaded_from("Example-Org/two")}
        self.assertEqual(name_check.verdict(project(*files), files, OWNER)[0], "ours")

    def test_theirs_when_one_file_came_from_somewhere_else(self):
        files = {"a.whl": uploaded_from("example-org/one"), "a.tar.gz": uploaded_from("someone/one")}
        self.assertEqual(name_check.verdict(project(*files), files, OWNER)[0], "theirs")

    def test_an_owner_whose_name_only_starts_the_same_is_not_the_owner(self):
        files = {"a.whl": uploaded_from("example-org-two/one")}
        self.assertEqual(name_check.verdict(project(*files), files, OWNER)[0], "theirs")

    def test_theirs_when_a_file_has_no_record_of_its_upload(self):
        files = {"a.whl": uploaded_from("example-org/one"), "a.tar.gz": None}
        self.assertEqual(name_check.verdict(project(*files), files, OWNER)[0], "theirs")
        self.assertEqual(name_check.verdict(project("a.whl"), {}, OWNER)[0], "theirs")
        empty = {"a.whl": {"version": 1, "attestation_bundles": []}}
        self.assertEqual(name_check.verdict(project("a.whl"), empty, OWNER)[0], "theirs")

    def test_theirs_when_the_upload_was_not_from_github(self):
        files = {"a.whl": uploaded_from("example-org/one", kind="GitLab")}
        self.assertEqual(name_check.verdict(project(*files), files, OWNER)[0], "theirs")

    def test_what_the_package_says_about_itself_counts_for_nothing(self):
        claims = project("a.whl")
        claims["info"].update({"author": "Ninth Lantern LLC",
                               "project_urls": {"Repository": "https://github.com/example-org/a"}})
        self.assertEqual(name_check.verdict(claims, {"a.whl": None}, OWNER)[0], "theirs")

    def test_a_project_without_files_is_not_ours(self):
        self.assertEqual(name_check.verdict(project(), {}, OWNER)[0], "theirs")

    def test_no_answer_is_not_a_yes(self):
        saved = name_check.look
        name_check.look = lambda name, owner: (_ for _ in ()).throw(OSError("no network"))
        try:
            self.assertEqual(name_check.main(["a", OWNER, "ours"]), 1)
            self.assertEqual(name_check.main(["a", OWNER, "free-or-ours"]), 1)
        finally:
            name_check.look = saved

    def test_free_passes_only_where_free_is_asked_for(self):
        saved = name_check.look
        name_check.look = lambda name, owner: ("free", "not registered")
        try:
            self.assertEqual(name_check.main(["a", OWNER, "free-or-ours"]), 0)
            self.assertEqual(name_check.main(["a", OWNER, "ours"]), 1)
        finally:
            name_check.look = saved


class Placeholder(unittest.TestCase):
    def test_the_source_is_three_files_and_no_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "package")
            make.write("some-name", OWNER, folder)
            self.assertEqual(sorted(os.listdir(folder)), ["LICENSE", "README.md", "pyproject.toml"])
            text = open(os.path.join(folder, "pyproject.toml"), encoding="utf-8").read()
            self.assertIn('name = "some-name"', text)
            self.assertIn('version = "0.0.0"', text)
            self.assertIn('license = "MIT"', text)
            self.assertIn('description = "Placeholder: the real release of some-name is coming. '
                          'Repository: https://github.com/example-org/some-name"', text)
            self.assertIn("Copyright (c) 2026 Ninth Lantern LLC",
                          open(os.path.join(folder, "LICENSE"), encoding="utf-8").read())

    def test_a_name_that_is_not_a_plain_project_name_is_refused(self):
        for bad in ("", "Name", "a b", "a/b", "../a", "a--b", "-a", "a-", "a.b", 'a"b', "a" * 61):
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(SystemExit, msg=bad):
                    make.write(bad, OWNER, os.path.join(tmp, "package"))

    def test_nothing_in_this_folder_names_a_project(self):
        here = os.path.dirname(os.path.abspath(__file__))
        for name in ("make.py", "name_check.py"):
            text = open(os.path.join(here, name), encoding="utf-8").read()
            self.assertNotIn("github.com/sudoleet", text, name)


if __name__ == "__main__":
    unittest.main()
