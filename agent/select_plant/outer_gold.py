"""iOS endless outer deck: verified rarity tabs, no favorite-biased auto-select.

Geometry is the centered 720p outer dialog measured in the saved iPhone captures.
Unknown layouts or count changes fail closed; no battle-frame guard or USB worker.
"""
import re
import time

import numpy as np


TABS = ("橙色植物", "紫色植物", "蓝色植物", "绿色植物", "白色植物")
TAB_X = (-231, -83, 66, 215, 364)  # relative to horizontal center
BOARD_Y = (162, 470)


def read_count(text):
    m = re.fullmatch(r"\s*(\d{1,2})\s*[/／]\s*80\s*", str(text or ""))
    return int(m[1]) if m and int(m[1]) <= 80 else None


def tab_active(img, x):
    # Raised lime tab sits above the other five tabs. Three independent patches
    # avoid the text and a single bright pixel in unrelated UI.
    a = img[108:114, x-26:x+27:13, :3].astype(int)
    b,g,r = a[...,0],a[...,1],a[...,2]
    return bool(np.mean((g > 170) & (b < 75) & (r > 85) & (r < 205)) > .8)


def tile_centers(image):
    """Return visible non-dimmed card interiors. Both vertical borders must agree.

    Endlessly scrolled rows can start anywhere; don't assume fixed y slots.
    Drop very thin partial cards. Darkened selected or unavailable cards must
    never be toggled. An unrecognized state stops at the counter check.
    """
    a = image[..., :3].astype(np.int16, copy=False)
    mid = a.shape[1]//2
    y0,y1 = BOARD_Y
    # RGB beige panel converted to BGR. Panel is also sampled in the saved captures.
    bg = np.array([152,184,204])
    result = []
    for col in range(6):
        x = mid - 328 + 132*col
        edges = [np.median(a[y0:y1, k:k+3], axis=1) for k in (x-59,x+55)]
        active = np.logical_and.reduce([np.max(np.abs(v-bg),axis=1)>23 for v in edges])
        ends = np.flatnonzero(np.diff(np.r_[False,active,False].astype(np.int8))).reshape(-1,2)
        for lo,hi in ends:
            if not 42 <= hi-lo <= 125:
                continue
            cy = (lo+hi-1)//2
            strips = [v[cy-8:cy+9] for v in edges]
            # Undimmed borders of all tiers have at least one bright channel.
            # Selected cards have a dark overlay; reject disagreement or dark rims.
            if all(np.median(np.max(v,axis=1)) >= 142 for v in strips):
                result.append((x,int(y0+cy)))
    return sorted(result, key=lambda p:(p[1]//8,p[0]))


def fingerprint(img):
    # Ignore animated card art: scroll/no-scroll evidence is the aligned grid's
    # left and right side rails across six columns, not the whole screen.
    m=img.shape[1]//2
    # sample art as well to distinguish a whole-row scroll with identical border layout
    return img[164:468:4,m-385:m+386:4,:3].astype(np.int16)


def stationary(a,b):
    return float(np.mean(np.abs(a-b)>22)) < .045


def fill(ui, context, ctl, required_count, log=print, wait=time.sleep):
    """Called only after exact required picks; closed-loop until 80/80."""
    def valid(img):
        return img is not None and img.ndim==3 and img.shape[0]==720 and img.shape[1]>=1000
    def snap():
        if ui._stopped(context):
            raise RuntimeError("任务已停止")
        img=ui._screen(ctl)
        if not valid(img):
            raise RuntimeError("没有新鲜的 720p 局外画面")
        return img
    def text(img,roi):
        return ui._ocr_roi_text(context,img,roi).replace(" ","")
    def count(img):
        return read_count(text(img,[img.shape[1]//2-248,520,98,46]))
    def recorded(expected, tx=None, previous=None):
        for i in range(3):
            img=snap()
            got=count(img)
            if got == expected and (tx is None or tab_active(img,tx)):
                return img
            if i<2: wait(.2)
        if previous is not None and got == previous-1 and tx is not None and tab_active(img,tx):
            raise RuntimeError(f"点击后 {previous}/80 降至 {got}/80，可能取消了一张已选卡；未确认卡片仍在原位，不盲点还原。请核对必选卡")
        raise RuntimeError(f"选中数或品质页未通过复核：预期 {expected}/80，最后读到 {got}；不点确定")
    def scroll(img, down):
        mid=img.shape[1]//2
        sy,ey=(392,267) if down else (267,392)
        job=ctl.post_swipe(mid,sy,mid,ey,duration=520).wait()
        if not job.succeeded: raise RuntimeError("品质页滑动未成功，不降级")
        wait(.25)
    try:
        img=recorded(required_count)
        if text(img,[img.shape[1]//2-174,0,348,61]) != "选择挑战植物":
            raise RuntimeError("不是选择挑战植物界面")
        n=required_count
        if n==80: return True
        for label, offset in zip(TABS,TAB_X):
            tx=img.shape[1]//2+offset
            if text(img,[tx-66,111,132,42]) != label:
                raise RuntimeError(f"没有识别到品质页 {label}")
            if not tab_active(img,tx):
                ui._click(ctl,tx,137)
                wait(.22)
            img=recorded(n,tx)
            # Some game versions preserve tab scroll; find the real beginning.
            same=0
            for _ in range(45):
                prev=fingerprint(img)
                scroll(img,False)
                img=recorded(n,tx)
                same=same+1 if stationary(prev,fingerprint(img)) else 0
                if same>=2: break
            else: raise RuntimeError(f"{label} 回顶超限")
            start=n
            same=slides=0
            while n<80:
                points=tile_centers(img)
                if points:
                    x,y=points[0]
                    ui._click(ctl,x,y)
                    wait(.15)
                    img=recorded(n+1,tx,previous=n)  # increment required; never toggle again on uncertainty
                    n+=1
                    same=0
                    continue
                if same>=2: break
                slides+=1
                if slides>55: raise RuntimeError(f"{label} 扫描超限；不降级")
                prev=fingerprint(img)
                scroll(img,True)
                img=recorded(n,tx)
                same=same+1 if stationary(prev,fingerprint(img)) else 0
            log(f"局外品质补卡：{label} +{n-start}，当前 {n}/80")
            if n==80: return True
        raise RuntimeError(f"品质页均已扫完，仅选到 {n}/80")
    except Exception as exc:
        log(f"局外品质补卡停止：{exc}")
        return False
