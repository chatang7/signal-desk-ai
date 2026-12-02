# 🌸 가시춘의 홍원 주간 보고 — 프로젝트 문 전용 Discord 봇

기존 SIGNAL DESK AI 뉴스 브리핑과 **코드·일정·발송 기록·웹훅이 독립적**인 주간 뉴스봇입니다. 별도 사이트는 필요 없습니다.

## 발송 형태

- **매주 일요일 20:23 KST**, 예약 누락 대비 20:53 KST 보조 실행. GitHub 예약 실행에는 지연·누락 가능성이 있습니다.
- 공식 핵심 소식 **3~5건**을 목표로 **Discord 메시지 하나(긴 기사형 Embed 하나)**로 묶습니다. 공식 소식이 1~2건이면 있는 것만 다루고, 새 공식 소식이 없으면 보내지 않습니다.
- 공식 소스: 림버스 컴퍼니 Steam 뉴스 API (앱 1973530), ProjectMoon Official YouTube Atom 피드 (채널 ID UCpqyr6h4RCXCEswHlkSjykA).
- 커뮤니티: r/limbuscompany 공개 Reddit RSS를 시도하지만 2026년 11월부터 접근이 제한·종료되어 실패할 수 있습니다. 그 경우 Steam의 림버스 컴퍼니 최근 활동 토론 게시물 제목을 대체 자료로 수집합니다.
- 기사: 가시춘의 도입 / 공식 업데이트와 신규 콘텐츠 / 공식 방송과 향후 일정 / 출처별 원문 링크 / 공개 커뮤니티 글 제목 / 창작 댓글 극장.
- **선택적 한국어 AI 요약:** GitHub Actions 저장소 secret으로 PROJECT_MOON_GEMINI_API_KEY를 별도로 설정하면 실제 주간 게시 시 공식 공지 요약을 근거 대조 후 한국어로 생성합니다. 출처 원문과 일치하는 문구를 요구하고 새 숫자는 거부합니다. 이 키는 기존 AI 뉴스용 GEMINI_API_KEY와 구별되며, 별도 API 사용량 또는 비용이 생길 수 있습니다. 설정하지 않으면 근거 없는 번역을 만들지 않고 공식 영문 원문 발췌와 한국어 안내를 사용합니다.
- **방송 세부 발언은 YouTube 피드만으로 확인할 수 없습니다.** 자막·전사 검증이 되지 않으면 세부 발언을 요약하지 않고 공식 영상과 공식 공지에서 확인된 사실만 적습니다.
- **실제 유저 반응은 공개 Reddit 게시물 또는 Steam 토론 주제 제목으로 확인된 논의 화제**입니다. 이를 정확한 댓글 인용, 전체 여론이나 찬반 비율로 제시하지 않습니다. Reddit/Steam 자료가 없으면 없는 것으로 표시합니다. Steam 토론 제목은 최근 활동 주제이며 이번 주 새로 작성된 의견이라는 뜻은 아닙니다.
- **창작 댓글 극장**은 돈키호테(열혈), 파우스트(분석), 히스클리프(직설)가 등장하는 비공식 팬 창작 대사입니다. 실제 유저 발언, 제작사 공식 발언 또는 원작 대사인 것처럼 소개하지 않습니다.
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
