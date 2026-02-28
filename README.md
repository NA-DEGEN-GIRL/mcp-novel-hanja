# mcp-novel-hanja

무협/판타지 소설 집필용 한자(漢字) 검증 MCP 서버.

LLM이 한자어(무공명, 문파명, 인명 등)를 만들 때 존재하지 않는 한자를 쓰거나 뜻이 맞지 않는 조합을 방지한다.

## 도구 (4개)

| 도구 | 설명 | 예시 |
|------|------|------|
| `hanja_lookup` | 한자 → 음/훈/획수 분석 | `hanja_lookup("天外歸還")` → 천외귀환, 43획 |
| `hanja_search` | 한글 음으로 한자 검색 | `hanja_search("검", "칼")` → 劍 추천 |
| `hanja_meaning` | 의미 키워드로 한자 탐색 | `hanja_meaning("fire")` → 火, 炎, 烽... |
| `hanja_verify` | 한자어 유효성 + 중복 체크 | `hanja_verify("靑雲劍派", "no-title-001")` |

## 사전 데이터

- Unicode Unihan 데이터베이스 기반 (9,050자)
- Yale 로마자 → 한글 자동 변환 (97% 성공률)
- 무협 빈출 한자 285자에 한국어 훈(뜻) 수동 보강
- 획수 100% 커버리지

## 설치

```bash
pip install mcp
```

## MCP 등록 (`.mcp.json`)

```json
{
  "novel-hanja": {
    "command": "python3",
    "args": ["/path/to/hanja_server.py"]
  }
}
```

## 사전 재빌드

```bash
# Unihan.zip 다운로드 후
python3 build_dict.py
```
