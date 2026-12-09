# MarketBoss v0.1

개인 연구용 AI 투자위원회. 첨부 설명의 A 경로를 독립적으로 재구현한 Streamlit 앱이며, virattt 원본 코드의 복제본은 아닙니다. 원본: https://github.com/virattt/ai-hedge-fund (별도 설치 시 원본 라이선스 준수).

## GitHub 업로드 / 웹 실행
1. 저장소 Settings → General → Danger Zone에서 Private으로 전환합니다.
2. ZIP을 풀고 app.py, engine.py, data.py, requirements.txt, README.md, .gitignore를 저장소 루트에 올립니다. 기존 README.md는 덮어써도 되지만 기존 프로젝트 파일은 보존하세요. 숨김 파일 .gitignore가 빠지지 않도록 확인합니다.
3. https://share.streamlit.io/ 에 GitHub로 로그인, New app / Create app에서 저장소, main 브랜치, app.py를 지정합니다. 비공개 저장소 접근 권한을 부여해야 할 수 있습니다.
4. 배포 설정의 Secrets에 다음을 넣습니다. 키를 소스에 붙이지 마세요.

```toml
OPENAI_API_KEY = "본인의 실제 API 키"
OPENAI_MODEL = "gpt-4.1-mini"
```

5. 배포 후 앱 접근 권한을 비공개로 확인합니다(저장소 비공개와 앱 접근 권한은 별개). 휴대폰에서도 동일 URL로 로그인 후 사용 가능합니다. 무료 호스팅에는 리소스/절전 제한이 있습니다. OpenAI API는 ChatGPT 구독과 별도 과금됩니다. 모델명은 계정에서 사용 가능한 JSON 응답 지원 모델로 변경하세요.

## PC 또는 Codespaces
```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
로컬에서 AI 호출이 필요하면 .streamlit/secrets.toml을 만들어 위 TOML을 넣습니다. 이 파일은 커밋하지 않습니다.

## 기능과 제약
- Yahoo Finance 비공식 인터페이스를 사용하므로 네트워크·이용약관·누락·시세 지연에 유의. 공식 DART/SEC 수치와 검증 전 고객용 사용 금지. 날짜는 종목별 마지막 수신 거래일이며 장중일 수 있음. 분기말은 공시일이 아님. 기술지표는 미수정 종가 기준. 밸류에이션은 조회 당시 스냅샷.
- 국내: 005930.KS, 000660.KS, 247540.KQ / 해외: AAPL, NVDA. 한 번에 5개 이하.
- AI 호출은 기본 OFF. 키 없이 데이터 조회. AI 실행 체크 시 종목당 최대 5회 호출. 4개 분기 매출·영업이익·EPS 부족 시 기권. AI 근거는 제공 데이터 기반이지만 환각 가능.
- 전략: 딥 밸류는 그레이엄 2, 버핏 1, 멍거 1; 인플렉션은 드러켄밀러/린치 각 1; 펀더멘털 롱숏은 원본 정확한 가중치가 제공되지 않아 5명 동일 가중치의 롱 전용으로 구현. 중립은 0점 포함, 기권 제외. 양수 점수 비례 배분 후 최대 25% 제한. 초과분 현금. 공매도 없음.
- 매크로 카드: 주요 지수, VIX, 미 10년물, USD/KRW. 정책금리, FOMC, 경제 일정, VKOSPI, 지수 PER은 미구현. 각 시장 최근 수신값 사용(동일 날짜 보장 없음).
- FRED/DART/SEC 공식 API, 뉴스, 투자자별 과거 성과, 백테스트, 모의매매, 고객 계좌 연동, MDD, 자동 스케줄은 미구현. 진짜 투자자 의견이 아니며 투자 권유/주문을 수행하지 않음.
- JSON 다운로드는 수동 저장. 불변 장부나 영구 DB가 아님.

## 검사
`python -m unittest test_engine.py` (별도 테스트 파일도 업로드한 경우)
