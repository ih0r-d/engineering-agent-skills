"""GitHub release operations used by the manually dispatched workflow."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from skills import SkillError

SHA = re.compile(r"[0-9a-f]{40}")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


class GitHub:
    def __init__(self, repository: str, token: str) -> None:
        if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository) or not token:
            raise SkillError("A GitHub repository and the workflow token are required")
        self.repository = repository
        self.token = token
        self.opener = build_opener(NoRedirect)

    def request(self, path: str, *, fields: dict[str, Any] | None = None,
                missing_ok: bool = False) -> Any:
        data = json.dumps(fields).encode() if fields is not None else None
        request = Request(f"https://api.github.com/repos/{self.repository}{path}", data=data,
                          method="PATCH" if data is not None else "GET", headers={
                              "Accept": "application/vnd.github+json",
                              "Authorization": f"Bearer {self.token}",
                              "Content-Type": "application/json",
                              "X-GitHub-Api-Version": "2026-03-10",
                              "User-Agent": "engineering-agent-skills-release",
                          })
        try:
            with self.opener.open(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code == 404 and missing_ok:
                return None
            if error.code in {301, 302, 303, 307, 308}:
                raise SkillError(
                    f"GitHub API redirected {self.repository}. Use the repository's current owner/name."
                ) from error
            raise SkillError(f"GitHub API returned HTTP {error.code} for {path}") from error
        except (URLError, TimeoutError, ValueError) as error:
            raise SkillError(f"Could not read GitHub API response for {path}") from error

    def pages(self, path: str) -> list[dict]:
        records = []
        ids = set()
        for page in range(1, 1001):
            batch = self.request(f"{path}?per_page=100&page={page}")
            if not isinstance(batch, list):
                raise SkillError(f"Unexpected GitHub listing for {path}")
            for item in batch:
                if not isinstance(item, dict) or type(item.get("id")) is not int or item["id"] in ids:
                    raise SkillError(f"Incomplete or duplicated GitHub listing for {path}")
                ids.add(item["id"])
                records.append(item)
            if len(batch) < 100:
                return records
        raise SkillError(f"GitHub listing for {path} exceeded the pagination limit")

    def releases(self) -> list[dict]:
        return self.pages("/releases")

    def assets(self, release_id: int) -> list[dict]:
        return self.pages(f"/releases/{release_id}/assets")

    def release(self, release_id: int) -> dict:
        return self.request(f"/releases/{release_id}")

    def default_branch(self) -> tuple[str, str, bool]:
        name = self.request("")["default_branch"]
        branch = self.request(f"/branches/{quote(name, safe='')}")
        commit = branch["commit"]["sha"]
        if branch["name"] != name or not SHA.fullmatch(commit):
            raise SkillError("GitHub did not resolve the default branch")
        return name, commit, branch.get("protected") is True

    def has_release_reviewers(self) -> bool:
        environment = self.request("/environments/release-publication", missing_ok=True)
        return bool(environment and environment.get("name") == "release-publication" and any(
            rule.get("type") == "required_reviewers" and rule.get("reviewers")
            for rule in environment.get("protection_rules", [])
        ))

    def tag_commit(self, tag: str) -> str | None:
        ref = self.request(f"/git/ref/tags/{quote(tag, safe='/')}", missing_ok=True)
        if ref is None:
            return None
        if ref.get("ref") != f"refs/tags/{tag}":
            raise SkillError(f"GitHub did not return the exact tag {tag}")
        obj = ref["object"]
        seen = set()
        while True:
            oid = obj["sha"]
            if not SHA.fullmatch(oid) or oid in seen or len(seen) == 16:
                raise SkillError(f"Could not resolve annotated tag {tag}")
            if obj["type"] == "commit":
                return oid
            if obj["type"] != "tag":
                raise SkillError(f"Tag {tag} does not identify a commit")
            seen.add(oid)
            obj = self.request(f"/git/tags/{oid}")["object"]

    def gh(self, *args: str) -> None:
        env = {**os.environ, "GH_TOKEN": self.token, "GH_HOST": "github.com", "GH_PROMPT_DISABLED": "1",
               "GH_NO_UPDATE_NOTIFIER": "1", "GH_NO_EXTENSION_UPDATE_NOTIFIER": "1"}
        env.pop("GH_DEBUG", None)
        result = subprocess.run(["gh", "release", *args, "--repo", f"github.com/{self.repository}"],
                                env=env, check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        if result.returncode:
            raise SkillError(f"GitHub CLI release {args[0]} failed. Inspect any draft before retrying.")

    def create_draft(self, tag: str, commit: str, title: str, notes: Path) -> None:
        self.gh("create", tag, "--verify-tag", "--target", commit, "--draft", "--latest=false",
                "--title", title, "--notes-file", str(notes))

    def upload(self, tag: str, paths: list[Path]) -> None:
        self.gh("upload", tag, *(str(path) for path in paths))

    def publish(self, release_id: int, *, latest: bool) -> dict:
        return self.request(f"/releases/{release_id}", fields={"draft": False, "make_latest": "true" if latest else "false"})
