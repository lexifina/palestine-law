"""Correct the repeated items in Articles 37 and 103 of the Amended Basic Law (2005 text).

    python -X utf8 tools/constitution/append.py [--commit]

In القانون-الأساسي/القانون-الأساسي-المعدل-2005.md the opening paragraph of Article 37 (vacancy of the office of
President) and of Article 103 (the High Constitutional Court) ran its lettered items (أ- ... ج-) into the same line,
and the items then followed again as their own lines, so each item was printed twice. The official text has
each item once, after the opening paragraph. The script finds every paragraph whose tail, from " أ- ", equals the
lettered paragraphs that follow it joined by spaces, cuts that tail, and prints the articles it changed.

--commit makes one correction commit on top of HEAD with git plumbing (a temporary index; the work tree is not used):
author and committer Lexifina, author date noon in Ramallah on the 2005 text's in-force day, committer date now and
never before HEAD's; a second commit adds this tool. It does not push.
"""
import os
import re
import subprocess
import sys
import time

PATH = "القانون-الأساسي/القانون-الأساسي-المعدل-2005.md"
SUPERSEDES = "1c30a02b732ace2e1eaa2745cd08abefade30f52"
IN_FORCE = "2005-08-13"
SOURCE = "https://ar.wikisource.org/wiki/القانون_الأساسي_الفلسطيني_المعدل_2005"
CHECK = "https://mjr.ogb.gov.ps/Decrees/ViewText/26625"


def git(*args, inp=None, env=None):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], input=inp, capture_output=True, env=env,
                       check=True)
    return r.stdout.decode("utf-8")


def correct(text):
    lines = text.split("\n")
    fixed, article = [], None
    for i, line in enumerate(lines):
        m = re.match(r"#### مادة \((\d+)\)", line)
        if m:
            article = m.group(1)
        if line.startswith("- ") and " أ- " in line:
            head, tail = line.split(" أ- ", 1)
            items = []
            for later in lines[i + 1:]:
                if later == "":
                    continue
                if re.match(r"- [أ-ي]- ", later):
                    items.append(later[2:])
                    continue
                break
            if items and "أ- " + tail == " ".join(items):
                lines[i] = head
                fixed.append(article)
    return "\n".join(lines), fixed


def main():
    head = git("rev-parse", "HEAD").strip()
    old = git("show", "%s:%s" % (head, PATH))
    new, fixed = correct(old)
    print("articles corrected:", fixed)
    if "--commit" not in sys.argv or not fixed:
        return
    floor = int(git("log", "-1", "--format=%ct", head))
    index = os.path.join(git("rev-parse", "--git-dir").strip(), "constitution.index")
    env = dict(os.environ, GIT_INDEX_FILE=index)

    def commit(path, data, msg, adate, n):
        git("read-tree", head, env=env)
        blob = git("hash-object", "-w", "--stdin", inp=data).strip()
        git("update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, path), env=env)
        stamp = max(int(time.time()), floor) + n
        cenv = dict(os.environ, GIT_AUTHOR_NAME="Lexifina", GIT_AUTHOR_EMAIL="palestine-law@lexifina.com",
                    GIT_AUTHOR_DATE=adate or "%d +0000" % stamp, GIT_COMMITTER_NAME="Lexifina",
                    GIT_COMMITTER_EMAIL="palestine-law@lexifina.com", GIT_COMMITTER_DATE="%d +0000" % stamp)
        return git("commit-tree", git("write-tree", env=env).strip(), "-p", head, "-m", msg, env=cenv).strip()

    arts = " and ".join("Art. %s" % a for a in fixed)
    msg = (
        "Correction: القانون الأساسي المعدل لسنة 2005, %s: each lettered item once\n\n"
        "The opening paragraph of %s also held the lettered items (أ- ... ج-) that follow it\n"
        "as their own paragraphs, so each item was printed twice. The opening paragraph now ends where the\n"
        "official text's does, before item أ (as in the official gazette's legislation database, %s);\n"
        "the cut tail equals the item paragraphs word for word, so no wording is added or lost. It supersedes\n"
        "%s for this file.\n"
        "tools/constitution/append.py recreates this commit.\n\n"
        "Kind: correction\nKind: constitution\nIn-force: %s\nCorrects: القانون الأساسي المعدل لسنة 2005 %s..\n"
        "Supersedes: %s\nReason: repeated items (%s) removed\nAct-path: القانون-الأساسي\nFiles: %s\n"
        "Source: %s\n"
        % (arts, arts, CHECK, SUPERSEDES[:12], IN_FORCE, IN_FORCE, SUPERSEDES, arts, PATH, SOURCE)
    )
    head = commit(PATH, new.encode("utf-8"), msg, IN_FORCE + " 12:00:00 +0300", 0)
    print("correction", head)
    tool = open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")
    head = commit("tools/constitution/append.py", tool,
                  "Basic Law: the tool that corrects the repeated items\n\n"
                  "tools/constitution/append.py finds the paragraphs that repeated their lettered items and makes\n"
                  "the correction commit before this one.\n\nKind: documentation\n", None, 1)
    os.remove(index)
    git("update-ref", "refs/heads/main", head)
    print("main", head)


if __name__ == "__main__":
    main()
