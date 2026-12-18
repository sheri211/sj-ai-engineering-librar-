from pathlib import Path
import shutil

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildPyWithSkillAssets(build_py):
    """Bundle the authored domain skills into the distributable package."""

    def run(self):
        source = Path(__file__).resolve().parents[2] / "skills"
        target = Path(__file__).resolve().parent / "sj_trader" / "skill_assets"
        if not source.is_dir():
            raise RuntimeError(f"Required SJ Trader skill assets missing: {source}")
        shutil.copytree(source, target, dirs_exist_ok=True)
        super().run()


setup(cmdclass={"build_py": BuildPyWithSkillAssets})
