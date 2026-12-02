# 🌸 가시춘의 홍원 주간 보고 — 프로젝트 문 전용 Discord 봇

기존 SIGNAL DESK AI 뉴스 브리핑과 **코드·일정·발송 기록·웹훅이 독립적**인 주간 뉴스봇입니다. 별도 사이트는 필요 없습니다.

## 발송 형태

- **매주 일요일 20:23 KST**, 예약 누락 대비 20:53 KST 보조 실행. GitHub 예약 실행에는 지연·누락 가능성이 있습니다.
- **공식 업데이트 최대 2건 + 공식 방송 최대 1건**, 즉 주간 **핵심 2~3건**을 한국어 제목과 핵심 한 문장으로 **Discord 게시물 하나**에 묶습니다. 공식 소식이 부족하면 있는 것만 다루고, 없으면 보내지 않습니다.
- 공식 소스: 림버스 컴퍼니 Steam 뉴스 API (앱 1973530), ProjectMoon Official YouTube Atom 피드 (채널 ID UCpqyr6h4RCXCEswHlkSjykA).
- 커뮤니티: r/limbuscompany 공개 Reddit RSS를 시도하지만 2026년 11월부터 접근이 제한·종료되어 실패할 수 있습니다. 그 경우 Steam의 림버스 컴퍼니 최근 활동 토론 게시물 제목을 대체 자료로 수집합니다.
- 기사: 한국어 요약 2~3건 / 공식 출처 링크 / 관련 **공식 이미지 1장** / 팬 토론 주제 1건 / 짧은 창작 댓글 2개. 1,500자 이내를 목표로 하며 영문 공지 본문을 그대로 붙이지 않습니다.
- **한국어 요약:** 기존 GitHub secret `GEMINI_API_KEY`를 설정했다면 주간 실제 전송 때 공식 출처를 근거 대조해 한국어 제목과 요약을 생성합니다. 전용 `PROJECT_MOON_GEMINI_API_KEY`가 있으면 전용 키를 우선합니다. AI 호출이 실패하거나 키가 없어도 한국어 제목·요약의 규칙 기반 안전한 대체문을 사용합니다. **영문 공지 원문은 본문에 그대로 붙이지 않습니다.** API 사용량은 키에 연결된 계정의 할당량을 소모합니다.
- **관련 이미지:** 선정된 Steam 공식 공지에서 사진을 1장 우선 수집합니다. 공식 공지 그림이 없으면 ProjectMoon 공식 YouTube 영상 썸네일, 그다음 림버스 컴퍼니 Steam 게임 대표 이미지를 검증해 사용합니다. 안전한 HTTPS/이미지 MIME 확인에 실패하면 사진 없이 전송합니다. 비공식 팬아트나 출처 불명의 짤을 공식 자료인 것처럼 사용하지 않습니다.
- **방송 세부 발언은 YouTube 피드만으로 확인할 수 없습니다.** 자막·전사 검증이 되지 않으면 세부 발언을 요약하지 않고 공식 영상과 공식 공지에서 확인된 사실만 적습니다.
- **실제 유저 반응은 공개 Reddit 게시물 또는 Steam 토론 주제 제목으로 확인된 논의 화제**입니다. 이를 정확한 댓글 인용, 전체 여론이나 찬반 비율로 제시하지 않습니다. Reddit/Steam 자료가 없으면 없는 것으로 표시합니다. Steam 토론 제목은 최근 활동 주제이며 이번 주 새로 작성된 의견이라는 뜻은 아닙니다.
- **창작 댓글 극장**은 돈키호테(열혈), 파우스트(분석), 히스클리프(직설) 중 매주 2명이 짧게 등장하는 비공식 팬 창작 대사입니다. 실제 유저 발언, 제작사 공식 발언 또는 원작 대사인 것처럼 소개하지 않습니다.
- 발송 후 data/project_moon_weekly_state.json 의 한국시간 ISO 주차에 기록해 같은 주 중복 게시를 막습니다.

## Discord 연결 방법

1. Discord에서 새로운 채널(예: #프로젝트문-주간보고)을 만듭니다.
2. 채널 설정 → 연동 → 웹후크 → 새 웹후크로 **별도** 웹후크를 생성하고 주소를 복사합니다.
3. GitHub 저장소 chatang7/signal-desk-ai → Settings → Secrets and variables → Actions → New repository secret으로 이동합니다.
4. 비밀키 이름을 **PROJECT_MOON_DISCORD_WEBHOOK_URL**로 지정하고, Discord 웹후크 URL을 저장합니다. 채팅이나 저장소 코드에 토큰을 공유하지 마세요.
5. 매주 일요일 정기 발송됩니다. 바로 확인하려면 GitHub Actions → Project Moon weekly Discord briefing → Run workflow를 실행합니다. 기본 동작은 **미리보기만** 생성하고 발송하지 않습니다. 실제 발송은 send_now 옵션을 켜야 하며 해당 주 1회 한도가 소진됩니다.

## 안전한 미리보기와 테스트

~~~bash
python -m unittest discover -s project_moon_weekly/tests -p "test_*.py" -v
python project_moon_weekly/weekly.py
~~~

원본 AI 봇의 DISCORD_WEBHOOK_URL, data/discord_state.json, scripts/discord_post.py, 기존 예약 작업은 사용하거나 수정하지 않습니다.

**제약사항:** 공식 방송의 자동 음성 인식/전사 및 Reddit·Steam 실제 댓글 본문 전체의 심층 감성 분석은 포함되지 않습니다. 공식 영상 제목과 공개 게시물 제목만으로 불확실한 내용을 만들어 내지 않는 것을 우선합니다.
