# Religion in the Making (1926): plan

## The book

Alfred North Whitehead, *Religion in the Making*. Lowell Lectures, 1926. Macmillan, New York, and Cambridge University
Press, 1926. Four lectures (Religion in History, Religion and Dogma, Body and Spirit, Truth and Criticism) setting out
the doctrine of God that *Process and Reality* develops: a companion to that edition.

## Edition

- **First edition, 1926.** Later printings are reissues of the same text. Built on the 1926 Macmillan printing.

## Scans

- **Primary:** `religioninmaking00whit` (Princeton Theological Seminary, Macmillan 1926, 500 ppi; edge check ok).
- **Witnesses:** `religioninmaking0000alfr_d9e6` and `religioninmaking0000alfr_k8i2` (Macmillan 1926, 360 ppi).

## Existing free editions

- Not on Project Gutenberg (catalog checked 24 Dec 2026), Standard Ebooks, Wikisource or Faded Page. An HTML
  transcription on a university staff page; the Archive's scans and raw OCR.

## Rights

- **United States:** published 1926: public domain since 1 January 2022.
- **Elsewhere:** Whitehead died 30 December 1947: public domain in life + 70 countries since 1 January 2018. Worldwide.

## What the edition needs

- Preface, Contents, four lectures with numbered sections; the index, every page linked.

## Done (24 Dec 2026)

- Readings: Vision of the scan (168 leaves) and of both witnesses (170 each); the vote leaves 0 passages open
  (31 settled on the scan, in scripts/settled.py).
- Printed page = leaf − 4 throughout, the front matter's roman pages too (the page-numbers files have no numbers).
- The column is not cut by position (MARGIN_NOTES = False): with Broad's cut, the first word of some lines was lost.
  The hOCR boxes several lines as one on p. 69: reconcile.rows_of splits them by each word's height.
- Layout: the Preface, four chapters and their 23 sections (each checked against the Contents, pages too); the
  quotations set in and the numbered points; 8 footnotes (the book's figures 1, 3, 2, 3 left as printed on the scan;
  numbered through the book here).
- Italics: 23 phrases from the slant, two dropped by eye ("Any", "A").
- Corrections: 5 in scripts/proofreading.py; one misprint (Alexander's *Mind, Space, and Deity*, p. 114).
- EPUB: epubcheck 0 errors, 0 warnings; check_epub clean. PDF: 78 pages.
