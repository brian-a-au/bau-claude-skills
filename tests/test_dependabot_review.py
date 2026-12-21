"""Tests for standards/dependabot/dependabot_review.py.

Run with: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
import unittest.mock as mock
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "standards" / "dependabot" / "dependabot_review.py"
_spec = importlib.util.spec_from_file_location("dependabot_review", SCRIPT)
assert _spec is not None and _spec.loader is not None
review = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = review  # dataclasses look the module up here
_spec.loader.exec_module(review)

REPO = "example/project"
PACKAGE = "my-project"
TRUSTED = ["ruff", "pytest", "pytest-cov", "pytest-xdist", "hypothesis"]
CHECKS = ["dependabot-policy", "lint", "test (3.12)"]
POLICY = review.Policy(PACKAGE, frozenset(TRUSTED), frozenset(CHECKS))
NOW = datetime(2026, 11, 10, 12, 0, tzinfo=UTC)
ARGS = [
    "--repo", REPO, "--package", PACKAGE, "--pr", "122",
    *[a for name in TRUSTED for a in ("--trusted", name)],
    *[a for name in CHECKS for a in ("--required-check", name)],
]  # fmt: skip


def artifact(name: str, version: str, *, wheel: bool) -> dict:
    suffix = "-py3-none-any.whl" if wheel else ".tar.gz"
    return {
        "url": f"https://files.pythonhosted.org/packages/example/{name.replace('-', '_')}-{version}{suffix}",
        "hash": "sha256:" + "a" * 64,
        "size": 100,
    }


def package(name: str, version: str) -> dict:
    return {
        "name": name,
        "version": version,
        "source": {"registry": "https://pypi.org/simple"},
        "sdist": artifact(name, version, wheel=False),
        "wheels": [artifact(name, version, wheel=True)],
    }


def make_locks() -> tuple[dict, dict]:
    before = {
        "version": 1,
        "revision": 3,
        "requires-python": ">=3.11",
        "package": [
            {
                "name": PACKAGE,
                "dependencies": [{"name": "cjapy"}],
                "dev-dependencies": {"dev": [{"name": name} for name in TRUSTED]},
            },
            package("ruff", "0.16.8"),
            package("cjapy", "0.5.5"),
            package("pytest", "9.1.0"),
            package("pytest-cov", "7.1.0"),
            package("pytest-xdist", "3.8.0"),
            package("hypothesis", "6.170.9"),
        ],
    }
    after = deepcopy(before)
    after["package"][1] = package("ruff", "0.16.9")
    return before, after


def make_pr() -> dict:
    return {
        "number": 122,
        "user": {"id": 49699333, "login": "dependabot[bot]", "type": "Bot"},
        "state": "open",
        "draft": False,
        "changed_files": 1,
        "commits": 1,
        "base": {"ref": "main", "sha": "base", "repo": {"full_name": REPO}},
        "head": {
            "ref": "dependabot/uv/ruff-0.16.9",
            "sha": "head",
            "repo": {"full_name": REPO},
        },
    }


def dependabot_commit(sha: str = "head") -> dict:
    return {
        "sha": sha,
        "author": {"id": 49699333, "login": "dependabot[bot]"},
        "committer": {"login": "web-flow"},
        "commit": {"verification": {"verified": True}},
        "parents": [{"sha": "p"}],
    }


AHEAD = {"behind_by": 0, "status": "ahead", "merge_base_commit": {"sha": "base"}}


def replace_package(lock: dict, name: str, version: str) -> None:
    index = next(i for i, item in enumerate(lock["package"]) if item["name"] == name)
    lock["package"][index] = package(name, version)


def published(lock: dict, uploaded: str, name_index: int = 1) -> list[dict]:
    changed = lock["package"][name_index]
    return [
        {
            "url": item["url"],
            "digests": {"sha256": item["hash"][7:]},
            "size": item["size"],
            "yanked": False,
            "upload_time_iso_8601": uploaded,
        }
        for item in [changed["sdist"], *changed["wheels"]]
    ]


def pypi_response(urls: list[dict]):
    return lambda *_args, **_kwargs: io.StringIO(json.dumps({"urls": urls}))


class LockReviewTest(unittest.TestCase):
    def setUp(self) -> None:
        self.before, self.after = make_locks()

    def test_trusted_updates_within_the_same_major_version(self) -> None:
        for name, version in [
            ("ruff", "0.16.9"),
            ("ruff", "0.17.0"),
            ("pytest", "9.1.1"),
            ("pytest", "9.2.0"),
            ("pytest-cov", "7.1.1"),
            ("pytest-xdist", "3.9.0"),
            ("hypothesis", "6.171.0"),
            ("hypothesis", "6.200.3"),
        ]:
            with self.subTest(name=name, version=version):
                after = deepcopy(self.before)
                replace_package(after, name, version)
                self.assertTrue(review.review_locks(self.before, after, POLICY)[0])

    def test_minor_update_of_trusted_tool_is_eligible(self) -> None:
        before, after = deepcopy(self.before), deepcopy(self.before)
        replace_package(before, "ruff", "0.15.1")
        replace_package(after, "ruff", "0.16.0")
        self.assertTrue(review.review_locks(before, after, POLICY)[0])

    def test_major_update_needs_manual_merge(self) -> None:
        after = deepcopy(self.before)
        replace_package(after, "pytest", "10.0.0")
        eligible, reason = review.review_locks(self.before, after, POLICY)
        self.assertFalse(eligible)
        self.assertIn("pytest", reason)

    def test_reject_versions_that_do_not_move_forward_or_are_not_plain(self) -> None:
        for version in ["0.16.8", "0.16.7", "0.15.9", "1.0.0", "0.16.9rc1", "0.16.9.post1"]:
            with self.subTest(version=version):
                after = deepcopy(self.before)
                replace_package(after, "ruff", version)
                self.assertFalse(review.review_locks(self.before, after, POLICY)[0])

    def test_untrusted_package_needs_manual_merge(self) -> None:
        replace_package(self.after, "cjapy", "0.5.6")
        self.assertFalse(review.review_locks(self.before, self.after, POLICY)[0])

    def test_trusted_names_are_normalized(self) -> None:
        after = deepcopy(self.before)
        replace_package(after, "pytest-cov", "7.1.1")
        policy = review.Policy(PACKAGE, frozenset({"Pytest_Cov"}), frozenset(CHECKS))
        self.assertTrue(review.review_locks(self.before, after, policy)[0])
        self.assertEqual(review.normalize("Pytest_Cov.X"), "pytest-cov-x")

    def test_lock_names_are_normalized(self) -> None:
        self.before["package"][4]["name"] = "Pytest_Cov"
        self.after["package"][4] = {**package("pytest-cov", "7.1.1"), "name": "Pytest_Cov"}
        self.assertTrue(review.review_locks(self.before, self.after, POLICY)[0])

    def test_trusted_tool_on_runtime_path_needs_manual_merge(self) -> None:
        for path in ["direct", "transitive", "optional", "optional-transitive"]:
            with self.subTest(path=path):
                before, after = make_locks()
                for lock in (before, after):
                    root, _, sdk, *_ = lock["package"]
                    if path == "direct":
                        root["dependencies"].append({"name": "ruff"})
                    elif path == "transitive":
                        sdk["dependencies"] = [{"name": "ruff"}]
                    elif path == "optional":
                        root["optional-dependencies"] = {"extra": [{"name": "Ruff"}]}
                    else:
                        sdk["optional-dependencies"] = {"extra": [{"name": "ruff"}]}
                self.assertFalse(review.review_locks(before, after, POLICY)[0])

    def test_trusted_tool_on_another_dependency_group_path_needs_manual_merge(self) -> None:
        for path in ["direct", "transitive", "optional", "other-group", "one-resolution"]:
            with self.subTest(path=path):
                before, after = make_locks()
                for lock in (before, after):
                    root = lock["package"][0]
                    if path == "direct":
                        root["dev-dependencies"]["build"] = [{"name": "Ruff"}]
                    elif path == "other-group":
                        root["dev-dependencies"]["readme-check"] = [{"name": "ruff"}]
                    elif path == "one-resolution":
                        # Only one of two platform resolutions needs the tool.
                        root["dev-dependencies"]["build"] = [{"name": "hatchling"}]
                        lock["package"].append(package("hatchling", "1.33.0"))
                        alternate = package("hatchling", "1.32.0")
                        alternate["dependencies"] = [{"name": "ruff"}]
                        lock["package"].append(alternate)
                    else:
                        root["dev-dependencies"]["build"] = [{"name": "hatchling"}]
                        backend = package("hatchling", "1.33.0")
                        if path == "optional":
                            backend["optional-dependencies"] = {"extra": [{"name": "ruff"}]}
                        else:
                            backend["dependencies"] = [{"name": "ruff"}]
                        lock["package"].append(backend)
                eligible, reason = review.review_locks(before, after, POLICY)
                self.assertFalse(eligible)
                self.assertIn("not exclusively a direct development dependency", reason)

    def test_dev_group_name_is_normalized(self) -> None:
        for lock in (self.before, self.after):
            root = lock["package"][0]
            root["dev-dependencies"] = {"Dev": root["dev-dependencies"]["dev"]}
        self.assertTrue(review.review_locks(self.before, self.after, POLICY)[0])

    def test_unrelated_build_group_allows_dev_update(self) -> None:
        for lock in (self.before, self.after):
            lock["package"][0]["dev-dependencies"]["build"] = [{"name": "hatchling"}]
            lock["package"].append(package("hatchling", "1.33.0"))
        self.assertTrue(review.review_locks(self.before, self.after, POLICY)[0])

    def test_trusted_tool_missing_from_dev_group_needs_manual_merge(self) -> None:
        for lock in (self.before, self.after):
            lock["package"][0]["dev-dependencies"] = {"dev": []}
        self.assertFalse(review.review_locks(self.before, self.after, POLICY)[0])

    def test_reject_other_lockfile_changes(self) -> None:
        for change in ["settings", "revision", "addition", "removal", "dependencies"]:
            with self.subTest(change=change):
                before, after = make_locks()
                if change == "settings":
                    after["requires-python"] = ">=3.15"
                elif change == "revision":
                    after["revision"] = 4
                elif change == "addition":
                    after["package"].append(package("surprise", "1.0.0"))
                elif change == "removal":
                    after["package"].pop()
                elif change == "dependencies":
                    after["package"][1]["dependencies"] = [{"name": "surprise"}]
                self.assertFalse(review.review_locks(before, after, POLICY)[0])

    def test_trusted_tool_from_another_registry_raises(self) -> None:
        self.after["package"][1]["source"] = {"registry": "https://example.com/simple"}
        with self.assertRaises(ValueError):
            review.review_locks(self.before, self.after, POLICY)

    def test_reject_artifact_substitution(self) -> None:
        for url in [
            "http://files.pythonhosted.org/ruff-0.16.9.tar.gz",
            "https://files.pythonhosted.org.example.com/ruff-0.16.9.tar.gz",
            "https://files.pythonhosted.org@evil.example/ruff-0.16.9.tar.gz",
            "https://files.pythonhosted.org/ruff-0.16.8.tar.gz",
            "https://files.pythonhosted.org/other-0.16.9.tar.gz",
            "https://files.pythonhosted.org/ruff-0.16.9.tar.gz?redirect=evil",
        ]:
            with self.subTest(url=url):
                before, after = make_locks()
                after["package"][1]["sdist"]["url"] = url
                with self.assertRaises(ValueError):
                    review.review_locks(before, after, POLICY)

    def test_bad_hash_and_size_of_trusted_tool_raise(self) -> None:
        for field, value in [("hash", "sha256:xyz"), ("size", 0), ("size", "100")]:
            with self.subTest(field=field, value=value):
                before, after = make_locks()
                after["package"][1]["sdist"][field] = value
                with self.assertRaises(ValueError):
                    review.review_locks(before, after, POLICY)

    def test_untrusted_package_with_bad_artifact_stays_manual(self) -> None:
        replace_package(self.after, "cjapy", "0.5.6")
        self.after["package"][2]["sdist"]["hash"] = "bad"
        self.assertFalse(review.review_locks(self.before, self.after, POLICY)[0])

    def test_boolean_size_is_rejected(self) -> None:
        self.after["package"][1]["sdist"]["size"] = True
        with self.assertRaises(ValueError):
            review.review_locks(self.before, self.after, POLICY)

    def test_wrong_package_fails_even_when_settings_changed(self) -> None:
        self.after["requires-python"] = ">=3.15"
        policy = review.Policy("other-project", frozenset(TRUSTED), frozenset(CHECKS))
        with self.assertRaises(ValueError):
            review.review_locks(self.before, self.after, policy)

    def test_reject_duplicate_resolution(self) -> None:
        self.after["package"].append(deepcopy(self.after["package"][1]))
        with self.assertRaisesRegex(ValueError, "Duplicate package resolution"):
            review.review_locks(self.before, self.after, POLICY)

    def test_wrong_package_fails_even_for_untrusted_change(self) -> None:
        replace_package(self.after, "cjapy", "0.5.6")
        policy = review.Policy("other-project", frozenset(TRUSTED), frozenset(CHECKS))
        with self.assertRaises(ValueError):
            review.review_locks(self.before, self.after, policy)

    def test_missing_root_package_is_an_error(self) -> None:
        policy = review.Policy("other-project", frozenset(TRUSTED), frozenset(CHECKS))
        with self.assertRaises(ValueError):
            review.review_locks(self.before, self.after, policy)

    def test_unchanged_multiple_runtime_resolutions_allow_dev_update(self) -> None:
        for lock in (self.before, self.after):
            alternate = deepcopy(lock["package"][2])
            alternate["version"] = "0.5.4"
            lock["package"].append(alternate)
        self.after["package"].reverse()
        self.assertTrue(review.review_locks(self.before, self.after, POLICY)[0])

    def test_changed_multiple_runtime_resolution_needs_manual_review(self) -> None:
        for lock in (self.before, self.after):
            alternate = deepcopy(lock["package"][2])
            alternate["version"] = "0.5.4"
            lock["package"].append(alternate)
        self.after["package"][-1]["version"] = "0.5.3"
        self.assertFalse(review.review_locks(self.before, self.after, POLICY)[0])

    def test_every_runtime_resolution_excludes_its_dependencies(self) -> None:
        for optional in (False, True):
            with self.subTest(optional=optional):
                before, after = make_locks()
                for lock in (before, after):
                    alternate = deepcopy(lock["package"][2])
                    alternate["version"] = "0.5.4"
                    if optional:
                        alternate["optional-dependencies"] = {"extra": [{"name": "ruff"}]}
                    else:
                        alternate["dependencies"] = [{"name": "ruff"}]
                    lock["package"].append(alternate)
                self.assertFalse(review.review_locks(before, after, POLICY)[0])

    def test_multiple_changed_dev_resolutions_need_manual_review(self) -> None:
        for lock in (self.before, self.after):
            lock["package"].append(package("ruff", "0.16.7"))
        eligible, reason = review.review_locks(self.before, self.after, POLICY)
        self.assertFalse(eligible)
        self.assertIn("multiple resolutions", reason)


class IdentityTest(unittest.TestCase):
    def test_reject_untrusted_pr_identity(self) -> None:
        def mutate(pr: dict, change: str) -> None:
            if change == "author":
                pr["user"] = {"login": "someone", "type": "User"}
            elif change == "fork":
                pr["head"]["repo"]["full_name"] = "someone/project"
            elif change == "deleted_fork":
                pr["head"]["repo"] = None
            elif change == "draft":
                pr["draft"] = True
            elif change == "closed":
                pr["state"] = "closed"
            elif change == "base":
                pr["base"]["ref"] = "release"
            elif change == "other_repo":
                pr["base"]["repo"]["full_name"] = "someone/project"
            else:
                pr["head"]["ref"] = "dependabot/github_actions/checkout"

        self.assertTrue(review.pr_identity(make_pr(), REPO))
        for change in ["author", "fork", "deleted_fork", "draft", "closed", "base", "other_repo", "actions"]:
            with self.subTest(change=change):
                pr = make_pr()
                mutate(pr, change)
                self.assertFalse(review.pr_identity(pr, REPO))

    def test_dependabot_commits_pass(self) -> None:
        self.assertTrue(review.commits_by_dependabot([dependabot_commit()] * 2, 2))

    def test_owner_commit_on_branch_needs_manual_merge(self) -> None:
        owner = {
            "author": {"id": 1, "login": "brian-a-au"},
            "committer": {"login": "web-flow"},
            "commit": {"verification": {"verified": True}},
            "parents": [{"sha": "a"}, {"sha": "b"}],
        }
        owner["sha"] = "head"
        commits = [dependabot_commit("first"), owner]
        self.assertFalse(review.commits_by_dependabot(commits, 2))
        pr = make_pr()
        pr["commits"] = 2
        with (
            mock.patch.object(review, "read_commits", return_value=commits),
            mock.patch.object(review, "gh_json", side_effect=AssertionError("no files read")),
        ):
            eligible, reason = review.evaluate_pr(REPO, pr, POLICY)
        self.assertFalse(eligible)
        self.assertIn("commit", reason.lower())

    def test_commit_count_mismatch_needs_manual_merge(self) -> None:
        self.assertFalse(review.commits_by_dependabot([dependabot_commit()], 2))
        self.assertFalse(review.commits_by_dependabot([dependabot_commit()] * 2, 1))
        self.assertFalse(review.commits_by_dependabot([], 0))

    def test_unverified_dependabot_commit_needs_manual_merge(self) -> None:
        commit = dependabot_commit()
        commit["commit"]["verification"]["verified"] = False
        self.assertFalse(review.commits_by_dependabot([commit], 1))

    def test_commit_identity_must_match_every_field(self) -> None:
        for change in ["id", "login", "committer", "parents", "no_author"]:
            with self.subTest(change=change):
                commit = dependabot_commit()
                if change == "id":
                    commit["author"]["id"] = 1
                elif change == "login":
                    commit["author"]["login"] = "dependabot"
                elif change == "committer":
                    commit["committer"]["login"] = "someone"
                elif change == "parents":
                    commit["parents"] = []
                else:
                    commit["author"] = None
                self.assertFalse(review.commits_by_dependabot([commit], 1))

    def test_read_commits_joins_paginated_pages(self) -> None:
        stdout = json.dumps([{"a": 1}]) + json.dumps([{"a": 2}, {"a": 3}]) + "\n"
        with mock.patch.object(
            review.subprocess, "run", return_value=mock.Mock(stdout=stdout)
        ) as run:
            commits = review.read_commits(REPO, 122)
        self.assertEqual([c["a"] for c in commits], [1, 2, 3])
        command = run.call_args.args[0]
        self.assertIn("--paginate", command)
        self.assertIn(f"repos/{REPO}/pulls/122/commits?per_page=100", command)

    def test_commit_list_must_end_at_the_reviewed_head(self) -> None:
        pr = make_pr()
        with (
            mock.patch.object(review, "read_commits", return_value=[dependabot_commit("other")]),
            mock.patch.object(review, "gh_json", side_effect=AssertionError("no files read")),
        ):
            eligible, reason = review.evaluate_pr(REPO, pr, POLICY)
        self.assertFalse(eligible)
        self.assertIn("commit", reason.lower())

    def test_multiple_files_skip_without_fetching_code(self) -> None:
        pr = make_pr()
        pr["changed_files"] = 2
        api = mock.Mock(side_effect=AssertionError("Must not fetch PR files"))
        with (
            mock.patch.object(review, "gh_json", api),
            mock.patch.object(review, "read_commits", return_value=[dependabot_commit()]),
        ):
            self.assertFalse(review.evaluate_pr(REPO, pr, POLICY)[0])
        api.assert_not_called()

    def test_renamed_or_added_file_needs_manual_merge(self) -> None:
        for status in ("added", "renamed", "removed"):
            with self.subTest(status=status):
                files = [{"filename": "uv.lock", "status": status}]
                with (
                    mock.patch.object(review, "gh_json", return_value=files),
                    mock.patch.object(review, "read_commits", return_value=[dependabot_commit()]),
                ):
                    self.assertFalse(review.evaluate_pr(REPO, make_pr(), POLICY)[0])

    def test_wrong_file_needs_manual_merge(self) -> None:
        files = [{"filename": "pyproject.toml", "status": "modified"}]
        with (
            mock.patch.object(review, "gh_json", return_value=files),
            mock.patch.object(review, "read_commits", return_value=[dependabot_commit()]),
        ):
            self.assertFalse(review.evaluate_pr(REPO, make_pr(), POLICY)[0])


class PypiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.before, self.after = make_locks()

    def test_registry_provenance(self) -> None:
        for change in ["none", "hash", "size", "url", "yanked"]:
            with self.subTest(change=change):
                urls = published(self.after, "2026-01-01T00:00:00.000000Z")
                if change == "hash":
                    urls[0]["digests"]["sha256"] = "b" * 64
                elif change == "size":
                    urls[0]["size"] = 200
                elif change == "url":
                    urls[0]["url"] = "https://example.com/other.tar.gz"
                elif change == "yanked":
                    urls[0]["yanked"] = True
                with mock.patch.object(review, "urlopen", pypi_response(urls)):
                    if change == "none":
                        self.assertIsNone(review.verify_pypi_artifacts(self.before, self.after))
                    else:
                        with self.assertRaisesRegex(ValueError, "PyPI metadata"):
                            review.verify_pypi_artifacts(self.before, self.after)

    def test_release_age_gate(self) -> None:
        for age, waits in [
            (timedelta(days=3), False),
            (timedelta(days=30), False),
            (timedelta(days=3) - timedelta(seconds=1), True),
            (timedelta(hours=1), True),
        ]:
            with self.subTest(age=age):
                uploaded = (NOW - age).isoformat().replace("+00:00", "Z")
                urls = published(self.after, uploaded)
                with mock.patch.object(review, "urlopen", pypi_response(urls)):
                    reason = review.verify_pypi_artifacts(self.before, self.after, now=NOW)
                if waits:
                    self.assertEqual(reason, "ruff was released less than 3 days ago")
                else:
                    self.assertIsNone(reason)

    def test_min_release_age_is_three_days(self) -> None:
        self.assertEqual(review.MIN_RELEASE_AGE, timedelta(days=3))

    def test_release_age_gate_fails_closed_on_bad_upload_time(self) -> None:
        for uploaded in ["2026-01-01T00:00:00", None]:
            with self.subTest(uploaded=uploaded):
                urls = published(self.after, "2026-01-01T00:00:00Z")
                for item in urls:
                    if uploaded is None:
                        del item["upload_time_iso_8601"]
                    else:
                        item["upload_time_iso_8601"] = uploaded
                with mock.patch.object(review, "urlopen", pypi_response(urls)):
                    with self.assertRaises((KeyError, ValueError)):
                        review.verify_pypi_artifacts(self.before, self.after, now=NOW)

    def test_too_new_release_needs_manual_merge(self) -> None:
        files = [{"filename": "uv.lock", "status": "modified"}]
        with (
            mock.patch.object(review, "gh_json", return_value=files),
            mock.patch.object(review, "read_commits", return_value=[dependabot_commit()]),
            mock.patch.object(
                review, "read_lock", lambda _repo, sha: self.before if sha == "base" else self.after
            ),
            mock.patch.object(
                review, "verify_pypi_artifacts", lambda *_a: "ruff was released less than 3 days ago"
            ),
        ):
            self.assertEqual(
                review.evaluate_pr(REPO, make_pr(), POLICY),
                (False, "ruff was released less than 3 days ago"),
            )


class MergeTest(unittest.TestCase):
    def test_changed_commit_cannot_be_merged(self) -> None:
        for ref in ["head", "base"]:
            with self.subTest(ref=ref):
                pr = make_pr()
                current = deepcopy(pr)
                current[ref]["sha"] = "changed"
                api, run = mock.Mock(return_value=current), mock.Mock()
                with (
                    mock.patch.object(review, "gh_json", api),
                    mock.patch.object(review.subprocess, "run", run),
                ):
                    with self.assertRaisesRegex(ValueError, "changed during review"):
                        review.merge(REPO, pr)
                self.assertEqual(api.call_count, 1)
                run.assert_not_called()

    def test_changed_identity_cannot_be_merged(self) -> None:
        pr = make_pr()
        current = deepcopy(pr)
        current["user"] = {"login": "someone", "type": "User"}
        run = mock.Mock()
        with (
            mock.patch.object(review, "gh_json", return_value=current),
            mock.patch.object(review.subprocess, "run", run),
        ):
            with self.assertRaisesRegex(ValueError, "identity changed"):
                review.merge(REPO, pr)
        run.assert_not_called()

    def test_merge_is_bound_to_reviewed_commit(self) -> None:
        pr = make_pr()
        api = mock.Mock(side_effect=[pr, AHEAD])
        run = mock.Mock()
        with (
            mock.patch.object(review, "gh_json", api),
            mock.patch.object(review.subprocess, "run", run),
        ):
            review.merge(REPO, pr)
        command = run.call_args.args[0]
        self.assertEqual(command[command.index("--match-head-commit") + 1], "head")
        self.assertIn("--squash", command)
        self.assertNotIn("--auto", command)
        self.assertNotIn("--admin", command)

    def test_merge_compares_with_current_main(self) -> None:
        pr = make_pr()
        api = mock.Mock(side_effect=[pr, AHEAD])
        with (
            mock.patch.object(review, "gh_json", api),
            mock.patch.object(review.subprocess, "run", mock.Mock()),
        ):
            review.merge(REPO, pr)
        self.assertEqual(api.call_args_list[1].args[0], f"repos/{REPO}/compare/main...head")

    def test_merge_waits_when_main_moved_past_the_reviewed_base(self) -> None:
        pr = make_pr()
        moved = {**AHEAD, "merge_base_commit": {"sha": "newer"}}
        run = mock.Mock()
        with (
            mock.patch.object(review, "gh_json", mock.Mock(side_effect=[pr, moved])),
            mock.patch.object(review.subprocess, "run", run),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            review.merge(REPO, pr)
        run.assert_not_called()

    def test_no_reported_checks_is_not_ready(self) -> None:
        run = mock.Mock(
            return_value=mock.Mock(
                returncode=1, stdout="", stderr="no required checks reported on the 'x' branch"
            )
        )
        with mock.patch.object(review.subprocess, "run", run):
            self.assertFalse(review.checks_ready(REPO, 122, frozenset(CHECKS)))

    def test_gh_error_while_reading_checks_raises(self) -> None:
        for code in (1, 4):
            with self.subTest(code=code):
                run = mock.Mock(
                    return_value=mock.Mock(returncode=code, stdout="", stderr="HTTP 502", args=[])
                )
                with mock.patch.object(review.subprocess, "run", run):
                    with self.assertRaises(review.subprocess.CalledProcessError):
                        review.checks_ready(REPO, 122, frozenset(CHECKS))

    def test_merge_does_not_approve(self) -> None:
        pr = make_pr()
        api = mock.Mock(side_effect=[pr, AHEAD])
        with (
            mock.patch.object(review, "gh_json", api),
            mock.patch.object(review.subprocess, "run", mock.Mock()),
        ):
            review.merge(REPO, pr)
        for call in api.call_args_list:
            self.assertNotIn("/reviews", call.args[0])
            self.assertEqual(len(call.args), 1, "merge must not POST a payload")

    def test_behind_branch_cannot_be_merged(self) -> None:
        pr = make_pr()
        api = mock.Mock(side_effect=[pr, {"behind_by": 1, "status": "diverged", "merge_base_commit": {"sha": "base"}}])
        run = mock.Mock()
        with (
            mock.patch.object(review, "gh_json", api),
            mock.patch.object(review.subprocess, "run", run),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            review.merge(REPO, pr)
        self.assertEqual(api.call_count, 2)
        run.assert_not_called()

    def test_incomplete_checks_are_not_ready(self) -> None:
        required = frozenset(CHECKS)
        for state in ["PENDING", "FAILURE", "SKIPPED", "CANCELLED"]:
            with self.subTest(state=state):
                checks = [{"name": name, "state": "SUCCESS"} for name in CHECKS]
                checks[0]["state"] = state
                run = mock.Mock(return_value=mock.Mock(returncode=0, stdout=json.dumps(checks)))
                with mock.patch.object(review.subprocess, "run", run):
                    self.assertFalse(review.checks_ready(REPO, 122, required))

    def test_missing_check_is_not_ready(self) -> None:
        checks = [{"name": name, "state": "SUCCESS"} for name in CHECKS if name != "lint"]
        run = mock.Mock(return_value=mock.Mock(returncode=0, stdout=json.dumps(checks)))
        with mock.patch.object(review.subprocess, "run", run):
            self.assertFalse(review.checks_ready(REPO, 122, frozenset(CHECKS)))

    def test_all_checks_successful_is_ready(self) -> None:
        checks = [{"name": name, "state": "SUCCESS"} for name in CHECKS]
        run = mock.Mock(return_value=mock.Mock(returncode=0, stdout=json.dumps(checks)))
        with mock.patch.object(review.subprocess, "run", run):
            self.assertTrue(review.checks_ready(REPO, 122, frozenset(CHECKS)))

    def test_nonzero_exit_is_not_ready(self) -> None:
        checks = [{"name": name, "state": "SUCCESS"} for name in CHECKS]
        run = mock.Mock(return_value=mock.Mock(returncode=8, stdout=json.dumps(checks)))
        with mock.patch.object(review.subprocess, "run", run):
            self.assertFalse(review.checks_ready(REPO, 122, frozenset(CHECKS)))


class ReadLockTest(unittest.TestCase):
    def test_reads_a_base64_file(self) -> None:
        import base64

        content = {"type": "file", "encoding": "base64", "size": 10,
                   "content": base64.b64encode(b"version = 1\n").decode()}  # fmt: skip
        with mock.patch.object(review, "gh_json", return_value=content):
            self.assertEqual(review.read_lock(REPO, "abc"), {"version": 1})

    def test_rejects_non_file_and_large_lockfiles(self) -> None:
        for change in [{"type": "symlink"}, {"encoding": "none"}, {"size": 2_000_000}]:
            with self.subTest(change=change):
                content = {"type": "file", "encoding": "base64", "size": 10, "content": ""}
                content.update(change)
                with mock.patch.object(review, "gh_json", return_value=content):
                    with self.assertRaises(ValueError):
                        review.read_lock(REPO, "abc")


class EventTest(unittest.TestCase):
    def test_stale_workflow_event_ignored(self) -> None:
        event = {
            "workflow_run": {
                "event": "pull_request",
                "conclusion": "success",
                "head_sha": "old",
                "head_repository": {"full_name": REPO},
            }
        }
        with mock.patch.object(review, "gh_json", lambda *_a: [make_pr()]):
            self.assertEqual(review.resolve_pr(REPO, event), (None, None))

    def test_current_workflow_event_resolves(self) -> None:
        event = {
            "workflow_run": {
                "event": "pull_request",
                "conclusion": "success",
                "head_sha": "head",
                "head_repository": {"full_name": REPO},
            }
        }
        with mock.patch.object(review, "gh_json", lambda *_a: [make_pr()]):
            self.assertEqual(review.resolve_pr(REPO, event), (122, "head"))

    def test_deleted_fork_workflow_event_is_ignored(self) -> None:
        event = {"workflow_run": {"event": "pull_request", "conclusion": "success",
                                  "head_sha": "head", "head_repository": None}}  # fmt: skip
        with mock.patch.object(review, "gh_json", mock.Mock(side_effect=AssertionError)):
            self.assertEqual(review.resolve_pr(REPO, event), (None, None))

    def test_fork_pr_with_the_same_head_does_not_block_resolution(self) -> None:
        fork = make_pr()
        fork["number"] = 5
        fork["head"]["repo"]["full_name"] = "someone/project"
        event = {"workflow_run": {"event": "pull_request", "conclusion": "success",
                                  "head_sha": "head", "head_repository": {"full_name": REPO}}}  # fmt: skip
        with mock.patch.object(review, "gh_json", lambda *_a: [fork, make_pr()]):
            self.assertEqual(review.resolve_pr(REPO, event), (122, "head"))

    def test_deleted_pr_author_is_not_dependabot(self) -> None:
        pr = make_pr()
        pr["user"] = None
        self.assertFalse(review.pr_identity(pr, REPO))

    def test_user_id_must_match(self) -> None:
        pr = make_pr()
        pr["user"]["id"] = 1
        self.assertFalse(review.pr_identity(pr, REPO))

    def test_pull_request_event_resolves_to_its_head(self) -> None:
        event = {"pull_request": {"number": 7, "head": {"sha": "abc"}}}
        self.assertEqual(review.resolve_pr(REPO, event), (7, "abc"))
        self.assertEqual(review.resolve_pr(REPO, {}), (None, None))

    def test_failed_workflow_never_fetches_pr(self) -> None:
        event = {"workflow_run": {"event": "pull_request", "conclusion": "failure"}}
        api = mock.Mock()
        with mock.patch.object(review, "gh_json", api):
            self.assertEqual(review.resolve_pr(REPO, event), (None, None))
        api.assert_not_called()


class MainTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.summary = Path(tmp.name) / "summary.md"
        env = mock.patch.dict(
            os.environ, {"GITHUB_STEP_SUMMARY": str(self.summary)}, clear=False
        )
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("GITHUB_REPOSITORY", None)
        self.before, self.after = make_locks()

    def run_main(self, argv: list[str], uploaded: str, *, urls: list[dict] | None = None):
        files = [{"filename": "uv.lock", "status": "modified"}]

        def api(endpoint: str, *_payload):
            return make_pr() if endpoint.endswith("/pulls/122") else files

        urls = urls if urls is not None else published(self.after, uploaded)
        stderr = io.StringIO()
        with (
            mock.patch.object(review, "gh_json", api),
            mock.patch.object(review, "read_commits", return_value=[dependabot_commit()]),
            mock.patch.object(
                review, "read_lock", lambda _r, sha: self.before if sha == "base" else self.after
            ),
            mock.patch.object(review, "urlopen", pypi_response(urls)),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(stderr),
        ):
            return review.main(argv), stderr.getvalue()

    def test_old_release_is_eligible(self) -> None:
        code, _ = self.run_main(ARGS, "2026-01-01T00:00:00Z")
        self.assertEqual(code, 0)
        self.assertIn("eligible for auto-merge", self.summary.read_text())

    def test_trusted_names_in_arguments_are_normalized(self) -> None:
        self.after = deepcopy(self.before)
        replace_package(self.after, "pytest-cov", "7.1.1")
        argv = ["--repo", REPO, "--package", PACKAGE, "--pr", "122", "--trusted", "Pytest_Cov",
                "--required-check", "lint"]  # fmt: skip
        self.before["package"][0]["dev-dependencies"] = {"dev": [{"name": "pytest-cov"}]}
        self.after["package"][0]["dev-dependencies"] = {"dev": [{"name": "pytest-cov"}]}
        code, _ = self.run_main(argv, "", urls=published(self.after, "2026-01-01T00:00:00Z", 4))
        self.assertEqual(code, 0)
        self.assertIn("eligible for auto-merge", self.summary.read_text())

    def test_too_new_release_passes_as_manual(self) -> None:
        uploaded = (datetime.now(UTC) - timedelta(days=2)).isoformat().replace("+00:00", "Z")
        code, _ = self.run_main(ARGS, uploaded)
        self.assertEqual(code, 0)
        self.assertIn("manual merge required", self.summary.read_text())

    def test_integrity_error_exits_1(self) -> None:
        urls = published(self.after, "2026-01-01T00:00:00Z")
        urls[0]["digests"]["sha256"] = "b" * 64
        code, stderr = self.run_main(ARGS, "", urls=urls)
        self.assertEqual(code, 1)
        self.assertIn("Dependabot review failed", stderr)

    def test_api_error_exits_1(self) -> None:
        with (
            mock.patch.object(review, "gh_json", side_effect=OSError("down")),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(review.main(ARGS), 1)

    def test_apply_merges_only_when_checks_are_ready(self) -> None:
        for ready in (True, False):
            with self.subTest(ready=ready):
                merge = mock.Mock()
                with (
                    mock.patch.object(review, "checks_ready", return_value=ready),
                    mock.patch.object(review, "merge", merge),
                ):
                    code, _ = self.run_main([*ARGS, "--apply"], "2026-01-01T00:00:00Z")
                self.assertEqual(code, 0)
                self.assertEqual(merge.called, ready)

    def test_manual_result_never_merges(self) -> None:
        merge = mock.Mock()
        self.after["package"][2] = package("cjapy", "0.5.6")
        with mock.patch.object(review, "merge", merge):
            code, _ = self.run_main([*ARGS, "--apply"], "2026-01-01T00:00:00Z")
        self.assertEqual(code, 0)
        merge.assert_not_called()

    def test_missing_required_check_argument_exits_2(self) -> None:
        argv = ["--repo", REPO, "--package", PACKAGE, "--trusted", "ruff"]
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                review.main(argv)
        self.assertEqual(caught.exception.code, 2)

    def test_bad_repo_argument_exits_2(self) -> None:
        argv = [a if a != REPO else "not-a-repo" for a in ARGS]
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                review.main(argv)
        self.assertEqual(caught.exception.code, 2)

    def test_repo_differing_from_environment_exits_2(self) -> None:
        with (
            mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "other/repo"}),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            with self.assertRaises(SystemExit) as caught:
                review.main(ARGS)
        self.assertEqual(caught.exception.code, 2)

    def test_environment_repo_is_compared_without_case(self) -> None:
        with mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO.upper()}):
            self.assertEqual(review.parse_args(ARGS).repo, REPO)

    def test_other_bad_arguments_exit_2(self) -> None:
        base = ["--package", PACKAGE, "--trusted", "ruff", "--required-check", "lint"]
        for argv in [
            ["--repo", "../evil", "--pr", "1", *base],
            ["--repo", "-x/y", "--pr", "1", *base],
            ["--repo", REPO, "--pr", "1", "--package", PACKAGE, "--trusted", "ru/ff",
             "--required-check", "lint"],
            ["--repo", REPO, "--pr", "0", *base],
            ["--repo", REPO, "--pr", "1", "--package", "", "--trusted", "ruff", "--required-check", "x"],
            ["--repo", REPO, *base],  # no --pr and no GITHUB_EVENT_PATH
        ]:
            with self.subTest(argv=argv):
                with mock.patch.dict(os.environ, {}, clear=False):
                    os.environ.pop("GITHUB_EVENT_PATH", None)
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit) as caught:
                            review.main(argv)
                self.assertEqual(caught.exception.code, 2)

    def test_lookup_error_exits_1(self) -> None:
        with (
            mock.patch.object(review, "gh_json", side_effect=IndexError("x")),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(review.main(ARGS), 1)

    def test_repo_matching_environment_is_accepted(self) -> None:
        with mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO}):
            self.assertEqual(review.parse_args(ARGS).repo, REPO)


if __name__ == "__main__":
    unittest.main()
