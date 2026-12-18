#!/usr/bin/env python3
"""Build the Docs update batch that finishes a resume imported from make_resumes.py HTML.

Drive's HTML import gets three things wrong, and each one was seen on real resumes:
  1. Margins: it keeps Google's 1-inch default, which pushes a one-page resume onto two pages.
  2. Table widths: the borderless title/date tables come out narrower than the text, so the
     right-aligned dates stop short of the right margin.
  3. Font: an import sometimes falls back to Arial instead of Roboto. Fixing that with a bare
     weightedFontFamily update silently turns every bold run to regular weight, so this
     script sets the font with each run's bold written back explicitly, merging neighboring
     runs that get the same font and bold into one range.

Usage:
  python docs_fixup.py <document.json> [--font Roboto] [--margin-x 43] [--margin-y 36] [--right-col 186]

<document.json> is the doc's Google Docs API `documents.get` response, saved to a file. A tool
result that wraps it as {"content": {...}} is accepted too.
Prints JSON with documentId, requests, and writeControl (the read's revisionId as
requiredRevisionId): the body of a Docs API `documents.batchUpdate` for that document. Send it
unchanged. If it prints "nothing to fix", send nothing.
Read the doc again before any later batch: indexes and the revision go stale after a write.
"""
import argparse, json, sys

PAGE_WIDTH_PT = 612  # US Letter; the importer always creates Letter pages


def load(path):
    d = json.load(open(path, encoding="utf-8"))
    return d.get("content", d)


def runs(content, out, heading=False):
    for el in content:
        if "paragraph" in el:
            style = el["paragraph"].get("paragraphStyle", {}).get("namedStyleType", "")
            is_heading = style.startswith("HEADING") or style in ("TITLE", "SUBTITLE")
            for e in el["paragraph"]["elements"]:
                if "textRun" in e:
                    out.append((e["startIndex"], e["endIndex"], e["textRun"]["textStyle"], is_heading))
        if "table" in el:
            for row in el["table"]["tableRows"]:
                for cell in row["tableCells"]:
                    runs(cell["content"], out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("document_json")
    ap.add_argument("--font", default="Roboto")
    ap.add_argument("--margin-x", type=float, default=43)
    ap.add_argument("--margin-y", type=float, default=36)
    ap.add_argument("--right-col", type=float, default=186)
    a = ap.parse_args()

    d = load(a.document_json)
    tab = d["tabs"][0]
    tab_id = tab["tabProperties"]["tabId"]
    doc = tab["documentTab"]
    reqs = []

    style = doc.get("documentStyle", {})
    want = {"marginTop": a.margin_y, "marginBottom": a.margin_y, "marginLeft": a.margin_x, "marginRight": a.margin_x}
    if any(style.get(k, {}).get("magnitude") != v for k, v in want.items()):
        reqs.append({"updateDocumentStyle": {
            "tabId": tab_id,
            "documentStyle": {k: {"magnitude": v, "unit": "PT"} for k, v in want.items()},
            "fields": ",".join(want)}})

    content_w = PAGE_WIDTH_PT - 2 * a.margin_x
    widths = [content_w - a.right_col, a.right_col]
    for el in doc["body"]["content"]:
        t = el.get("table")
        if not t or t.get("columns") != 2:
            continue
        cols = t["tableStyle"]["tableColumnProperties"]
        for i, w in enumerate(widths):
            if cols[i].get("width", {}).get("magnitude") != w or cols[i].get("widthType") != "FIXED_WIDTH":
                reqs.append({"updateTableColumnProperties": {
                    "tableStartLocation": {"index": el["startIndex"], "tabId": tab_id},
                    "columnIndices": [i],
                    "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": {"magnitude": w, "unit": "PT"}},
                    "fields": "width,widthType"}})

    for start, end, ts, is_heading in runs(doc["body"]["content"], []):
        fam = ts.get("weightedFontFamily", {})
        if fam.get("fontFamily") == a.font:
            continue
        bold = ts.get("bold")
        if bold is None:
            bold = is_heading  # headings take bold from their named style; keep it
        style = {"weightedFontFamily": {"fontFamily": a.font, "weight": fam.get("weight", 400)}, "bold": bold}
        last = reqs[-1].get("updateTextStyle") if reqs else None
        if last and last["textStyle"] == style and last["range"]["endIndex"] == start:
            last["range"]["endIndex"] = end  # same font and bold right after: one range, a smaller batch
            continue
        reqs.append({"updateTextStyle": {
            "range": {"startIndex": start, "endIndex": end, "tabId": tab_id},
            "textStyle": style, "fields": "weightedFontFamily,bold"}})

    if not reqs:
        print("nothing to fix", file=sys.stderr)
        return
    print(json.dumps({"documentId": d["documentId"], "requests": reqs,
                      "writeControl": {"requiredRevisionId": d["revisionId"]}}))


if __name__ == "__main__":
    main()
