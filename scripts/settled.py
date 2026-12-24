"""Passages the vote left open, decided on the scan: {(page, base reading with ⏎ for line breaks): reading}.

A page is its PDF page (the scan's leaf). Written from open.md and the crops of review_sheets.py; reconcile.py takes
these over the vote.
"""
SETTLED = {
    (11, '⏎ Harvarp UNIVERSITY'): '⏎ Harvard University',
    (17, '⏎ always shifting its attitude'): '⏎ always shifting its attitude',
    (19, '. " Your ⏎'): '. Your ⏎',
    (24, ". ' ⏎"): '. ⏎',
    (25, '⏎ _ Mankind'): '⏎ Mankind',
    (26, 'intoxicated . t A'): 'intoxicated . 1 A',
    (31, "⏎ ' does"): '⏎ does',
    (37, 'the preéxisting religious'): 'the preëxisting religious',
    (43, "ress , ' Their work was"): 'ress . Their work was',
    (44, 'A _ world'): 'A world',
    (62, "parts ' ;"): 'parts ” ;',
    (64, 'and _ permis'): 'and permis',
    (68, '⏎ - Another'): '⏎ Another',
    (68, '⏎ - ⏎ Another'): '⏎ Another',
    (118, 'the \' " \' consequent . " Thus'): 'the " consequent . " Thus',
    (71, 'swayed , ⏎'): 'swayed . ⏎',
    (76, "or ' how"): 'or how',
    (87, 'universe , ⏎'): 'universe . ⏎',
    (93, '. 1 The'): '. 1 The',
    (94, "⏎ ' are"): '⏎ are',
    (96, '. | It'): '. It',
    (102, ". ' This"): '. This',
    (119, 'new esthetic experience'): 'new æsthetic experience',
    (120, 'of esthetic experience'): 'of æsthetic experience',
    (127, '. ? ⏎'): '. 1 ⏎',
    (127, '⏎ 1Cf . Prof . E'): '⏎ 1Cf . Prof . E',
    (129, 'we _ recognize'): 'we recognize',
    (132, "principles ' -"): 'principles ” -',
    (147, 'in esthetic valuations'): 'in æsthetic valuations',
    (157, ". ' These"): '. These',
}
SETTLED_NOTES = {}
