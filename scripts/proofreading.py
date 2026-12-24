"""Corrections to the reconciled text (proofreading/reconciled.md), each checked on the scan.

PROOFREADING: (PDF page, text as reconciled, text as printed). Each old text must occur exactly once on its page, and
the new keeps its count of lines (layout.py goes by line number).

These are words every reading got wrong the same way, so the vote could not see them, and the book's obvious
misprints (listed in proofreading/book-errors.md and in the note on the text).
"""

PROOFREADING = [
    # read on the scan: a letter or hyphen at the line's end that the readings took for another
    (42, "Within thei", "Within the"), (48, "was chale", "was chal-"), (60, "naiveté", "naïveté"),
    (26, "Deipnosophista of", "Deipnosophistæ of"),          # the æ, which the readings flatten
    (118, "Mind, Space, and Deity", "Space, Time, and Deity"),  # misprint: Alexander's book (book-errors.md)
]
CORRECTIONS_1927 = []
