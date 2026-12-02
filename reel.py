"""연인우체국 릴스 렌더러 (render.py 가 원고에 "scenes" 가 있으면 부른다)

목소리 없이 장면 글씨 + 배경음악(BGM)으로 만든다.

원고 형식 (posts/*.json, queue/*.json 모두 같음):
{
  "caption": "게시 캡션",
  "art": "assets/art/그림.webp",         # 생략하면 assets/cover.webp
  "bgm": "assets/bgm/soft.mp3",          # 생략하면 assets/bgm 의 곡 중 원고마다 하나 (하위 폴더 제외). 없으면 무음
  "scenes": [
    {"text": ["화면 큰 글씨", "[[강조]] 가능"], "sub": "작은 글씨(생략 가능)", "sec": 3},
    {"sub": "다음 작은 글씨"}                 # text 를 빼면 앞 장면의 큰 글씨를 그대로 둔다
  ]
}
sec 를 빼면 글자 수로 정한다 (2.5~6초).

결과: out/<원고이름>/reel.mp4 (1080x1920, 30fps, H.264/AAC), cover.png, caption.txt
필요한 것: Chrome, ffmpeg
"""
import json
import os
import re
import shutil
import subprocess
import zlib

from render import ROOT, art_style, fmt, lines, screenshot

FADE = 1.5  # 끝에서 음악이 줄어드는 시간(초)

# 1080x1920 에서 위 230px, 아래 480px(캡션·음악 표시), 오른쪽 230px(버튼)은 가려지므로 비워 둔다.
REEL_CSS = """
html, body { width: 1080px; height: 1920px; }
/* 바탕: 위에서 아래로 연분홍 그라데이션 + 옅은 물방울 무늬 */
.reel { position: relative; width: 1080px; height: 1920px; overflow: hidden;
  background:
    radial-gradient(circle, rgba(229,71,107,.10) 6px, transparent 7px) 0 0 / 64px 64px,
    linear-gradient(180deg, #FFD9E3 0%, #FFEFF2 45%, #FFF7F5 100%); }
/* 그림: 엽서처럼 흰 카드 + 안쪽 점선 테두리 + 살짝 기울인 우표 */
.reel .art { position: absolute; left: 70px; top: 250px; width: 940px; height: 560px;
  background: #fff url('../../assets/cover.webp') no-repeat center / 880px auto;
  border-radius: 40px; box-shadow: 0 18px 0 rgba(142,59,90,.12), 0 30px 60px rgba(142,59,90,.18); }
.reel .art::before { content: ''; position: absolute; inset: 16px; border: 4px dashed #F6C3D2; border-radius: 28px; }
.reel .stamp { position: absolute; left: 862px; top: 214px; width: 128px; height: 148px; transform: rotate(8deg);
  background: #fff; border: 6px dotted var(--red); border-radius: 10px; box-shadow: 0 8px 18px rgba(142,59,90,.2);
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
  color: var(--green); font-weight: 900; font-size: 22px; letter-spacing: -1px; }
.reel .stamp b { font-size: 56px; line-height: 1; }
.reel .heart { position: absolute; color: var(--red); opacity: .35; font-weight: 900; }
/* 큰 글씨·쪽지·핸들은 위에서부터 차례로 쌓아서 큰 글씨가 길어져도 겹치지 않게 */
.reel .stack { position: absolute; left: 70px; top: 860px; width: 780px; display: flex; flex-direction: column; gap: 32px; }
.reel .big { min-height: 300px;
  background: var(--green); color: #fff; border-radius: 36px; padding: 44px 48px;
  font-family: 'Black Han Sans', sans-serif; font-size: 88px; line-height: 1.18; word-break: keep-all;
  box-shadow: 0 14px 0 rgba(0,0,0,.18); display: flex; align-items: center; }
/* 작은 글씨: 흰 쪽지. 비어 있으면 숨김 */
.reel .say { min-height: 140px;
  background: #fff; border-radius: 28px; padding: 26px 40px; box-shadow: 0 8px 0 rgba(142,59,90,.10);
  font-size: 44px; font-weight: 800; line-height: 1.4; color: var(--ink);
  display: flex; align-items: center; word-break: keep-all; }
.reel .say:has(> div:empty) { display: none; }
.reel .handle { font-size: 30px; font-weight: 800; color: var(--brown); }
"""


def scene_html(big, say, handle, art=""):
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<link rel="stylesheet" href="../../template/style.css">
<style>{REEL_CSS}</style>
</head><body>
<div class="reel">
  <span class="heart" style="left:40px;top:150px;font-size:54px;transform:rotate(-14deg)">♥</span>
  <span class="heart" style="left:930px;top:880px;font-size:70px;transform:rotate(12deg)">♥</span>
  <span class="heart" style="left:880px;top:1010px;font-size:38px">♥</span>
  <span class="heart" style="left:960px;top:1330px;font-size:48px;transform:rotate(-8deg)">♥</span>
  <div class="art"{art_style(art)}></div>
  <div class="stamp"><b>💌</b>연인우체국</div>
  <div class="stack">
    <div class="big"><div>{lines(big)}</div></div>
    <div class="say"><div>{fmt(say)}</div></div>
    <div class="handle">{fmt(handle)}</div>
  </div>
</div>
</body></html>
"""


def seconds(big, sub):
    text = re.sub(r"\[\[|\]\]|\*\*", "", "".join(big if isinstance(big, list) else [big or ""]) + (sub or ""))
    return min(6.0, max(2.5, 1.5 + len(text) * 0.08))  # 대충 한 글자 0.08초에 읽는다


def find_bgm(data):
    if data.get("bgm"):
        p = ROOT / data["bgm"]
        if not p.is_file():
            raise SystemExit(f"bgm 파일이 없습니다: {data['bgm']}")
        return p
    found = sorted(p for p in (ROOT / "assets" / "bgm").glob("*") if p.suffix.lower() in (".mp3", ".m4a", ".wav", ".aac"))
    if not found:
        if os.environ.get("CI"):  # BGM 은 저작권 때문에 공개 저장소에 안 올림 -> 릴스는 내 PC에서 render.py --queue 로 만든다
            raise SystemExit("GitHub Actions 에는 BGM 이 없습니다. 릴스는 PC에서 python render.py <원고> --queue <시각> 으로 만들어 올려 주세요")
        return None
    return found[zlib.crc32(json.dumps(data["scenes"], ensure_ascii=False).encode()) % len(found)]  # 원고마다 다른 곡, 다시 만들어도 같은 곡


def run(args):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"실패: {' '.join(map(str, args[:3]))} ...\n{r.stderr[-1500:]}")
    return r.stdout


def render_reel(data, browser, out_dir, build_dir, handle):
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg 이(가) 필요합니다")
    scenes = data["scenes"]
    for old in list(out_dir.glob("*.png")) + list(out_dir.glob("*.mp4")):
        old.unlink()

    lst, big, total = [], "", 0.0
    for n, s in enumerate(scenes, start=1):
        big = s.get("text") or big
        if not big:
            raise SystemExit(f"장면 {n}: text(큰 글씨)가 비어 있습니다")
        html_file = build_dir / f"r{n:02d}.html"
        html_file.write_text(scene_html(big, s.get("sub"), handle, data.get("art")), encoding="utf-8")
        png = build_dir / f"r{n:02d}.png"
        screenshot(browser, html_file, png, size="1080,1920")
        sec = float(s.get("sec") or seconds(big, s.get("sub")))
        lst.append(f"file '{png.name}'\nduration {sec:.2f}\n")
        total += sec
        print(f"장면 {n}/{len(scenes)}  {sec:.1f}s")
    if not 3 <= total <= 90:
        raise SystemExit(f"릴스 길이가 {total:.1f}초입니다 (3~90초여야 함)")
    lst.append(f"file 'r{len(scenes):02d}.png'\n")  # concat 은 마지막 장면 duration 을 쓰려면 한 번 더 적어야 함
    concat = build_dir / "concat.txt"
    concat.write_text("".join(lst), encoding="utf-8")

    bgm = find_bgm(data)
    if bgm:
        audio = ["-stream_loop", "-1", "-i", str(bgm)]
        print(f"BGM: {bgm.name}")
    else:
        audio = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        print("BGM 파일이 없어 무음으로 만듭니다 (assets/bgm 에 mp3 를 넣어 주세요)")
    reel = out_dir / "reel.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), *audio,
         "-map", "0:v", "-map", "1:a", "-t", f"{total:.2f}",
         "-vf", "fps=30,format=yuv420p", "-af", f"afade=t=out:st={max(0, total - FADE):.2f}:d={FADE}",
         "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
         "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
         "-movflags", "+faststart", str(reel)])
    shutil.copy2(build_dir / "r01.png", out_dir / "cover.png")
    if data.get("caption"):
        (out_dir / "caption.txt").write_text(data["caption"], encoding="utf-8")
    print(f"릴스 -> {reel}  ({total:.1f}초)")
