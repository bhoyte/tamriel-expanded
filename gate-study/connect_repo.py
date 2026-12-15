"""Attach this unversioned workspace to the existing repo without publishing changes."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent
REMOTE = "https://github.com/bhoyte/tamriel-expanded.git"


def git(*args, required=True):
    result = subprocess.run(["git", *args],cwd=ROOT,capture_output=True,text=True)
    if required and result.returncode:
        raise SystemExit("Git step failed: "+args[0]+". Check access and working tree.")
    return result.stdout.strip() if not result.returncode else None


def main():
    if (ROOT/".git").exists():
        current = git("remote","get-url","origin",required=False)
        if current not in (REMOTE,REMOTE[:-4]):
            raise SystemExit("Existing Git configuration. No changes made.")
        git("fetch","origin")
        print("Fetched origin. Existing branches unchanged.")
        return
    if git("rev-parse","--show-toplevel",required=False):
        raise SystemExit("Inside another repository. Stopping.")
    refs = git("ls-remote","--symref",REMOTE,"HEAD","refs/heads/*")
    branch = next((line.split()[1][11:] for line in refs.splitlines()
                   if line.startswith("ref: refs/heads/")),None)
    if refs and not branch:
        raise SystemExit("Remote has no default branch. Stopping.")
    git("init","-b",branch or "main")
    git("remote","add","origin",REMOTE)
    if branch:
        git("fetch","origin")
        remote = "origin/"+branch
        files = git("ls-tree","--name-only",remote).splitlines()
        overlap = {p.name.casefold() for p in ROOT.iterdir()} & {f.casefold() for f in files}
        if overlap:
            raise SystemExit("Fetched only. Local paths overlap remote files. Review before checkout.")
        git("switch","--no-overwrite-ignore","-c","pilot/whiterun","--no-track",remote)
    print("Connected. No files staged, committed or pushed.")
    print(git("status","--short","--branch"))

if __name__=="__main__":
    main()
