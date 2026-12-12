"""Text pictures the generic matcher (story.all_text_slots) does not find.
Pieces 360-378 (story endings?): layout at the end of table 220 (entries from $3450): four 152x80 pictures, a
2x8 one, the 320x240 background, then 288x64 grey text pages (4 lines) at picture offsets 101152 + 9216*k,
as many as the piece holds (1-3)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story


def slots():
    out = {}
    for n in range(360, 379):
        d, a, b = story.piece(n)
        k = 0
        while 101152 + 9216 * (k + 1) <= b - a:
            pal = d[b + 672 + 32 * k: b + 704 + 32 * k]
            if story.is_text_pal(pal):
                out[(n, k)] = (a + 101152 + 9216 * k, 288, 64, pal)
            k += 1
    return out
