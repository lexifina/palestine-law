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

    python -X utf8 tools/constitution/append.py --declaration-2025

writes the Constitutional Declaration No. 1 of 2025 and القانون-الأساسي/notes.json and README.md from the Gazette
texts held in this repository (see the section at the end of this file).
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


if __name__ == "__main__" and "--declaration-2025" not in sys.argv:
    main()


# ---------------------------------------------------------------------------------------------------------------
# Constitutional Declaration No. 1 of 2025 and the Basic Law notes
#
#     python -X utf8 tools/constitution/append.py --declaration-2025
#
# Writes, in the work tree, from Gazette texts that this repository already holds:
#   التشريعات/2025/إعلانات-1.md   Constitutional Declaration No. 1 of 2025 (Gazette issue 231, 2025-10-27, pp. 4-5),
#                                 cut from الوقائع-الفلسطينية/2025/العدد-231.md (the issue's PDF text layer);
#   القانون-الأساسي/notes.json    status and Gazette notes for the Basic Law;
#   القانون-الأساسي/README.md     names the folder's files and notes.json.
# Every quoted passage is checked against the held Gazette text and the counts are printed ("N/N match").
# Then commit, oldest first: the declaration (author: the declaration, noon in Ramallah on 2025-10-27), then the
# notes and this tool (Kind: documentation).
# ---------------------------------------------------------------------------------------------------------------
import json

G231 = "الوقائع-الفلسطينية/2025/العدد-231.md"
G19 = "الوقائع-الفلسطينية/2018/عدد-ممتاز-19.md"
DECL_PATH = "التشريعات/2025/إعلانات-1.md"
DECL_2024 = "التشريعات/2024/إعلانات-1.md"
BL = "القانون-الأساسي"
MAQAM_DECL = "https://maqam.najah.edu/legislation/1965/"
MAQAM_G231 = "https://maqam.najah.edu/official-gazette/274/"
PDF_G231 = "https://maqam.najah.edu/media/uploads/offizial_gazette/231_%D9%85%D8%B9_%D8%B4%D8%B9%D8%A7%D8%B1__compressed.pdf"
PDF_G19 = "https://maqam.najah.edu/media/uploads/offizial_gazette/19.pdf"
PDF_BL2002 = "https://maqam.najah.edu/media/uploads/2020/11/legislations/F__Documents_8046292b-3fd8-4dab-af6c-84dab7220585.pdf"
PDF_BL2003 = "https://maqam.najah.edu/media/uploads/2020/11/legislations/%D8%A7%D9%84%D9%82%D8%A7%D9%86%D9%88%D9%86_%D8%A7%D9%84%D9%85%D8%B9%D8%AF%D9%84.pdf"
PDF_BL2005 = "https://maqam.najah.edu/media/uploads/2020/11/legislations/%D8%A7%D9%84%D9%85%D8%B9%D8%AF%D9%84_%D9%84%D8%B9%D8%A7%D9%85_2005.pdf"

DECL_FRONT = """---
title: "إعلان دستوري رقم (1) لسنة 2025م."
type: "قانون عام"
subtype: "إعلانات"
number: "1"
year: "2025"
status: "ساري النفاذ في الضفة الغربية وغزة"
subject: "القانون الدستوري"
gazette: "منشور في العدد رقم 231 من جريدة الوقائع الفلسطينية (الجريدة الرسمية) - صفحة 4"
gazette_issue: "231"
gazette_page: "4"
published: "2025-10-27"
in_force: "2025-10-27"
in_force_basis: "in-force clause \\"مادة (3) يعمل بهذا الإعلان من تاريخ نشره في الجريدة الرسمية\\"; published in the Gazette 2025-10-27 (issue 231, date at the head of each page)"
text_from: "the Gazette pages (PDF text layer)"
source: "%s"
gazette_pdf: "%s"
---

# إعلان دستوري رقم (1) لسنة 2025م.

""" % (MAQAM_DECL, PDF_G231)


def flat(s):
    return re.sub(r"\s+", " ", s).strip()


def declaration_body(g231):
    a = g231.index("2025/10/27\n\nإعلان دستوري\n\nالعدد 231\n\nإعلان دستوري رقم (1) لسنة 2025م")
    b = g231.index("mjr.ogb.gov.ps", g231.index("محــمود عــباس", a)) + len("mjr.ogb.gov.ps")
    return g231[a:b] + "\n"


def cut(text, start, end):
    text = flat(text)
    a = text.index(start)
    return text[a:text.index(end, a) + len(end)]


def notes_2025(g231, g19):
    q_vac = cut(g231, "مادة (1) إذا شغر مركز رئيس السلطة الوطنية", "ولمرة واحدة فقط.")
    q_rep = cut(g231, "مادة (2) يلغى الإعلان الدستوري", "لسنة 2024م.")
    q_inf = cut(g231, "مادة (3) يعمل بهذا الإعلان", "ويقرأ معه.")
    q_plc = cut(g19, "إن المجلس التشريعي في حالة تعطل", "منذ تاريخ إصدار هذا القرار.")
    q_ele = cut(g19, "دعوة فخامة رئيس الدولة", "في الجريدة الرسمية.")
    scc = ("المحكمة الدستورية العليا، طلب رقم (10) لسنة (3) قضائية \"تفسير\"، القرار الصادر في 2018-12-12، "
           "الوقائع الفلسطينية عدد ممتاز 19، 2018-12-23")
    decl = "إعلان دستوري رقم (1) لسنة 2025م، الوقائع الفلسطينية العدد 231، 2025-10-27، ص 4-5"
    data = {
        "status": [
            {"provision": "الباب الرابع: السلطة التشريعية (المجلس التشريعي، المواد 47-62)", "state": "suspended",
             "by": scc, "date": "2018-12-12", "source": PDF_G19,
             "note": "The Council is dissolved by the decision; the Basic Law text is unchanged. Legislation since "
                     "then is by decree-law (قرار بقانون) under Art. 43."},
            {"provision": "إعلان دستوري رقم (1) لسنة 2024م (" + DECL_2024 + ")", "state": "repealed",
             "by": decl + ", مادة (2)", "date": "2025-10-27", "source": PDF_G231},
        ],
        "notes": [
            {"provision": "المجلس التشريعي (المواد 47 و47 مكرر و55)", "note": q_plc + " " + q_ele,
             "source": PDF_G19},
            {"provision": "مادة (37) (شغور مركز رئيس السلطة الوطنية)", "note": q_vac + " " + q_inf,
             "source": PDF_G231},
            {"provision": "إعلان دستوري رقم (1) لسنة 2024م", "note": q_rep, "source": PDF_G231},
            {"provision": "القانون الأساسي المعدل لسنة 2005م (قانون بتعديل بعض أحكام القانون الأساسي المعدل)",
             "note": "Gazette: الوقائع الفلسطينية، العدد السابع والخمسون، أغسطس 2005 (page headers of the Gazette "
                     "scan). Its last article reads: يسري هذا القانون اعتباراً من تاريخ نشره في الجريدة الرسمية.",
             "source": PDF_BL2005},
            {"provision": "القانون الأساسي المعدل لسنة 2003م",
             "note": "Gazette: الوقائع الفلسطينية، عدد ممتاز، مارس 2003 (page headers of the Gazette scan; the "
                     "special-issue number is not legible in the scan).",
             "source": PDF_BL2003},
            {"provision": "القانون الأساسي لسنة 2002م",
             "note": "Gazette: الوقائع الفلسطينية، عدد ممتاز، يوليو 2002 (page headers of the Gazette scan; the "
                     "special-issue number is not legible in the scan). The 2002 commit's trailer gives issue 41; "
                     "the scan's headers read عدد ممتاز.",
             "source": PDF_BL2002},
        ],
    }
    quotes = [(q, g231) for q in (q_vac, q_rep, q_inf)] + [(q, g19) for q in (q_plc, q_ele)]
    return data, quotes


BL_README = """# القانون الأساسي

The Basic Law of the Palestinian National Authority, one file per version:

- القانون-الأساسي-2002.md: القانون الأساسي لسنة 2002م
- القانون-الأساسي-المعدل-2003.md: القانون الأساسي المعدل لسنة 2003م
- القانون-الأساسي-المعدل-2005.md: the 2003 text as amended in 2005 (in force)
- amended-basic-law-2003-rev-2005.en.md: English translation (secondary copy)

Constitutional declarations read with the Basic Law: التشريعات/2024/إعلانات-1.md (repealed) and
التشريعات/2025/إعلانات-1.md (in force since 2025-10-27).

Status and Gazette notes (dissolution of the Legislative Council, the 2025 declaration, Gazette issues of the
three versions): [notes.json](notes.json).
"""


def declaration_2025():
    head = git("rev-parse", "HEAD").strip()
    g231 = git("show", "%s:%s" % (head, G231))
    g19 = git("show", "%s:%s" % (head, G19))
    body = declaration_body(g231)
    data, quotes = notes_2025(g231, g19)
    ok = sum(1 for q, src in quotes if q in flat(src))
    print("%d/%d quotes match the held Gazette text" % (ok, len(quotes)))
    if ok != len(quotes):
        sys.exit(1)
    root = git("rev-parse", "--show-toplevel").strip()
    for path, text in ((DECL_PATH, DECL_FRONT + body),
                       (BL + "/notes.json", json.dumps(data, ensure_ascii=False, indent=2) + "\n"),
                       (BL + "/README.md", BL_README)):
        full = os.path.join(root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("wrote", path)


if __name__ == "__main__" and "--declaration-2025" in sys.argv:
    declaration_2025()
