#!/usr/bin/env python3
"""
한자(漢字) 검증 MCP Server
- 한자어 풀이, 한글 음으로 한자 검색, 한자어 유효성 검증
"""

import json
import os
import re
import glob
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("novel-hanja")

# =========================================
# 사전 데이터 로드
# =========================================

DICT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hanja_dict.json")
NOVEL_ROOT = os.getenv("NOVEL_ROOT", "/root/novel")

_hanja_dict = {}
_reading_index = {}  # 한글 음 → [한자 목록]

def _load_dict():
    global _hanja_dict, _reading_index
    if _hanja_dict:
        return

    if not os.path.isfile(DICT_PATH):
        raise FileNotFoundError(f"한자 사전 파일이 없습니다: {DICT_PATH}")

    with open(DICT_PATH, "r", encoding="utf-8") as f:
        _hanja_dict = json.load(f)

    # 역방향 인덱스: 한글 음 → 한자 목록
    for char, data in _hanja_dict.items():
        reading = data.get("음", "")
        if reading and "?" not in reading:
            if reading not in _reading_index:
                _reading_index[reading] = []
            _reading_index[reading].append(char)

            # 다음독(여러 읽기)도 인덱싱
            multi = data.get("다음독", "")
            if multi:
                for r in multi.split():
                    if r != reading and "?" not in r:
                        if r not in _reading_index:
                            _reading_index[r] = []
                        _reading_index[r].append(char)


def _is_cjk(char: str) -> bool:
    """CJK 통합 한자 범위 체크"""
    cp = ord(char)
    return (
        0x4E00 <= cp <= 0x9FFF      # CJK Unified Ideographs
        or 0x3400 <= cp <= 0x4DBF   # CJK Extension A
        or 0x20000 <= cp <= 0x2A6DF # CJK Extension B
        or 0xF900 <= cp <= 0xFAFF   # CJK Compatibility Ideographs
    )


# =========================================
# 1. 한자어 풀이
# =========================================

@mcp.tool()
def hanja_lookup(text: str) -> str:
    """한자 문자열의 각 글자별 음(읽기)과 훈(뜻)을 분석합니다.

    Args:
        text: 한자 문자열. 예: "天外歸還", "斬魔劍法", "華山派"
    """
    _load_dict()

    if not text.strip():
        return "오류: 텍스트를 입력하세요."

    lines = []
    readings = []
    total_strokes = 0
    has_unknown = False

    for char in text:
        if not _is_cjk(char):
            readings.append(char)
            continue

        entry = _hanja_dict.get(char)
        if entry:
            reading = entry.get("음", "?")
            hun = entry.get("훈", "")
            strokes = entry.get("획", 0)
            en = entry.get("en", "")

            hun_str = f"{hun} " if hun else ""
            stroke_str = f" ({strokes}획)" if strokes else ""
            en_str = f" [{en[:40]}]" if en else ""

            lines.append(f"  {char}: {hun_str}{reading}{stroke_str}{en_str}")
            readings.append(reading)
            total_strokes += strokes
        else:
            lines.append(f"  {char}: ❌ 사전에 없음 (U+{ord(char):04X})")
            readings.append("?")
            has_unknown = True

    result = [f"한자 풀이: {text}", ""]
    result.extend(lines)
    result.append("")
    result.append(f"읽기: {''.join(readings)}")
    if total_strokes > 0:
        result.append(f"총 {total_strokes}획")
    if has_unknown:
        result.append("")
        result.append("⚠️ 사전에 없는 글자가 있습니다. 존재하지 않는 한자일 수 있습니다.")

    return "\n".join(result)


# =========================================
# 2. 한글 음으로 한자 검색
# =========================================

@mcp.tool()
def hanja_search(reading: str, meaning_hint: str = "") -> str:
    """한글 음(읽기)으로 한자를 검색합니다. 뜻 힌트를 주면 관련 한자를 우선 표시합니다.

    Args:
        reading: 한글 음. 예: "검", "천", "화"
        meaning_hint: 뜻 힌트 (선택). 예: "칼", "하늘", "꽃"
    """
    _load_dict()

    reading = reading.strip()
    if not reading:
        return "오류: 한글 음을 입력하세요."

    chars = _reading_index.get(reading, [])
    if not chars:
        return f"'{reading}' 음에 해당하는 한자를 찾을 수 없습니다."

    # 정보 수집
    entries = []
    for char in chars:
        data = _hanja_dict.get(char, {})
        hun = data.get("훈", "")
        en = data.get("en", "")
        strokes = data.get("획", 0)
        entries.append({
            "char": char,
            "hun": hun,
            "en": en,
            "strokes": strokes,
        })

    # 힌트가 있으면 관련도 순으로 정렬
    meaning_hint = meaning_hint.strip() if meaning_hint else ""
    if meaning_hint:
        hint = meaning_hint
        hint_lower = hint.lower()

        def score(e):
            s = 0
            if hint in e["hun"]:
                s += 100
            if hint_lower in e["en"].lower():
                s += 50
            # 훈이 있는 것 우선
            if e["hun"]:
                s += 10
            return -s  # 높은 점수가 앞으로

        entries.sort(key=score)

    lines = [f"'{reading}' 음의 한자 ({len(entries)}자)", ""]

    recommended = False
    for e in entries:
        char = e["char"]
        hun = e["hun"]
        en = e["en"]
        strokes = e["strokes"]

        hun_str = f"{hun} " if hun else ""
        stroke_str = f" — {strokes}획" if strokes else ""
        en_str = f" [{en[:30]}]" if en else ""

        # 힌트 매칭 표시
        marker = ""
        if meaning_hint and not recommended:
            if meaning_hint in hun or meaning_hint.lower() in en.lower():
                marker = " ⭐ 추천"
                recommended = True

        lines.append(f"  {char} ({hun_str}{reading}){stroke_str}{en_str}{marker}")

    if meaning_hint and not recommended:
        lines.append("")
        lines.append(f"💡 힌트 '{meaning_hint}'에 정확히 맞는 한자가 없습니다. 위 목록에서 선택하세요.")

    return "\n".join(lines)


# =========================================
# 3. 의미 키워드로 한자 검색
# =========================================

@mcp.tool()
def hanja_meaning(keyword: str) -> str:
    """의미 키워드로 관련 한자를 검색합니다. 무공명/지명 작명 시 특정 뜻을 가진 한자를 찾을 때 유용합니다.

    Args:
        keyword: 의미 키워드 (한국어 또는 영어). 예: "불", "물", "fire", "sword", "하늘"
    """
    _load_dict()

    keyword = keyword.strip().lower()
    if not keyword:
        return "오류: 키워드를 입력하세요."

    results = []
    for char, data in _hanja_dict.items():
        if not _is_cjk(char):
            continue
        hun = data.get("훈", "")
        en = data.get("en", "")
        reading = data.get("음", "?")

        # 매칭 점수
        score = 0
        if hun and keyword in hun:
            score += 100
        if en and keyword in en.lower():
            score += 50

        if score > 0:
            results.append({
                "char": char,
                "hun": hun,
                "reading": reading,
                "en": en,
                "strokes": data.get("획", 0),
                "score": score,
            })

    if not results:
        return f"'{keyword}'에 해당하는 한자를 찾을 수 없습니다."

    # 점수순 → 획수순 정렬
    results.sort(key=lambda e: (-e["score"], e["strokes"]))

    # 상위 30개만 표시
    show = results[:30]
    lines = [f"'{keyword}' 의미의 한자 ({len(results)}자, 상위 {len(show)}자 표시)", ""]

    for e in show:
        hun_str = f"{e['hun']} " if e["hun"] else ""
        stroke_str = f" — {e['strokes']}획" if e["strokes"] else ""
        en_str = f" [{e['en'][:30]}]" if e["en"] else ""
        lines.append(f"  {e['char']} ({hun_str}{e['reading']}){stroke_str}{en_str}")

    if len(results) > 30:
        lines.append(f"\n  ... 외 {len(results) - 30}자")

    return "\n".join(lines)


# =========================================
# 4. 한자어 검증
# =========================================

@mcp.tool()
def hanja_verify(text: str, novel_id: str = "") -> str:
    """한자어의 유효성을 검증합니다. 각 글자의 사전 존재 여부를 확인하고, 소설 내 기존 한자어와 중복도 체크합니다.

    Args:
        text: 검증할 한자어. 예: "靑雲劍派", "天魔神功"
        novel_id: 소설 ID (선택). 예: "no-title-001". 지정하면 해당 소설의 settings/에서 기존 한자어와 중복을 체크합니다.
    """
    _load_dict()

    if not text.strip():
        return "오류: 텍스트를 입력하세요."

    lines = [f"한자어 검증: {text}", ""]

    # 1. 각 글자 존재 여부 + 읽기 조합
    all_valid = True
    readings = []
    cjk_count = 0

    for char in text:
        if not _is_cjk(char):
            readings.append(char)
            continue

        cjk_count += 1
        entry = _hanja_dict.get(char)
        if entry:
            reading = entry.get("음", "?")
            hun = entry.get("훈", "")
            readings.append(reading)

            hun_str = f" ({hun} {reading})" if hun else f" ({reading})"
            lines.append(f"  ✅ {char}{hun_str}")
        else:
            readings.append("?")
            all_valid = False
            lines.append(f"  ❌ {char}: 사전에 없음 (U+{ord(char):04X})")

    lines.append("")
    lines.append(f"읽기: {''.join(readings)}")

    if cjk_count == 0:
        lines.append("")
        lines.append("⚠️ 한자가 포함되어 있지 않습니다.")
    elif not all_valid:
        lines.append("")
        lines.append("❌ 사전에 없는 글자가 있습니다. 오자이거나 존재하지 않는 한자일 수 있습니다.")
    else:
        lines.append("")
        lines.append("✅ 모든 글자가 사전에 존재합니다.")

    # 2. 소설 내 중복 체크
    if novel_id:
        novel_dir = os.path.realpath(os.path.join(NOVEL_ROOT, novel_id))
        if not novel_dir.startswith(os.path.realpath(NOVEL_ROOT)):
            lines.append("")
            lines.append("⚠️ 잘못된 novel_id입니다.")
        elif os.path.isdir(novel_dir):
            existing_hanja = _find_existing_hanja(novel_dir)
            if existing_hanja:
                # 첫 글자 중복 체크
                first_char = text[0] if text else ""
                conflicts = []
                for existing, source in existing_hanja:
                    if existing == text:
                        conflicts.append(f"  ⚠️ 동일: {existing} ({source})")
                    elif existing[0] == first_char and len(existing) > 1:
                        conflicts.append(f"  💡 유사: {existing} ({source}) — 첫 글자 '{first_char}' 동일")

                if conflicts:
                    lines.append("")
                    lines.append(f"── {novel_id} 기존 한자어 대조 ──")
                    lines.extend(conflicts)
                else:
                    lines.append("")
                    lines.append(f"✅ {novel_id}에서 중복/유사 한자어 없음")

    return "\n".join(lines)


def _find_existing_hanja(novel_dir: str) -> list:
    """소설 폴더에서 기존 한자어를 수집한다."""
    results = []

    # settings/ 폴더의 마크다운 파일 검색
    patterns = [
        os.path.join(novel_dir, "settings", "*.md"),
        os.path.join(novel_dir, "CLAUDE.md"),
        os.path.join(novel_dir, "character-prompts.md"),
    ]

    for pattern in patterns:
        for filepath in glob.glob(pattern):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read()
                filename = os.path.basename(filepath)

                # CJK 문자열 추출 (2글자 이상 연속)
                for match in re.finditer(r'[\u4e00-\u9fff\u3400-\u4dbf]{2,}', content):
                    word = match.group()
                    results.append((word, filename))
            except Exception:
                continue

    # 중복 제거
    seen = set()
    unique = []
    for word, source in results:
        if word not in seen:
            seen.add(word)
            unique.append((word, source))

    return unique


# =========================================
# 서버 시작
# =========================================

if __name__ == "__main__":
    mcp.run()
