BGM 파일(mp3/m4a/wav)을 여기에 넣으면 릴스마다 한 곡씩 돌아가며 깔려요.
- 음악 파일은 공개 저장소에 올리지 않아요(.gitignore). 그래서 릴스는 PC에서 만들어 올려요:
    python render.py posts/reel_제목.json --queue 2026-12-10_2100
  만들어진 queue/2026-12-10_2100_reel_제목/ 폴더(reel.mp4 포함)를 커밋·push 하면 그 시각에 게시돼요.
- attribution_needed/ 의 Kevin MacLeod 곡은 CC BY 라서 캡션에 출처 표기가 필요해요. 자동 선택에서는 빠지고,
  쓰려면 원고에 "bgm": "assets/bgm/attribution_needed/파일.mp3" 를 적고 캡션 끝에
  Music: "곡명" Kevin MacLeod (incompetech.com) / CC BY 4.0 를 넣으세요.
