import pathlib, subprocess, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import collect

BENCH = "on:\n  inputs:\n    runner:\n      options:\n        - ubuntu-24.04\n        - sengi-basic-2-ubuntu-2404\n{extra}jobs:\n  steps: {steps}\n"


class SameWorkload(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.old_root = collect.ROOT
        collect.ROOT = self.root
        self.git("init", "-q")
        (self.root / ".github/workflows").mkdir(parents=True)
        (self.root / "config").mkdir()
        (self.root / "config/projects.json").write_text("{}")

    def tearDown(self):
        collect.ROOT = self.old_root
        self.tmp.cleanup()

    def git(self, *a):
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)

    def commit(self, extra="", steps="1"):
        (self.root / ".github/workflows/bench.yml").write_text(BENCH.format(extra=extra, steps=steps))
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")
        return subprocess.run(["git", "-C", str(self.root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()

    def test_added_runner_option_is_the_same_workload(self):
        a = self.commit()
        b = self.commit(extra="        - sengi-premium-8-ubuntu-2404\n")
        self.assertTrue(collect.same_workload(a, b))

    def test_changed_steps_is_a_different_workload(self):
        a = self.commit()
        b = self.commit(extra="        - sengi-premium-8-ubuntu-2404\n", steps="2")
        self.assertFalse(collect.same_workload(a, b))

    def test_changed_projects_is_a_different_workload(self):
        a = self.commit()
        (self.root / "config/projects.json").write_text('{"x": 1}')
        b = self.commit()
        self.assertFalse(collect.same_workload(a, b))


if __name__ == "__main__":
    unittest.main()
