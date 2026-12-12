"""Read-only Fairy Forest training-menu identity in centered iOS FrameSpace."""

def _ref_roi(frame, spec):
    """Translate a centered 1558x720 reference ROI; fail closed on clipped regions."""
    fh, fw = frame.shape[:2]
    k = fh / 720
    x, y, w, h = spec
    box = (round(fw / 2 + (x - 779) * k), round(y * k), round(w * k), round(h * k))
    x, y, w, h = box
    if min(x, y) < 0 or min(w, h) <= 0 or x+w > fw or y+h > fh:
        raise ValueError("training menu ROI outside current frame")
    return box


def _selected_center(frame, level):
    # Selected center has a bright white strip plus cyan (ordinary) or purple (Boss).
    # Inactive neighboring blue/purple cards also have colored edges, but no white strip.
    def glow(x0):
        x,y,w,h = _ref_roi(frame, (x0,7,92,13))
        b,g,r = frame[y:y+h,x:x+w,:3].transpose(2,0,1)
        white = ((r > 215) & (g > 230) & (b > 240)).mean() > .17
        if not white:
            return False, False
        cyan = ((r < 110) & (g > 140) & (b > 205)).mean() > .12
        purple = ((r > 150) & (g < 120) & (b > 205)).mean() > .12
        return cyan, purple
    center = glow(690)
    want = (False, True) if level % 5 == 0 else (True, False)
    return center == want and not any(glow(510)) and not any(glow(880))


def matches(frame, level, ocr):
    """Verify stage, selected tile, world, title and continue button on ONE fresh frame.
    ocr(frame, roi_tuple, expected_regex) must be read-only and return a bool.
    """
    if not isinstance(level, int) or not 1 <= level <= 150 or frame is None:
        return False
    try:
        if not _selected_center(frame, level):
            return False
        for roi, pattern in (
                ((670,15,143,47), rf"^第\s*{level}\s*关$"),
                ((604,425,372,60), "童话森林"),
                ((655,156,258,66), "^无尽训练$"),
                ((911,618,230,88), "^继续训练$")):
            if not ocr(frame, _ref_roi(frame, roi), pattern):
                return False
        return True
    except (AttributeError, IndexError, TypeError, ValueError):
        return False
