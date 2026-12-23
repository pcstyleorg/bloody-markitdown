"""Dump the document tree mammoth reads when markitdown calls it, after markitdown's
`pre_process_docx`, in the text form docxread's Blood dumper prints.

Usage: python dump.py IN.docx OUT.txt [IN OUT ...]  (writes testdata/docxread/expected)
Runs under the upstream venv (mammoth 1.13.1).
"""
import sys

import mammoth.docx
from mammoth import documents
from markitdown.converter_utils.docx.pre_process import pre_process_docx


def q(s):
    if s is None:
        return "None"
    out = ['"']
    for ch in str(s):
        c = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif c < 0x20 or c == 0x7F:
            out.append("\\x%02x" % c)
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def b(v):
    return "1" if v else "0"


def fnv(data):
    h = 0x811C9DC5
    for x in data:
        h ^= x
        h = (h * 0x01000193) & 0xFFFFFFFF
    return "%08x" % h


def va(v):
    return v if v in ("superscript", "subscript") else "baseline"


def dump(el, depth, out):
    pad = "  " * depth
    kids = None
    if isinstance(el, documents.Paragraph):
        num = "None" if el.numbering is None else "(%s,%s)" % (q(el.numbering.level_index), b(el.numbering.is_ordered))
        out.append("%sParagraph style_id=%s style_name=%s numbering=%s alignment=%s" % (pad, q(el.style_id), q(el.style_name), num, q(el.alignment)))
        kids = el.children
    elif isinstance(el, documents.Run):
        out.append("%sRun style_id=%s style_name=%s b=%s i=%s u=%s s=%s caps=%s smallcaps=%s va=%s font=%s highlight=%s" % (
            pad, q(el.style_id), q(el.style_name), b(el.is_bold), b(el.is_italic), b(el.is_underline), b(el.is_strikethrough),
            b(el.is_all_caps), b(el.is_small_caps), va(el.vertical_alignment), q(el.font), q(el.highlight)))
        kids = el.children
    elif isinstance(el, documents.Text):
        out.append("%sText %s" % (pad, q(el.value)))
    elif isinstance(el, documents.Tab):
        out.append("%sTab" % pad)
    elif isinstance(el, documents.Hyperlink):
        out.append("%sHyperlink href=%s anchor=%s target_frame=%s" % (pad, q(el.href), q(el.anchor), q(el.target_frame)))
        kids = el.children
    elif isinstance(el, documents.Checkbox):
        out.append("%sCheckbox %s" % (pad, b(el.checked)))
    elif isinstance(el, documents.Table):
        out.append("%sTable style_id=%s style_name=%s" % (pad, q(el.style_id), q(el.style_name)))
        kids = el.children
    elif isinstance(el, documents.TableRow):
        out.append("%sRow header=%s" % (pad, b(el.is_header)))
        kids = el.children
    elif isinstance(el, (documents.TableCell, documents.TableCellUnmerged)):
        out.append("%sCell colspan=%s rowspan=%s" % (pad, el.colspan, el.rowspan))
        kids = el.children
    elif isinstance(el, documents.Break):
        out.append("%sBreak %s" % (pad, el.break_type))
    elif isinstance(el, documents.Image):
        try:
            with el.open() as f:
                data = f.read()
            got = "len=%d fnv=%s" % (len(data), fnv(data))
        except Exception as e:
            got = "missing=%s %s" % (type(e).__name__, q(str(e)))
        out.append("%sImage alt=%s content_type=%s %s" % (pad, q(el.alt_text), q(el.content_type), got))
    elif isinstance(el, documents.Bookmark):
        out.append("%sBookmark %s" % (pad, q(str(el.name))))
    elif isinstance(el, documents.NoteReference):
        out.append("%sNoteReference %s %s" % (pad, el.note_type, q(el.note_id)))
    elif isinstance(el, documents.CommentReference):
        out.append("%sCommentReference %s" % (pad, q(el.comment_id)))
    else:
        out.append("%sUNKNOWN %r" % (pad, el))
    if kids is not None:
        for k in kids:
            dump(k, depth + 1, out)


def dump_document(path):
    out = []
    with open(path, "rb") as f:
        try:
            doc = mammoth.docx.read(pre_process_docx(f)).value
        except Exception as e:
            return "ERROR %s %s\n" % (type(e).__name__, q(str(e)))
        return dump_tree(doc, path, out)


def dump_tree(doc, path, out):
    out.append("Document")
    for c in doc.children:
        dump(c, 1, out)
    out.append("Notes")
    for note in doc.notes._notes.values():
        out.append("  Note %s %s" % (note.note_type, q(note.note_id)))
        for c in note.body:
            dump(c, 2, out)
    out.append("Comments")
    for com in doc.comments:
        out.append("  Comment %s author=%s initials=%s" % (q(com.comment_id), q(com.author_name), q(com.author_initials)))
        for c in com.body:
            dump(c, 2, out)
    try:
        with open(path, "rb") as f:
            sm = mammoth.read_embedded_style_map(f)
        out.append("StyleMap %s" % q(sm))
    except Exception as e:
        out.append("StyleMap ERROR %s %s" % (type(e).__name__, q(str(e))))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    args = sys.argv[1:]
    for i in range(0, len(args), 2):
        with open(args[i + 1], "w", encoding="utf-8") as f:
            f.write(dump_document(args[i]))
