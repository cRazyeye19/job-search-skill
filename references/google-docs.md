# Resume and cover docs in Google Docs

This file covers only what's specific to these documents. Tool names for each operation are in
`tools.md`; if your harness has a general Google Workspace guide or skill, read it first.

## Making a resume doc

1. Build the HTML: `python <skill>/scripts/make_resumes.py <profile_dir> --out <temporary folder> [--only NAME]`.
   It prints `<sha256>  <path>` per file (some harnesses upload a file by its hash and path).
2. Create the doc: upload the HTML file to Drive, converted to a Google Doc (Drive `files.create`,
   content type `text/html`, target `application/vnd.google-apps.document`). Title it
   "Resume – <First name> – <Company>" (or "– BASE").
3. Read the new doc's full structure (Docs `documents.get`) and save the JSON to a file. Run
   `python <skill>/scripts/docs_fixup.py <saved JSON>` and send its output unchanged as a Docs
   `documents.batchUpdate` (it includes `documentId`, `requests` and the `writeControl` revision
   guard). It fixes the margins, the title/date table widths and any fallback font. Never change
   the font any other way: a font change without the bold field turns all bold text regular.
4. Verify: export the doc as PDF (Drive `files.export`, `application/pdf`) and look at the pages.
   Check that it's one page (two at most for long careers), dates are flush right, bold is where
   the resume has it, nothing is in Arial, and there is no [CONFIRM] left that the job seeker
   hasn't seen. If you can't view a PDF, read the doc back as text and tell the user the layout
   wasn't checked.

## Changing an existing resume doc

Edit it in place; never recreate it, because the tracker links to it. Use `replaceAllText` for a
phrase that occurs once (its replacement takes the style of the first replaced character, so
start the match on unstyled text). For anything that moves text around, read the doc and edit by
position, guarded with `requiredRevisionId`. Then update `variants.json` (or `resume.json`) to
match, so the next rebuild doesn't bring the old text back. Check with
`make_resumes.py`: its text should match the doc's.

## The cover-and-answers doc (one per shortlisted job)

Title: "Cover & answers – <First name> – <Company>". Create it from HTML the same way, with these
sections in this order:

1. **How to apply**: the job link, the steps, any instructions in the posting (for example a
   phrase the application must start with), and the deadline if there is one.
2. **Cover message**: ready to paste, in the job seeker's voice, built from what's true on the
   resume. Mark what they must fill in with [ADD] (phone, email) and anything unverified with
   [CONFIRM]. Name an honest gap once, plainly, with what they bring instead.
3. **Screening answers**: each likely question with a suggested answer. Never answer for a tool
   or a number of years they don't have; write the true answer or [CONFIRM].
4. **Questions to ask them**: what the posting leaves out, such as schedule, salary, equipment.

Link it in the Leads row's Cover Doc column. Keep the cover message out of the resume doc: a
second tab in the resume would end up in the PDF the job seeker uploads.
