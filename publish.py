"""연인우체국 - 인스타그램 캐러셀·릴스 자동 게시

queue/ 아래 폴더 하나 = 게시물 하나.
  폴더 이름: YYYY-MM-DD_HHMM_제목  (한국 시간, 이 시각 이후 첫 실행 때 게시)
  안에 들어갈 것: 01.png ~ 10.png (순서대로), caption.txt

게시가 끝나면 폴더를 published/ 로 옮기고 결과(permalink)를 result.json 에 남긴다.

환경 변수: IG_TOKEN, IG_USER_ID, GITHUB_REPOSITORY, GITHUB_SHA
사용: python publish.py            # 시간이 된 게시물 중 가장 오래된 것 1개 게시
      python publish.py --folder 폴더이름   # 시간과 상관없이 해당 폴더 게시
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

GRAPH = "https://graph.facebook.com/v23.0"
ROOT = Path(__file__).resolve().parent
QUEUE = ROOT / "queue"
PUBLISHED = ROOT / "published"
KST = dt.timezone(dt.timedelta(hours=9))
NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_(\d{4})_")


def api(method, path, **params):
    params["access_token"] = os.environ["IG_TOKEN"]
    data = urllib.parse.urlencode(params).encode()
    url = f"{GRAPH}/{path}"
    if method == "GET":
        req = urllib.request.Request(f"{url}?{data.decode()}")
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        raise SystemExit(f"Graph API 오류 ({path}): {body}")


def wait_finished(container_id, label, tries=30, every=5):
    for _ in range(tries):
        res = api("GET", container_id, fields="status_code,status")
        status = res.get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise SystemExit(f"{label} 처리 실패: {status} {res.get('status', '')}")
        time.sleep(every)
    raise SystemExit(f"{label} 처리 시간 초과")


def due_time(folder):
    m = NAME_RE.match(folder.name)
    if not m:
        return None
    return dt.datetime.strptime(m.group(1) + m.group(2), "%Y-%m-%d%H%M").replace(tzinfo=KST)


def pick_folder(name):
    if name:
        f = QUEUE / name
        if not f.is_dir():
            raise SystemExit(f"queue/{name} 폴더가 없습니다")
        return f
    now = dt.datetime.now(KST)
    due = sorted((due_time(f), f) for f in QUEUE.iterdir() if f.is_dir() and due_time(f) and due_time(f) <= now)
    return due[0][1] if due else None


def find_dup(ig, caption):
    """최근 게시물 중 캡션이 같은 것 (줄바꿈·공백 차이는 무시)"""
    recent = api("GET", f"{ig}/media", fields="id,caption,permalink", limit="25").get("data", [])
    norm = lambda s: " ".join((s or "").split())
    return next((m for m in recent if norm(m.get("caption")) == norm(caption)), None)


def media_publish(ig, container, caption):
    """2207051(활동 제한)이 나도 실제로는 올라간 경우가 많아서, 같은 실행 안에서 1~2분 다시 확인한다"""
    try:
        return api("POST", f"{ig}/media_publish", creation_id=container)["id"]
    except SystemExit as e:
        if "2207051" not in str(e):
            raise
        print(f"{e}\n2207051 → 실제로 올라갔는지 확인합니다")
        for _ in range(6):
            time.sleep(20)
            dup = find_dup(ig, caption)
            if dup:
                print("확인됨: 오류와 달리 게시돼 있음")
                return dup["id"]
        raise


def publish(folder):
    video = folder / "reel.mp4"
    images = sorted(p for p in folder.glob("*.png"))
    if not video.exists() and not 2 <= len(images) <= 10:
        raise SystemExit(f"이미지는 2~10장이어야 합니다 (현재 {len(images)}장)")
    caption = (folder / "caption.txt").read_text(encoding="utf-8-sig").strip()
    repo = os.environ["GITHUB_REPOSITORY"]
    sha = os.environ.get("IMAGE_SHA") or os.environ["GITHUB_SHA"]
    rel = folder.relative_to(ROOT).as_posix()
    ig = os.environ["IG_USER_ID"]

    # media_publish 가 오류를 내도 실제로는 올라가는 경우가 있어서, 같은 캡션이 이미 있으면 다시 올리지 않는다
    dup = find_dup(ig, caption)
    if dup:
        print(f"이미 게시돼 있어 건너뜀: {dup.get('permalink')}")
        return finish(folder, dup["id"], dup.get("permalink"))

    raw = lambda name: f"https://raw.githubusercontent.com/{repo}/{sha}/{urllib.parse.quote(rel)}/{name}"
    if video.exists():  # 릴스 (reel.py 가 만든 reel.mp4 + cover.png)
        params = dict(media_type="REELS", video_url=raw(video.name), caption=caption, share_to_feed="true")
        if (folder / "cover.png").exists():
            params["cover_url"] = raw("cover.png")
        container = api("POST", f"{ig}/media", **params)["id"]
        wait_finished(container, "릴스", tries=60, every=10)  # 영상 처리는 몇 분 걸릴 수 있음
        media_id = media_publish(ig, container, caption)
        permalink = api("GET", media_id, fields="permalink").get("permalink")
        print(f"릴스 게시 완료: {permalink}")
        return finish(folder, media_id, permalink)

    children = []
    for img in images:
        cid = api("POST", f"{ig}/media", image_url=raw(img.name), is_carousel_item="true")["id"]
        wait_finished(cid, img.name)
        children.append(cid)
        print(f"  이미지 준비: {img.name}")

    carousel = api("POST", f"{ig}/media", media_type="CAROUSEL", children=",".join(children), caption=caption)["id"]
    wait_finished(carousel, "캐러셀")
    media_id = media_publish(ig, carousel, caption)
    permalink = api("GET", media_id, fields="permalink").get("permalink")
    print(f"게시 완료: {permalink}")
    return finish(folder, media_id, permalink)


def finish(folder, media_id, permalink):
    PUBLISHED.mkdir(exist_ok=True)
    dest = PUBLISHED / folder.name
    shutil.move(str(folder), str(dest))
    (dest / "result.json").write_text(
        json.dumps({"media_id": media_id, "permalink": permalink,
                    "published_at": dt.datetime.now(KST).isoformat()}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    return permalink


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default="")
    args = ap.parse_args()
    QUEUE.mkdir(exist_ok=True)
    folder = pick_folder(args.folder.strip())
    if not folder:
        print("게시할 차례인 게시물이 없습니다.")
        return
    print(f"게시 시작: {folder.name}")
    publish(folder)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
