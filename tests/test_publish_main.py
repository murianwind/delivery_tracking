"""배포 브랜치 반영 인수 테스트 (BDD: Given dev·main 상태 / When 반영 스크립트를 돌리면 / Then main 내용).

대상: .github/scripts/publish_main.sh. 실행: python -m unittest discover -s tests -v
"""
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, ".github", "scripts", "publish_main.sh")
GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")


def git(cwd, *args):
    return subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True, text=True,
                          env=GIT_ENV).stdout.strip()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


@unittest.skipUnless(shutil.which("git") and shutil.which("bash") and shutil.which("tar"), "git, bash, tar 필요")
class PublishMainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.origin = os.path.join(self.tmp, "origin.git")
        subprocess.run(["git", "init", "-q", "--bare", self.origin], check=True)
        seed = os.path.join(self.tmp, "seed")
        subprocess.run(["git", "clone", "-q", self.origin, seed], check=True, capture_output=True)
        write(os.path.join(seed, "mod_basic.py"), "v1\n")
        write(os.path.join(seed, ".github", "workflows", "ci.yml"), "ci\n")
        write(os.path.join(seed, "tests", "test_a.py"), "t\n")
        write(os.path.join(seed, ".gitignore"), "*.db\n")
        write(os.path.join(seed, "seed.db"), "data\n")
        git(seed, "add", "-A", "-f")
        git(seed, "commit", "-qm", "v1")
        git(seed, "push", "-q", "origin", "HEAD:main", "HEAD:dev")
        self.seed = seed
        # 전환 절차: 첫 반영 전에 main에서 .github·tests를 빼는 "publish: " 커밋을 넣는다.
        self.commit_on_main("publish: 배포 브랜치 전환 (.github·tests 제외)", remove_github=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def clone(self, name, branch, *extra, url=None):
        path = os.path.join(self.tmp, name)
        subprocess.run(["git", "clone", "-q", *extra, "--branch", branch, url or self.origin, path], check=True,
                       capture_output=True)
        return path

    def advance_dev(self, text):
        write(os.path.join(self.seed, "mod_basic.py"), text)
        git(self.seed, "commit", "-qam", text.strip())
        git(self.seed, "push", "-q", "origin", "HEAD:dev")
        return git(self.seed, "rev-parse", "HEAD")

    def publish(self, sha):
        # 워크플로처럼 작업 폴더를 상대 경로로 넘긴다.
        self.runs = getattr(self, "runs", 0) + 1
        src = self.clone(f"src-{self.runs}", "dev")
        dst = self.clone(f"dst-{self.runs}", "main")
        git(src, "fetch", "-q", "origin", sha)
        return subprocess.run(["bash", SCRIPT, os.path.basename(src), os.path.basename(dst), sha],
                              cwd=self.tmp, capture_output=True, text=True, env=GIT_ENV)

    def commit_on_main(self, subject, remove_github=False, files=("hotfix.py",), empty=False):
        self.main_works = getattr(self, "main_works", 0) + 1
        work = self.clone(f"main-work-{self.main_works}", "main")
        if remove_github:
            git(work, "rm", "-rq", "--ignore-unmatch", ".github", "tests")
        elif not empty:
            for name in files:
                write(os.path.join(work, name), "x\n")
            git(work, "add", "-A")
        git(work, "commit", "-q", "--allow-empty", "-m", subject)
        git(work, "push", "-q", "origin", "HEAD:main")
        return git(work, "rev-parse", "HEAD")

    def main_files(self):
        return sorted(git(self.origin, "ls-tree", "-r", "--name-only", "main").splitlines())

    def test_given_dev_ahead_then_main_gets_new_commit_without_github_and_tests(self):
        # Given: 설치본이 main을 얕게 clone해 둔 상태에서 dev가 앞서 나갔다
        # 일반 경로의 로컬 clone은 --depth를 무시하므로 file:// 주소로 얕게 clone한다.
        install = self.clone("install", "main", "--depth", "1", url=pathlib.Path(self.origin).as_uri())
        self.assertEqual(git(install, "rev-parse", "--is-shallow-repository"), "true")
        sha = self.advance_dev("v2\n")
        # When
        result = self.publish(sha)
        # Then: .github와 tests만 빠지고, 강제 추적 파일은 남고, 설치본은 fast-forward로 받는다
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.main_files(), [".gitignore", "mod_basic.py", "seed.db"])
        self.assertEqual(git(self.origin, "show", "main:mod_basic.py"), "v2")
        git(install, "pull", "-q", "--ff-only")
        self.assertFalse(os.path.exists(os.path.join(install, "tests")))

    def test_given_old_dev_commit_then_main_is_not_changed(self):
        # Given: 예전 실행의 커밋(v2) 뒤로 dev가 v3까지 나갔다
        old_sha = self.advance_dev("v2\n")
        self.advance_dev("v3\n")
        before = git(self.origin, "rev-parse", "main")
        # When: 예전 실행을 다시 돌린다
        result = self.publish(old_sha)
        # Then
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.origin, "rev-parse", "main"), before)

    def test_given_no_change_then_no_commit(self):
        first = self.publish(git(self.seed, "rev-parse", "HEAD"))
        self.assertEqual(first.returncode, 0, first.stderr)
        before = git(self.origin, "rev-parse", "main")
        again = self.publish(git(self.seed, "rev-parse", "HEAD"))
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(git(self.origin, "rev-parse", "main"), before)


    def test_given_file_deleted_on_dev_then_deleted_on_main(self):
        self.assertEqual(self.publish(git(self.seed, "rev-parse", "HEAD")).returncode, 0)
        git(self.seed, "rm", "-q", "seed.db")
        git(self.seed, "commit", "-qm", "remove seed")
        git(self.seed, "push", "-q", "origin", "HEAD:dev")
        result = self.publish(git(self.seed, "rev-parse", "HEAD"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.main_files(), [".gitignore", "mod_basic.py"])

    def test_given_dependabot_config_on_dev_then_only_it_stays_in_main_github(self):
        # Given: dev에 Dependabot 설정(.github/dependabot.yml)이 있다
        self.add_dependabot_on_dev()
        # When
        result = self.publish(git(self.seed, "rev-parse", "HEAD"))
        # Then: Dependabot은 기본 브랜치(main)의 설정만 읽으므로 .github 중 이 파일만 main에 남는다
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.main_files(), [".github/dependabot.yml", ".gitignore", "mod_basic.py", "seed.db"])
        self.assertEqual(git(self.origin, "show", "main:.github/dependabot.yml"), "version: 2")

    def add_dependabot_on_dev(self):
        write(os.path.join(self.seed, ".github", "dependabot.yml"), "version: 2\n")
        git(self.seed, "add", "-A")
        git(self.seed, "commit", "-qm", "dependabot")
        git(self.seed, "push", "-q", "origin", "HEAD:dev")

    def test_given_dependabot_config_deleted_on_dev_then_deleted_on_main(self):
        # Given: dependabot.yml이 main에 반영된 상태
        self.add_dependabot_on_dev()
        self.assertEqual(self.publish(git(self.seed, "rev-parse", "HEAD")).returncode, 0)
        # When: dev에서 파일을 지우고 반영한다
        git(self.seed, "rm", "-q", ".github/dependabot.yml")
        git(self.seed, "commit", "-qm", "remove dependabot")
        git(self.seed, "push", "-q", "origin", "HEAD:dev")
        result = self.publish(git(self.seed, "rev-parse", "HEAD"))
        # Then: main에서도 사라진다
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.main_files(), [".gitignore", "mod_basic.py", "seed.db"])

    def test_given_recovery_after_direct_commit_then_only_dependabot_config_comes_back(self):
        # Given: dev에 dependabot.yml이 있고, main 직접 커밋(.github 포함)으로 반영이 막혔다
        self.add_dependabot_on_dev()
        self.assertEqual(self.publish(git(self.seed, "rev-parse", "HEAD")).returncode, 0)
        self.commit_on_main("fix: main에 직접 머지", files=(".github/workflows/ci.yml", "hotfix.py"))
        write(os.path.join(self.seed, "hotfix.py"), "x\n")
        git(self.seed, "add", "-A")
        git(self.seed, "commit", "-qm", "fix: 직접 변경을 dev로 옮김")
        git(self.seed, "push", "-q", "origin", "HEAD:dev")
        # When: README의 복구 절차(.github·tests 전체 삭제 커밋) 뒤 반영한다
        self.commit_on_main("publish: 직접 변경을 dev로 옮김", remove_github=True)
        result = self.publish(git(self.seed, "rev-parse", "HEAD"))
        # Then: dependabot.yml만 다시 생기고 .github/workflows는 없다
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.main_files(), [".github/dependabot.yml", ".gitignore", "hotfix.py", "mod_basic.py", "seed.db"])

    def assert_direct_commit_blocks_publish(self, files):
        # Given: 배포 커밋 뒤에 main에 직접 넣은 커밋이 있다
        self.assertEqual(self.publish(git(self.seed, "rev-parse", "HEAD")).returncode, 0)
        direct = self.commit_on_main("fix: main에 직접 머지", files=files)
        sha = self.advance_dev("v2\n")
        # When
        result = self.publish(sha)
        # Then: 덮어쓰지 않고 실패하며, 복구 방법을 알려 준다
        self.assertNotEqual(result.returncode, 0)
        output = result.stdout + result.stderr
        self.assertIn("fix: main에 직접 머지", output)
        self.assertIn("publish: ", output)
        self.assertEqual(git(self.origin, "rev-parse", "main"), direct)

    def test_given_direct_commit_on_published_main_then_fails_and_main_unchanged(self):
        self.assert_direct_commit_blocks_publish(("hotfix.py",))

    def test_given_direct_commit_bringing_back_github_then_fails_and_main_unchanged(self):
        self.assert_direct_commit_blocks_publish((".github/workflows/ci.yml", "hotfix.py"))

    def test_given_main_before_transition_then_fails(self):
        # Given: 전환 커밋 없이 dev와 같은 내용(.github 포함)의 main
        git(self.seed, "push", "-q", "-f", "origin", "HEAD:main")
        before = git(self.origin, "rev-parse", "main")
        sha = self.advance_dev("v2\n")
        # When
        result = self.publish(sha)
        # Then
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(git(self.origin, "rev-parse", "main"), before)

    def test_given_direct_change_moved_to_dev_and_empty_publish_commit_then_publishes(self):
        # Given: 직접 커밋으로 막힌 뒤, 그 변경을 dev로 옮기고 main에 "publish: " 빈 커밋을 넣었다
        self.assertEqual(self.publish(git(self.seed, "rev-parse", "HEAD")).returncode, 0)
        self.commit_on_main("fix: main에 직접 머지")
        self.assertNotEqual(self.publish(self.advance_dev("v2\n")).returncode, 0)
        write(os.path.join(self.seed, "hotfix.py"), "x\n")
        git(self.seed, "add", "-A")
        git(self.seed, "commit", "-qm", "fix: 직접 변경을 dev로 옮김")
        git(self.seed, "push", "-q", "origin", "HEAD:dev")
        self.commit_on_main("publish: 직접 변경을 dev로 옮김", empty=True)
        # When
        result = self.publish(git(self.seed, "rev-parse", "HEAD"))
        # Then
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.main_files(), [".gitignore", "hotfix.py", "mod_basic.py", "seed.db"])
        self.assertEqual(git(self.origin, "show", "main:mod_basic.py"), "v2")

    def test_given_github_brought_back_then_recovery_commit_removes_it_and_publishes(self):
        # Given: .github가 다시 들어온 직접 커밋으로 막혔고, 변경(hotfix.py)을 dev로 옮겼다
        self.assertEqual(self.publish(git(self.seed, "rev-parse", "HEAD")).returncode, 0)
        self.commit_on_main("fix: main에 직접 머지", files=(".github/workflows/ci.yml", "hotfix.py"))
        write(os.path.join(self.seed, "hotfix.py"), "x\n")
        git(self.seed, "add", "-A")
        git(self.seed, "commit", "-qm", "fix: 직접 변경을 dev로 옮김")
        git(self.seed, "push", "-q", "origin", "HEAD:dev")
        # When: 안내대로 main에서 .github·tests를 빼고 "publish: " 커밋을 넣은 뒤 반영한다
        self.commit_on_main("publish: 직접 변경을 dev로 옮김", remove_github=True)
        result = self.publish(self.advance_dev("v2\n"))
        # Then: 반영 커밋은 워크플로 파일을 건드리지 않고, main에는 .github가 없다
        self.assertEqual(result.returncode, 0, result.stderr)
        changed = git(self.origin, "diff", "--name-only", "main~1", "main").splitlines()
        self.assertFalse([name for name in changed if name.startswith(".github/")])
        self.assertEqual(self.main_files(), [".gitignore", "hotfix.py", "mod_basic.py", "seed.db"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
