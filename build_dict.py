#!/usr/bin/env python3
"""
Unihan 데이터베이스에서 한자 사전 JSON을 빌드한다.
- kKorean (Yale 로마자) → 한글 변환
- kDefinition → 영어 정의
- kTotalStrokes → 획수
- 무협 빈출 한자 훈(뜻) 수동 보강
"""

import json
import zipfile
import os

# =========================================
# Yale 로마자 → 한글 변환 테이블
# =========================================
# 한국어 한자음의 Yale 로마자 표기 → 한글 매핑
# Unihan의 kKorean 필드는 Yale romanization을 사용한다.

YALE_TO_HANGUL = {
    "KA": "가", "KAK": "각", "KAN": "간", "KAL": "갈", "KAM": "감",
    "KAP": "갑", "KANG": "강", "KAY": "개", "KAYK": "객", "KE": "거",
    "KEN": "건", "KEL": "걸", "KEM": "검", "KEP": "겁", "KYENG": "경",
    "KYE": "계", "KO": "고", "KOK": "곡", "KON": "곤", "KOL": "골",
    "KONG": "공", "KWA": "과", "KWAK": "곽", "KWAN": "관", "KWAL": "괄",
    "KWANG": "광", "KWAY": "괘", "KWOY": "괴", "KWO": "교", "KWU": "구",
    "KWUK": "국", "KWUN": "군", "KWUL": "굴", "KWUNG": "궁", "KWEN": "권",
    "KWEL": "궐", "KWI": "귀", "KYUN": "균", "KKYUK": "극", "KUN": "근",
    "KUL": "글", "KUM": "금", "KUP": "급", "KUNG": "긍", "KI": "기",
    "KIN": "긴",
    "NA": "나", "NAK": "낙", "NAN": "난", "NAL": "날", "NAM": "남",
    "NAP": "납", "NANG": "낭", "NAY": "내", "NO": "노", "NOK": "녹",
    "NON": "논", "NONG": "농", "NWOY": "뇌", "NWU": "누", "NWK": "눅",
    "NUN": "눈", "NUNG": "능", "NI": "니", "NIK": "닉", "NIN": "닌",
    "NIL": "닐", "NIM": "님", "NIP": "닙",
    "TA": "다", "TAK": "탁", "TAN": "단", "TAL": "달", "TAM": "담",
    "TAP": "답", "TANG": "당", "TAY": "대", "TEK": "덕", "TO": "도",
    "TOK": "독", "TON": "돈", "TOL": "돌", "TONG": "동", "TWU": "두",
    "TWUN": "둔", "TWUL": "둘", "TUNG": "등", "TI": "디",
    "LA": "라", "LAK": "락", "LAN": "란", "LAM": "람", "LANG": "랑",
    "LAY": "래", "LAYK": "랙", "LYANG": "량", "LYE": "려", "LYEK": "력",
    "LYEN": "련", "LYEL": "렬", "LYEM": "렴", "LYEP": "렵", "LYENG": "령",
    "LYE2": "례", "LO": "로", "LOK": "록", "LON": "론", "LONG": "롱",
    "LWOY": "뢰", "LYO": "료", "LYONG": "룡", "LWU": "루", "LWUK": "룩",
    "LWUN": "룬", "LYU": "류", "LYUK": "륙", "LYUN": "륜", "LYUL": "률",
    "LUNG": "릉", "LI": "리", "LIK": "릭", "LIN": "린", "LIL": "릴",
    "LIM": "림", "LIP": "립",
    "MA": "마", "MAK": "막", "MAN": "만", "MAL": "말", "MAM": "맘",
    "MANG": "망", "MAY": "매", "MAYK": "맥", "MYEN": "면", "MYEL": "멸",
    "MYENG": "명", "MO": "모", "MOK": "목", "MON": "몬", "MONG": "몽",
    "MWO": "묘", "MWU": "무", "MWUK": "묵", "MWUN": "문", "MWUL": "물",
    "MI": "미", "MIK": "믹", "MIN": "민", "MIL": "밀", "MIM": "밈",
    "PA": "파", "PAK": "박", "PAN": "반", "PAL": "발", "PAM": "밤",
    "PAP": "법", "PANG": "방", "PAY": "배", "PAYK": "백", "PE": "버",
    "PEN": "번", "PEL": "벌", "PEM": "범", "PEP": "법", "PYENG": "병",
    "PO": "보", "POK": "복", "PON": "본", "PONG": "봉", "PWU": "부",
    "PWUK": "북", "PWUN": "분", "PWUL": "불", "PUNG": "붕", "PI": "비",
    "PIK": "빅", "PIN": "빈", "PIL": "필", "PING": "빙",
    "SA": "사", "SAK": "삭", "SAN": "산", "SAL": "살", "SAM": "삼",
    "SAP": "삽", "SANG": "상", "SAY": "새", "SAYK": "색", "SENG": "생",
    "SE": "서", "SEK": "석", "SEN": "선", "SEL": "설", "SEM": "섬",
    "SEP": "섭", "SYENG": "성", "SYE": "세", "SYEK": "석", "SO": "소",
    "SOK": "속", "SON": "손", "SOL": "솔", "SONG": "송", "SWOY": "쇄",
    "SWU": "수", "SWUK": "숙", "SWUN": "순", "SWUL": "술", "SWUNG": "숭",
    "SYU": "수", "SYUK": "숙", "SYUN": "순", "SI": "시", "SIK": "식",
    "SIN": "신", "SIL": "실", "SIM": "심", "SIP": "십", "SING": "싱",
    "SSANG": "쌍",
    "A": "아", "AK": "악", "AN": "안", "AL": "알", "AM": "암",
    "AP": "압", "ANG": "앙", "AY": "애", "AYK": "액", "YA": "야",
    "YAK": "약", "YAN": "얀", "YANG": "양", "YE": "어", "YEK": "억",
    "YEN": "언", "YEL": "얼", "EM": "엄", "EP": "업", "YENG": "영",
    "YEY": "예", "O": "오", "OK": "옥", "ON": "온", "OL": "올",
    "ONG": "옹", "WA": "와", "WAN": "완", "WAL": "왈", "WANG": "왕",
    "WAY": "외", "YO": "요", "YOK": "욕", "YONG": "용", "WU": "우",
    "WUK": "욱", "WUN": "운", "WUL": "울", "WUNG": "웅", "WEN": "원",
    "WEL": "월", "WI": "위", "YU": "유", "YUK": "육", "YUN": "윤",
    "YUL": "율", "YUNG": "융", "UN": "은", "UL": "을", "UM": "음",
    "UP": "읍", "UNG": "응", "UY": "의", "I": "이", "IK": "익",
    "IN": "인", "IL": "일", "IM": "임", "IP": "입", "ING": "잉",
    "CA": "자", "CAK": "작", "CAN": "잔", "CAL": "잘", "CAM": "잠",
    "CAP": "잡", "CANG": "장", "CAY": "재", "CAYK": "쟁", "CE": "저",
    "CEK": "적", "CEN": "전", "CEL": "절", "CEM": "점", "CEP": "접",
    "CENG": "정", "CEY": "제", "CO": "조", "COK": "족", "CON": "존",
    "COL": "졸", "CONG": "종", "CWA": "좌", "CWO": "죄", "CWU": "주",
    "CWUK": "죽", "CWUN": "준", "CWUNG": "중", "CUK": "즉", "CUN": "즌",
    "CUNG": "증", "CI": "지", "CIK": "직", "CIN": "진", "CIL": "질",
    "CIM": "짐", "CIP": "집", "CING": "징",
    "CHA": "차", "CHAK": "착", "CHAN": "찬", "CHAL": "찰", "CHAM": "참",
    "CHANG": "창", "CHAY": "채", "CHAYK": "책", "CHE": "처", "CHEK": "척",
    "CHEN": "천", "CHEL": "철", "CHEM": "첨", "CHEP": "첩", "CHYENG": "청",
    "CHO": "초", "CHOK": "촉", "CHON": "촌", "CHONG": "총", "CHOY": "최",
    "CHWU": "추", "CHWUK": "축", "CHWUN": "춘", "CHWUNG": "충", "CHWI": "취",
    "CHUK": "측", "CHI": "치", "CHIK": "칙", "CHIN": "친", "CHIL": "칠",
    "CHIM": "침", "CHIP": "칩", "CHING": "칭",
    "THA": "타", "THAK": "탁", "THAN": "탄", "THAL": "탈", "THAM": "탐",
    "THAP": "탑", "THANG": "탕", "THAY": "태", "THAYK": "택", "THE": "터",
    "THO": "토", "THOK": "톡", "THONG": "통", "THOY": "퇴", "THWU": "투",
    "THWUK": "특", "THI": "티",
    "PHA": "파", "PHAK": "팍", "PHAN": "판", "PHAL": "팔", "PHAY": "패",
    "PHAYK": "팩", "PHYEN": "편", "PHYENG": "평", "PHYE": "폐",
    "PHO": "포", "PHOK": "폭", "PHWU": "푸", "PHWUM": "품", "PHWUNG": "풍",
    "PHI": "피", "PHIK": "픽", "PHIL": "필", "PHIP": "핍",
    "HA": "하", "HAK": "학", "HAN": "한", "HAL": "할", "HAM": "함",
    "HAP": "합", "HANG": "항", "HAY": "해", "HAYK": "핵", "HYANG": "향",
    "HYE": "허", "HEN": "헌", "HEL": "헐", "HEM": "험", "HYENG": "형",
    "HYE2": "혜", "HO": "호", "HOK": "혹", "HON": "혼", "HOL": "홀",
    "HONG": "홍", "HWA": "화", "HWAN": "환", "HWAL": "활", "HWANG": "황",
    "HWOY": "회", "HWOYK": "획", "HWEN": "횐", "HYO": "효", "HWU": "후",
    "HWUN": "훈", "HWI": "휘", "HYYU": "휴", "HYUNG": "흉",
    "HUK": "흑", "HUN": "흔", "HUL": "흘", "HUM": "흠", "HUP": "흡",
    "HUNG": "흥", "HUY": "희", "HI": "히",
    # 추가 매핑 (누락 보완)
    "MWOY": "묘", "PWOY": "표", "SWOY2": "쇄",
    "KWOY2": "괴", "THWOY": "퇴",
    "NYE": "녀", "NYEK": "녁", "NYEN": "년", "NYEM": "념", "NYENG": "녕",
    "MYE": "며", "MYEN2": "면",
    "PYE": "별", "PYEN": "변", "PYEL": "별", "PYENG": "병",
    "KYO": "교", "KYU": "규", "KYUN2": "균",
    "SYO": "소",
    "CHYU": "추", "CHWEN": "천",
    # 2차 보완 (빈도순 상위)
    "KYEY": "계", "HOY": "회", "HYEN": "현", "PHYO": "표", "YEM": "염",
    "HYEP": "협", "CHENG": "청", "CHEY": "체", "KYEN": "견", "KWEY": "궤",
    "HYEY": "혜", "LOY": "뢰", "KOY": "괴", "PYEK": "벽", "MYO": "묘",
    "SEY": "세", "EN": "언", "PHYEY": "폐", "OY": "외", "KYEM": "겸",
    "E": "어", "KYEK": "격", "KUK": "국", "SUNG": "숭", "HYU": "휴",
    "KYEL": "결", "HWAK": "확", "KOYNG": "경", "YEP": "엽", "LYEY": "례",
    "CHUN": "춘", "CHUNG": "충", "CHUM": "침", "CAYNG": "쟁", "AYNG": "앵",
    "CWOY": "죄", "THYEN": "천", "THYEK": "척", "THYENG": "청",
    "KWUN2": "군", "SOY": "쇄", "NOY": "뇌", "TOY": "퇴",
    "PYO": "표", "NYO": "뇨", "LYE3": "예", "LYENG": "령",
    "SYE2": "세", "HYEL": "혈", "HYEK": "혁", "MOY": "매",
    "CWE": "죄", "THOY2": "퇴", "SWEY": "쇄",
    "KYEN2": "견", "PHYEN2": "편", "HEP": "흡",
    "KWEY2": "궤", "KWOYNG": "경", "CHYENG": "청",
    "NWUN": "눈", "THAYK2": "택",
}


def yale_to_hangul(yale_str: str) -> str:
    """Yale 로마자를 한글로 변환. 여러 읽기가 공백으로 구분될 수 있음."""
    results = []
    for token in yale_str.strip().split():
        token_upper = token.upper()
        if token_upper in YALE_TO_HANGUL:
            results.append(YALE_TO_HANGUL[token_upper])
        else:
            results.append(f"?{token}")
    return " ".join(results) if len(results) > 1 else (results[0] if results else "?")


# =========================================
# 무협 빈출 한자 훈(뜻) 보강 데이터
# =========================================

HANJA_MEANINGS = {
    # 자연/천체
    "天": "하늘", "地": "땅", "日": "날/해", "月": "달", "星": "별",
    "雲": "구름", "雨": "비", "風": "바람", "雪": "눈", "雷": "우레",
    "火": "불", "水": "물", "山": "산", "海": "바다", "川": "내",
    "石": "돌", "木": "나무", "花": "꽃", "草": "풀", "竹": "대나무",
    "龍": "용", "鳳": "봉황", "虎": "범", "鶴": "학", "蛇": "뱀",
    "馬": "말", "鷹": "매", "狼": "이리", "熊": "곰", "蝶": "나비",
    # 무기/전투
    "劍": "칼", "刀": "칼(도)", "槍": "창", "弓": "활", "矢": "화살",
    "斧": "도끼", "盾": "방패", "鞭": "채찍", "杖": "지팡이", "棍": "몽둥이",
    "拳": "주먹", "掌": "손바닥", "指": "손가락", "爪": "발톱", "腿": "다리",
    # 무공/내공
    "功": "공", "力": "힘", "氣": "기운", "勁": "힘(경)", "真": "참",
    "玄": "검을", "妙": "묘할", "絶": "끊을", "極": "다할", "無": "없을",
    "太": "클", "大": "큰", "神": "귀신/신", "聖": "성인", "魔": "마귀",
    "邪": "사특할", "正": "바를", "陰": "그늘", "陽": "볕", "道": "길",
    # 무공 동사
    "斬": "벨", "破": "깨뜨릴", "殺": "죽일", "擊": "칠", "衝": "찌를",
    "飛": "날", "旋": "돌", "刺": "찌를", "裂": "찢을", "碎": "부술",
    "轉": "구를", "舞": "춤출", "閃": "번쩍일", "震": "진동할", "爆": "터질",
    # 사람/신분
    "人": "사람", "男": "남자", "女": "여자", "子": "아들", "王": "임금",
    "帝": "임금(제)", "皇": "임금(황)", "將": "장수", "師": "스승", "弟": "아우",
    "兄": "형", "父": "아비", "母": "어미", "夫": "남편", "妻": "아내",
    "老": "늙을", "少": "적을", "童": "아이", "俠": "협", "客": "손",
    # 조직/장소
    "門": "문", "派": "갈래", "宗": "마루", "家": "집", "堂": "마루(당)",
    "閣": "집(각)", "殿": "전각", "宮": "궁궐", "城": "성", "樓": "다락",
    "塔": "탑", "院": "집(원)", "莊": "마을", "谷": "골짜기", "嶺": "고개",
    "峰": "봉우리", "崖": "절벽", "林": "숲", "園": "동산", "池": "못",
    # 색깔
    "靑": "푸를", "赤": "붉을", "白": "흰", "黑": "검을", "黃": "누를",
    "紫": "자줏빛", "金": "쇠/금", "銀": "은", "玉": "구슬", "丹": "붉을",
    "翠": "비취", "碧": "푸를(벽)", "蒼": "푸를(창)", "緋": "붉을(비)",
    # 추상/성질
    "明": "밝을", "暗": "어두울", "光": "빛", "影": "그림자", "夢": "꿈",
    "幻": "허깨비", "空": "빌", "寂": "고요할", "靜": "고요할", "動": "움직일",
    "生": "날", "死": "죽을", "血": "피", "魂": "넋", "鬼": "귀신",
    "仙": "신선", "佛": "부처", "禪": "선", "心": "마음", "情": "뜻",
    "義": "옳을", "忠": "충성", "孝": "효도", "仁": "어질", "勇": "날랠",
    "智": "지혜", "信": "믿을", "禮": "예도", "德": "큰", "武": "호반",
    # 숫자/방향
    "一": "한", "二": "두", "三": "석", "四": "넷", "五": "다섯",
    "六": "여섯", "七": "일곱", "八": "여덟", "九": "아홉", "十": "열",
    "百": "일백", "千": "일천", "萬": "일만",
    "東": "동녘", "西": "서녘", "南": "남녘", "北": "북녘", "中": "가운데",
    "上": "위", "下": "아래", "左": "왼", "右": "오른", "前": "앞", "後": "뒤",
    # 동작/상태
    "長": "길", "短": "짧을", "高": "높을", "深": "깊을", "廣": "넓을",
    "速": "빠를", "疾": "빠를(질)", "緩": "느릴", "强": "강할", "弱": "약할",
    "輕": "가벼울", "重": "무거울", "新": "새", "古": "옛", "永": "길(영)",
    "久": "오랠", "遠": "멀", "近": "가까울", "隱": "숨을", "現": "나타날",
    # 소설 작명 빈출
    "葉": "잎", "河": "물", "莫": "없을", "淡": "맑을", "張": "베풀",
    "鐵": "쇠", "蘇": "되살아날", "燕": "제비", "霞": "놀", "藝": "재주",
    "烟": "연기", "塵": "티끌", "雙": "쌍", "辰": "별(진)", "族": "겨레",
    "殘": "남을", "點": "점", "法": "법", "術": "재주", "經": "날",
    "典": "법", "訣": "비결", "秘": "비밀", "奧": "깊을", "意": "뜻",
    "形": "모양", "式": "법", "步": "걸음", "手": "손", "身": "몸",
    "眼": "눈", "耳": "귀", "口": "입", "足": "발", "頭": "머리",
    "背": "등", "胸": "가슴", "腰": "허리", "骨": "뼈", "筋": "힘줄",
    "皮": "가죽", "肉": "고기",
    # 한자 급수 시험 빈출
    "學": "배울", "敎": "가르칠", "問": "물을", "答": "대답할", "書": "글",
    "文": "글월", "字": "글자", "言": "말씀", "話": "말씀(화)", "語": "말씀(어)",
    "讀": "읽을", "寫": "쓸", "見": "볼", "聞": "들을", "知": "알",
    "思": "생각할", "想": "생각할(상)", "愛": "사랑", "恨": "한할", "怒": "성낼",
    "喜": "기쁠", "悲": "슬플", "樂": "즐길", "苦": "쓸", "病": "병",
    "醫": "의원", "藥": "약", "食": "먹을", "飮": "마실", "酒": "술",
    "茶": "차", "米": "쌀", "肝": "간",
    "歸": "돌아갈", "還": "돌아올", "外": "바깥",
}


def build_dict():
    """Unihan ZIP에서 한자 사전 JSON을 빌드한다."""
    zip_path = os.path.join(os.path.dirname(__file__), "Unihan.zip")
    if not os.path.exists(zip_path):
        print("오류: Unihan.zip을 먼저 다운로드하세요.")
        return

    # 1. Unihan 데이터 파싱
    readings = {}  # char -> {kKorean, kDefinition}
    strokes = {}   # char -> stroke count

    with zipfile.ZipFile(zip_path, "r") as z:
        # Readings
        with z.open("Unihan_Readings.txt") as f:
            for line in f.read().decode("utf-8").split("\n"):
                if line.startswith("#") or not line.strip():
                    continue
                parts = line.split("\t")
                if len(parts) < 3:
                    continue
                cp, field, value = parts[0], parts[1], parts[2]
                char = chr(int(cp[2:], 16))
                if char not in readings:
                    readings[char] = {}
                if field == "kKorean":
                    readings[char]["kKorean"] = value
                elif field == "kDefinition":
                    readings[char]["kDefinition"] = value

        # Strokes (kTotalStrokes is in IRGSources since Unicode 15.1)
        with z.open("Unihan_IRGSources.txt") as f:
            for line in f.read().decode("utf-8").split("\n"):
                if line.startswith("#") or not line.strip():
                    continue
                parts = line.split("\t")
                if len(parts) < 3:
                    continue
                cp, field, value = parts[0], parts[1], parts[2]
                if field == "kTotalStrokes":
                    char = chr(int(cp[2:], 16))
                    # kTotalStrokes can have multiple values (simplified/traditional)
                    strokes[char] = int(value.split()[0])

    # 2. 한국어 읽기가 있는 항목만 필터링 + 한글 변환
    hanja_dict = {}
    unmapped = set()

    for char, data in readings.items():
        korean_yale = data.get("kKorean")
        if not korean_yale:
            continue

        # Yale → 한글 변환
        hangul = yale_to_hangul(korean_yale)

        # 변환 실패한 것 추적
        if "?" in hangul:
            unmapped.add(korean_yale)

        # 첫 번째 읽기만 사용 (다음독이 있으면 첫 번째)
        primary_hangul = hangul.split()[0] if " " in hangul else hangul

        entry = {
            "음": primary_hangul,
        }

        # 훈(뜻) - 수동 보강 데이터 우선, 없으면 빈칸
        if char in HANJA_MEANINGS:
            entry["훈"] = HANJA_MEANINGS[char]

        # 영어 정의
        if "kDefinition" in data:
            entry["en"] = data["kDefinition"]

        # 획수
        if char in strokes:
            entry["획"] = strokes[char]

        # 다음독 (여러 읽기)
        if " " in hangul:
            entry["다음독"] = hangul

        hanja_dict[char] = entry

    # 3. JSON 출력
    output_path = os.path.join(os.path.dirname(__file__), "hanja_dict.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(hanja_dict, f, ensure_ascii=False, indent=1)

    print(f"완료: {len(hanja_dict)}자 → {output_path}")
    print(f"훈(뜻) 보강: {sum(1 for v in hanja_dict.values() if '훈' in v)}자")

    if unmapped:
        print(f"\n변환 실패 Yale 코드 ({len(unmapped)}개):")
        for u in sorted(unmapped)[:20]:
            print(f"  {u}")


if __name__ == "__main__":
    build_dict()
