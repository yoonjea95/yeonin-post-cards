# 연인우체국 (@yeonin_post) 카드·릴스 저장소

커플이 연인에게 DM으로 보내고 싶은 콘텐츠 계정. 캐릭터는 무뚝뚝한 갈색 두더지(남친)와 눈치 빠른 하얀 여우(여친).
사용자와는 한국어로 이야기하고, 토큰·크레딧 비용에 민감하니 이미지는 꼭 필요할 때만 연다.
운영 메모·벤치마킹·캐릭터 원본·BGM 원본은 비공개 저장소 `yoonjea95/yeonin-post-private` 에 있다 (`진행상황.md` 부터 읽기).

## 게시 규칙
- 하루 **카드 2개(16:30, 21:30) + 릴스 1개(19:00)**, 한국 시간. 근거는 비공개 저장소 `벤치마킹_2026-12.md`
- 요일 시리즈: 월·목 공감 / 화·토 질문·밸런스게임 / 수·일 대신 전해줄게 / 금 테스트
- 마지막 장 CTA는 "💌 연인에게 보내기" 계열. 캡션은 질문 하나 + 해시태그 3~5개(+#연인우체국)
- 반응 좋았던 형식: 목록·치트시트(TOP5, ~하는 법), 남녀 대결 문구, 참여 지시("댓글에 1A 2B", "연인 태그")
- **게시(push to main)는 사용자에게 확인받은 뒤에만.** 새 계정이라 하루 3개를 넘기지 않는다

## 원고 → 게시
- 원고: `posts/<이름>.json`. 카드는 `cards`(cover·body·checklist·follow), 릴스는 `scenes`. 예시는 `posts/w2_*.json`
- 그림: 원고에 `"art": "assets/art/<이름>.webp"` (카드는 cover 카드 안, 릴스는 원고 맨 위). 1080x610, 흰 배경
- 예약: `queue/YYYY-MM-DD_HHMM_<이름>.json` 으로 올리면 GitHub Actions 가 렌더링해 `queue/<같은 이름>/` 폴더를 만들고, 그 시각이 지나면 게시한다.
  PC에서는 `python render.py posts/<이름>.json --queue YYYY-MM-DD_HHMM` 으로 폴더를 직접 만들어 올려도 된다
- 릴스 BGM은 Actions 가 비공개 저장소에서 가져온다(Secret `BGM_DEPLOY_KEY`). `assets/bgm/` 음원은 이 공개 저장소에 커밋하지 않는다
- 게시 시각 바꾸기 = queue 폴더 이름 바꾸기. 취소 = 폴더 삭제
- 시험은 main 이 아닌 브랜치에서 (렌더링만 하고 게시는 안 함)

## 그림 만들기 (Figma AI generate_image, 1536x864)
매번 아래 캐릭터 설명을 그대로 붙이고 SCENE 만 바꾼다. 받은 PNG는 `scale=1080:-1,pad=1080:610:0:(oh-ih)/2:white` 로 webp 변환.

> Cute Korean kawaii sticker-style illustration, soft pastel colors, thin dark brown outlines, plain pure white background, no text. Two characters, full body, centered with white space around them. MOLE: a chubby round brown mole boyfriend, egg-shaped fluffy body in warm cocoa brown (#9A7468) with a large pale beige belly patch, tiny black dot eyes, small pink nose, pink blush cheeks, short stubby pink paws, no visible ears. FOX: a slim white arctic fox girlfriend, pure white fluffy fur, large pointed ears with pale pink insides, big sparkly dark brown eyes with eyelashes, pink blush cheeks, a big fluffy white tail. Mole slightly shorter and much rounder than the fox.
> SCENE: ...

## 렌더링 검수
카드 본문은 항목 3개(items) / 4개(bullets) / 5개(checklist) 를 넘기면 넘친다. 릴스 큰 글씨는 3줄 이내.
