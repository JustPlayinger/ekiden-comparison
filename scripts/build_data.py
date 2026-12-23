"""Build expanded multi-season (2024-2026) database into prototype/data.js.
Reads (read-only) from feasibility/ and prototype/raw_2026/; never modifies feasibility/.
"""
import csv
import json
import re
import unicodedata
from collections import defaultdict, Counter
from pathlib import Path

import pymupdf as pdf
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
FEAS_DIR = ROOT / "feasibility"
OLD_RAW = FEAS_DIR / "raw"
RAW26 = Path(__file__).resolve().parent / "raw_2026"
RAW_MEETS = Path(__file__).resolve().parent / "raw_meets"
OUT_PATH = Path(__file__).resolve().parent / "data.js"

SCHOOL_COLORS = {
    "早稲田": {"primary": "#8B1C2E", "accent": "#B83349", "short": "早大", "zh": "早稻田"},
    "青山学院": {"primary": "#007A4D", "accent": "#169866", "short": "青学", "zh": "青山学院"},
    "駒澤": {"primary": "#5B2C82", "accent": "#7D44AD", "short": "驹泽", "zh": "驹泽"},
    "国学院": {"primary": "#7A1F5C", "accent": "#A3337D", "short": "国学", "zh": "国学院"},
    "城西": {"primary": "#C88A04", "accent": "#1B4F9C", "short": "城西", "zh": "城西"},
    "中央": {"primary": "#C8232C", "accent": "#E63946", "short": "中央", "zh": "中央"},
    "東洋": {"primary": "#1B2E52", "accent": "#304C7F", "short": "东洋", "zh": "东洋"},
    "創価": {"primary": "#1D4E89", "accent": "#C92A2A", "short": "创价", "zh": "创价"},
    "帝京": {"primary": "#B8292F", "accent": "#D94349", "short": "帝京", "zh": "帝京"},
    "東京国際": {"primary": "#006994", "accent": "#168AAD", "short": "东国", "zh": "东京国际"},
    "日本体育": {"primary": "#103B6B", "accent": "#235A96", "short": "日体", "zh": "日本体育"},
    "東海": {"primary": "#005BAC", "accent": "#227AD1", "short": "东海", "zh": "东海"},
    "順天堂": {"primary": "#B81D33", "accent": "#D83B52", "short": "顺大", "zh": "顺天堂"},
    "東京農業": {"primary": "#1F6B48", "accent": "#348C63", "short": "东农", "zh": "东京农业"},
    "大東文化": {"primary": "#1C6E3B", "accent": "#2E8B57", "short": "大东", "zh": "大东文化"},
    "立教": {"primary": "#552B7A", "accent": "#7646A1", "short": "立教", "zh": "立教"},
    "山梨学院": {"primary": "#193F6E", "accent": "#316099", "short": "山学", "zh": "山梨学院"},
    "神奈川": {"primary": "#0066B3", "accent": "#2484CC", "short": "神大", "zh": "神奈川"},
    "中央学院": {"primary": "#663A91", "accent": "#8552B5", "short": "中院", "zh": "中央学院"},
    "日本": {"primary": "#C21E56", "accent": "#DF4278", "short": "日大", "zh": "日本大"},
    "明治": {"primary": "#4B2668", "accent": "#6E3B96", "short": "明大", "zh": "明治"},
    "法政": {"primary": "#E05A14", "accent": "#F27935", "short": "法大", "zh": "法政"},
    "専修": {"primary": "#145A38", "accent": "#25855A", "short": "专修", "zh": "专修"},
    "国士舘": {"primary": "#9B1D20", "accent": "#254E85", "short": "国士", "zh": "国士馆"},
    "駿河台": {"primary": "#264B82", "accent": "#3B6CB7", "short": "骏河", "zh": "骏河台"},
    "麗澤": {"primary": "#0F766E", "accent": "#14B8A6", "short": "丽泽", "zh": "丽泽"},
    "拓殖": {"primary": "#D9531E", "accent": "#F0703A", "short": "拓殖", "zh": "拓殖"},
    "筑波": {"primary": "#5B3A8C", "accent": "#7C56B5", "short": "筑波", "zh": "筑波"},
    "亜細亜": {"primary": "#1D6FA5", "accent": "#3B93CC", "short": "亚大", "zh": "亚细亚"},
    "芝浦工業": {"primary": "#15803D", "accent": "#22C55E", "short": "芝浦", "zh": "芝浦工业"},
    "関西学院": {"primary": "#1E40AF", "accent": "#3B82F6", "short": "关学", "zh": "关西学院"},
    "京都産業": {"primary": "#6D28D9", "accent": "#8B5CF6", "short": "京产", "zh": "京都产业"},
    "立命館": {"primary": "#881337", "accent": "#BE123C", "short": "立命", "zh": "立命馆"},
    "関西": {"primary": "#1E3A8A", "accent": "#2563EB", "short": "关大", "zh": "关西"},
    "皇學館": {"primary": "#7C2D12", "accent": "#B45309", "short": "皇学", "zh": "皇学馆"},
    "札幌学院": {"primary": "#0369A1", "accent": "#0EA5E9", "short": "札学", "zh": "札幌学院"},
    "上武": {"primary": "#334155", "accent": "#64748B", "short": "上武", "zh": "上武"},
    "東京経済": {"primary": "#0F4C81", "accent": "#2563EB", "short": "东经", "zh": "东京经济"},
    "平成国際": {"primary": "#B45309", "accent": "#D97706", "short": "平国", "zh": "平成国际"},
    "桜美林": {"primary": "#831843", "accent": "#BE185D", "short": "樱美", "zh": "樱美林"},
    "明治学院": {"primary": "#A16207", "accent": "#CA8A04", "short": "明学", "zh": "明治学院"},
    "育英": {"primary": "#047857", "accent": "#10B981", "short": "育英", "zh": "育英"},
    "立正": {"primary": "#991B1B", "accent": "#DC2626", "short": "立正", "zh": "立正"},
    "流通経済": {"primary": "#0E7490", "accent": "#06B6D4", "short": "流经", "zh": "流通经济"},
    "慶應義塾": {"primary": "#1D3557", "accent": "#C1121F", "short": "庆应", "zh": "庆应义塾"},
    "日本薬科": {"primary": "#0F766E", "accent": "#2DD4BF", "short": "日药", "zh": "日本药科"},
    "武蔵野学院": {"primary": "#4338CA", "accent": "#6366F1", "short": "武学", "zh": "武藏野学院"},
}

FALLBACK_PALETTE = ["#334155", "#475569", "#3F6212", "#155E75", "#6B21A8", "#9A3412", "#1E40AF", "#86198F"]

# Comprehensive Japanese Shinjitai & Traditional -> Simplified Chinese map (covers all 284+ kanji in 2,068 athletes)
JA_TO_ZH_PAIRS = (
    "並并亜亚來来価价倉仓倖幸倫伦偉伟偲思傑杰傳传儘尽優优児儿冨富冴冴凜凛凱凯別别剛刚剣剑創创勁劲務务勝胜協协"
    "呂吕咲咲員员啓启営营園园埼崎堅坚場场堺堺塙塙塚冢塩盐増增壽寿夢梦奧奥奨奖婦妇學学実实宮宫寛宽寧宁専专尋寻"
    "岡冈島岛崚崚嵐岚嶋岛嶺岭巻卷帰归幹干広广庫库強强徠来徳德徹彻恵惠惇惇愛爱慶庆憲宪應应戸户拡扩斉齐斎斋昇升"
    "晄晃暁晓暉晖曽曾東东柊柊栁柳栃栃栄荣栞栞桒桑桜樱桝桝條条梶梶棟栋椙杉楊杨楓枫業业楽乐榅榅榊榊榎榎槙槙槻槻"
    "樋樋樫樫樹树橋桥檜桧櫂櫂櫨栌櫻樱欄栏欽钦歓欢歩步気气氷冰沖冲沢泽洸洸涼凉淺浅済济渉涉渋涩湊凑湧涌湯汤準准"
    "滉滉滝泷漣涟潟泻潤润澁涩澤泽澪澪濃浓瀧泷瀬濑熱热瑠琉環环産产畑畑畠畠當当療疗皐皋碁棋磯矶礒矶祐佑稜棱稟禀"
    "稲稻穏稳窪洼竜龙笹笹筥筥築筑篠筱篤笃簡简紀纪純纯紘纮細细紳绅絃弦絆绊経经結结統统綱纲網网綴缀綸纶綾绫緑绿"
    "緒绪練练織织纓缨罍罍羅罗義义習习聖圣聡聪脇胁脩修興兴舘馆舩船荘庄華华萩萩葉叶蒼苍蓮莲蔵藏薫薰薬药藪薮蘭兰"
    "衛卫製制覇霸見见規规設设詠咏詩诗誠诚請请諒谅謙谦豊丰貫贯貴贵賀贺賢贤輔辅輝辉輪轮農农辺边辻辻連连進进達达"
    "遠远遼辽邉边郷乡鈴铃鉄铁銀银銅铜錬炼鍋锅鍜锻鎗枪長长開开間间関关陳陈陸陆陽阳際际電电響响順顺須须領领頼赖"
    "顕显類类風风颯飒飛飞飯饭館馆馬马馳驰駆驱駈驱駒驹駕驾駿骏騎骑鳥鸟鳳凤鶴鹤鷲鹫鷹鹰麗丽麿麿黒黑龍龙"
    "國国濱浜廣广齊齐眞真𠮷吉邊边髙高﨑崎濵浜塚冢𣘺桥"
    "則则圓圆塁垒壱壹応应摂摄時时渓溪渕渊獅狮現现範范籔薮紅红紡纺紬绸総总與与蔦茑蔭荫裏里観观護护貝贝財财遙遥鍬锹門门鯉鲤"
)
JA_TO_ZH = str.maketrans(JA_TO_ZH_PAIRS[0::2], JA_TO_ZH_PAIRS[1::2])

FOREIGN_ZH_ALIASES = {
    "エティーリ": "埃蒂里 etir",
    "キピエゴ": "基皮耶戈 kipiego",
    "キムタイ": "金泰 kimtai",
    "ムチーニ": "穆奇尼 muchini",
    "キップケメイ": "基普克梅 kipkemei",
    "ムトゥク": "穆图库 mutuku",
    "レマイヤン": "莱迈扬 lemaiyan",
    "ロンギサ": "隆吉萨 longisa",
    "キクンビ": "基昆比 kikumbi",
    "キプルト": "基普鲁托 kipruto",
    "ムセンビ": "穆森比 musembi",
    "ネイヤイ": "内亚伊 neiyai",
    "ムイル": "穆伊鲁 muiru",
    "モゲニ": "莫格尼 mogeni",
    "キプロプ": "基普罗普 kiprop",
    "ネルソン": "尼尔森 nelson",
    "ワンジル": "万吉鲁 wanjiru",
}

CANON_MAP = str.maketrans("國濱廣澤齊齋眞𠮷邊學龍髙﨑濵塚𣘺", "国浜広沢斉斎真吉辺学龍高崎浜塚橋")

SCHOOL_ALIAS = {
    "早": "早稲田", "早大": "早稲田", "早稲田": "早稲田",
    "青学": "青山学院", "青学大": "青山学院", "青山学": "青山学院", "青山学院": "青山学院",
    "駒": "駒澤", "駒大": "駒澤", "駒沢": "駒澤", "駒澤": "駒澤",
    "国学": "国学院", "国学院": "国学院", "國學院": "国学院",
    "城西": "城西",
    "中": "中央", "中大": "中央", "中央": "中央",
    "東洋": "東洋",
    "創価": "創価",
    "帝京": "帝京",
    "東国": "東京国際", "東国大": "東京国際", "東京国際": "東京国際",
    "日体": "日本体育", "日体大": "日本体育", "日本体育": "日本体育",
    "東海": "東海",
    "順": "順天堂", "順大": "順天堂", "順天堂": "順天堂",
    "東農": "東京農業", "東農大": "東京農業", "東京農": "東京農業", "東京農業": "東京農業",
    "大東": "大東文化", "大東大": "大東文化", "大東文化": "大東文化",
    "立": "立教", "立大": "立教", "立教": "立教",
    "山梨学": "山梨学院", "山学": "山梨学院", "山梨学院": "山梨学院",
    "神": "神奈川", "神大": "神奈川", "神奈川": "神奈川",
    "中央学": "中央学院", "中院": "中央学院", "中央学院": "中央学院",
    "日": "日本", "日大": "日本", "日本": "日本",
    "明": "明治", "明大": "明治", "明治": "明治",
    "法": "法政", "法大": "法政", "法政": "法政",
    "専": "専修", "専大": "専修", "専修": "専修",
    "国士": "国士舘", "国士館": "国士舘", "国士舘": "国士舘",
    "駿": "駿河台", "駿河台": "駿河台",
    "麗沢": "麗澤", "麗澤": "麗澤",
    "拓": "拓殖", "拓大": "拓殖", "拓殖": "拓殖",
    "筑波": "筑波",
    "亜": "亜細亜", "亜大": "亜細亜", "亜細亜": "亜細亜",
    "芝浦工": "芝浦工業", "芝浦工業": "芝浦工業",
    "関学": "関西学院", "関西学院": "関西学院",
    "京産": "京都産業", "京都産業": "京都産業",
    "立命": "立命館", "立命館": "立命館",
    "関": "関西", "関大": "関西", "関西": "関西",
    "皇学館": "皇學館", "皇學館": "皇學館",
    "札学": "札幌学院", "札幌学院": "札幌学院",
    "慶": "慶應義塾", "慶大": "慶應義塾", "慶応": "慶應義塾", "慶應": "慶應義塾", "慶應義塾": "慶應義塾",
    "東経": "東京経済", "東京経済": "東京経済",
    "平成国際": "平成国際",
    "桜美林": "桜美林",
    "明学": "明治学院", "明治学院": "明治学院",
    "日薬": "日本薬科", "日薬大": "日本薬科", "日本薬": "日本薬科", "日本薬科": "日本薬科",
    "流経": "流通経済", "流通経済": "流通経済",
    "武学": "武蔵野学院", "武蔵野学院": "武蔵野学院",
    "高崎経": "高崎経済", "高崎経済": "高崎経済",
    "関福": "関西福祉", "大阪経": "大阪経済", "大経": "大阪経済",
    "同志社": "同志社", "近畿": "近畿", "びわこ成蹊スポーツ": "びわこ成蹊",
}

KNOWN_UNI_KEYS = set(SCHOOL_COLORS.keys()) | set(SCHOOL_ALIAS.keys()) | set(SCHOOL_ALIAS.values())

NON_UNI_TOKENS = (
    "高校", "学園高", "中学", "ガス", "製薬", "ハウス", "自動車", "電機", "重工", "建設",
    "銀行", "電力", "鉄道", "東日本", "西日本", "播磨", "製鋼", "化成", "化学", "医科大学G",
    "通運", "電工", "倉庫", "食品", "乳業", "新聞", "放送", "警察", "自衛隊", "市役所",
    "役場", "クラブ", "陸協", "体協", "アスリート", "プロジェクト", "グループ", "トヨタ",
    "ホンダ", "Honda", "SUBARU", "旭化成", "富士通", "日立", "NEC", "NTT", "花王", "GMO",
    "ロジスティード", "サンベルクス", "ヤクルト", "マツダ", "住友", "九電工", "中電工",
    "安川", "黒崎", "コニカ", "愛三", "トーエネック", "中央発條", "セキノ", "NDソフト",
    "ひらまつ", "SGホールディングス", "NTN", "プレス工業", "Kao", "Nike", "NIKE", "On",
    "ASICS", "ミズノ", "コモディイイダ", "小森", "大塚", "西鉄", "戸上", "富士山の銘水",
    "埼玉医科大学G", "M&A", "三菱", "JR", "YKK", "KAO", "JFE", "AC", "RC", "TC", "SC", "RT",
)

ROMAN_FOREIGN_MAP = {
    "ETIR": "エティーリ", "KIMTAI": "キムタイ", "KIMUTAI": "キムタイ",
    "MUCHINI": "ムチーニ", "KIPKEMEI": "キップケメイ", "KIPIEGO": "キピエゴ",
    "MUTUKU": "ムトゥク", "LEMAIYAN": "レマイヤン", "LONGISA": "ロンギサ",
    "KIKUMBI": "キクンビ", "KIPRUTO": "キプルト", "MUSEMBI": "ムセンビ",
    "NEIYAI": "ネイヤイ", "MUIRU": "ムイル", "MOGENI": "モゲニ",
    "KIPROP": "キプロプ", "NELSON": "ネルソン", "WANJIRU": "ワンジル",
    "KAMAU": "カマウ", "KIPLAGAT": "キプラガット", "KIPCHIRCHIR": "キプチルチル",
    "BETT": "ベット", "GAYU": "ガユ",
}

def is_university_team(raw: str) -> bool:
    if not raw:
        return False
    s = unicodedata.normalize("NFKC", raw).strip()
    # Handle prefecture/country separator like "東　京・青山学院大" or "帝京大 ・ＪＰＮ"
    s = re.sub(r"[・･](JPN|KEN|ETH|UGA|USA|TAN|ERI|AUS|NZL|GBR|CAN|MAR|BRN)$", "", s, flags=re.I).strip()
    if "・" in s:
        parts = [p.strip() for p in s.split("・") if p.strip()]
        s = parts[-1] if parts else s
    s_clean = re.sub(r"[\s　]", "", s).split("(")[0].split("（")[0]
    s_clean = re.sub(r"(駅伝部|陸上競技部|陸上部|競走部)$", "", s_clean)
    if not s_clean or len(s_clean) < 2:
        return False
    if any(tok in s_clean for tok in NON_UNI_TOKENS):
        return False
    if "高" in s_clean and not any(ok in s_clean for ok in ("高崎", "高知", "高千穂", "高岡")):
        return False
    if s_clean.endswith(("大学", "大", "大院", "大学院")):
        return True
    ns = norm_school(s_clean)
    return ns in KNOWN_UNI_KEYS

FOREIGN_SHORT = [
    ("城西", "キムタイ"), ("創価", "ムチーニ"), ("日本", "キップケメイ"),
    ("山梨学院", "キピエゴ"), ("東京国際", "エティーリ"), ("山梨学院", "ムトゥク"),
    ("駿河台", "レマイヤン"), ("拓殖", "ロンギサ"), ("創価", "キクンビ"),
    ("日本薬科", "キプルト"), ("東京国際", "ムセンビ"), ("麗澤", "ネイヤイ"),
    ("平成国際", "ムイル"), ("亜細亜", "モゲニ"), ("帝京", "キプロプ"),
    ("桜美林", "ネルソン"), ("大東文化", "ワンジル"), ("城西", "キプチルチル"),
    ("東京国際", "カマウ"), ("山梨学院", "キplagat"), ("日本", "シャドラック"),
    ("創価", "スティーブン"), ("国士舘", "カマウ"), ("国士舘", "ピーター"),
]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"[\s・･　]", "", s)
    return s.translate(CANON_MAP)


def norm_school(s: str) -> str:
    s = (s or "").split("(")[0].split("（")[0]
    s = norm(s)
    s = re.sub(r"(駅伝部|陸上競技部|陸上部|競走部)$", "", s)
    if s.startswith("学連") and len(s) > 3:
        s = s[2:]
    # Strip duplicated prefecture prefix from Student Half PDF (e.g., 愛知愛知工業大, 東京東京国際大)
    for pref in ("北海道", "神奈川", "東京", "千葉", "埼玉", "茨城", "栃木", "群馬", "大阪", "京都", "兵庫", "愛知", "福岡", "長野", "新潟", "山形", "宮城", "静岡", "岐阜", "三重", "広島", "岡山", "沖縄"):
        if s.startswith(pref + pref):
            s = s[len(pref):]
        elif s.startswith(pref) and len(s) > len(pref) + 2:
            rest = s[len(pref):]
            if rest.endswith(("大", "大学")) and not s.startswith((
                "東京国際", "東京農業", "東京経済", "東京大学", "東京学芸", "東京理科", "東京工業",
                "神奈川大", "千葉大", "茨城大", "埼玉大", "大阪経済", "大阪体育", "大阪大",
                "京都産業", "京都大", "愛知工業", "愛知大", "静岡大", "広島経済", "広島大",
                "新潟大", "山形大", "筑波", "岡山大", "福岡大", "北海道", "北海学園", "兵庫", "宮城", "三重", "岐阜", "長野", "沖縄",
            )):
                s = rest
    if s.endswith("大学"):
        s = s[:-2]
    elif s.endswith("大") and len(s) >= 2:
        s = s[:-1]
    return SCHOOL_ALIAS.get(s, s)


def canon_name(sch: str, raw_name: str) -> str:
    n = re.sub(r"\([^)]*\)", "", raw_name or "")
    n = re.sub(r"（[^）]*）", "", n)
    n = n.split("(")[0].split("（")[0]
    # Handle Romanized foreign athlete names (e.g. Hokuren "RICHARD Etir")
    up = unicodedata.normalize("NFKC", n).upper()
    for eng, kata in ROMAN_FOREIGN_MAP.items():
        if eng in up:
            n = kata
            break
    n = norm(n)
    # Known PDF character & Gaiji quirks
    if sch == "日本" and ("本櫂知" in n):
        n = "橋本櫂知"
    if sch == "日本体育" and ("田黎大" in n) and len(n) == 4 and not n[0].isalnum():
        n = "吉田黎大"
    if sch == "山梨学院" and n == "傅法谷元":
        n = "傳法谷元"
    n = re.sub(r"[\ue000-\uf8ff\ufffd]", "", n)
    for f_sch, short in FOREIGN_SHORT:
        if sch == f_sch and short in n:
            return short
    return n


def parse_sec(t: str):
    if not t:
        return None
    t = t.strip().lstrip("0") if re.match(r"^0\d:", t.strip()) else t.strip()
    parts = t.split(":")
    try:
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
        if len(parts) == 2:
            return int(parts[0]) * 60 + float(parts[1])
        return float(parts[0])
    except ValueError:
        return None


def fmt_clean_time(t: str) -> str:
    t = t.strip()
    if t.startswith("0:"):
        t = t[2:]
    if re.match(r"^0\d:\d\d:\d\d", t):
        t = t[1:]
    return t


def chars_of(page):
    return [
        (a["bbox"][0], a["origin"][1], a["c"])
        for b in page.get_text("rawdict", flags=0)["blocks"]
        for l in b.get("lines", [])
        for s in l["spans"]
        for a in s["chars"]
    ]


def get_box(ch, x1, x2, y, eps=3.5):
    return norm("".join(w[2] for w in sorted(ch) if x1 <= w[0] < x2 and abs(w[1] - y) < eps))


def event_metadata(ev: str, leg: int, date: str):
    # Hakone return legs (6-10) are +1 day
    if ev in ("箱根101", "箱根102") and leg >= 6:
        y, m, d = map(int, date.split("-"))
        date = f"{y:04d}-{m:02d}-{d + 1:02d}"

    if ev in ("学生半马25", "学生半马26"):
        yr = "2025" if ev.endswith("25") else "2026"
        return dict(name=f"{yr} 日本学生半马", short=f"{yr[2:]}学生半马", date=date, mode="individual", category="road_half", distance_km=21.0975, leg_label="半马", nature="学生锦标赛", is_long=True)
    if ev in ("预选25", "预选26"):
        yr = "2025" if ev.endswith("25") else "2026"
        ed = "102" if yr == "2025" else "103"
        return dict(name=f"{yr} 箱根{ed}预选半马", short=f"{yr[2:]}箱根预选", date=date, mode="individual", category="road_half", distance_km=21.0975, leg_label="半马", nature="箱根预选", is_long=True)
    if ev == "上尾半马26":
        return dict(name="2026 上尾半马", short="26上尾半马", date=date, mode="individual", category="road_half", distance_km=21.0975, leg_label="半马", nature="公路半马", is_long=True)
    if ev == "世田谷246半马26":
        return dict(name="2026 世田谷246半马", short="26世田谷半马", date=date, mode="individual", category="road_half", distance_km=21.0975, leg_label="半马", nature="公路半马", is_long=True)
    if ev == "宫古半马26":
        return dict(name="2026 宫古三文鱼半马", short="26宫古半马", date=date, mode="individual", category="road_half", distance_km=21.0975, leg_label="半马", nature="公路半马", is_long=True)
    if ev == "甲佐十英里25":
        return dict(name="2025 第50届熊本甲佐十英里", short="25甲佐10英里", date=date, mode="individual", category="road_half", distance_km=16.09, leg_label="10英里", nature="公路赛", is_long=True)
    if ev in ("关东一部半马26", "关东二部半马26"):
        div = "一部" if "一部" in ev else "二部"
        return dict(name=f"2026 关东校际{div}半马", short=f"26关东{div}半马", date=date, mode="individual", category="road_half", distance_km=21.0975, leg_label="半马", nature="校际赛", is_long=True)
    if ev in ("MARCH25", "MARCH26"):
        yr = "20" + ev[-2:]
        return dict(name=f"{yr} MARCH对抗赛 10000m 第{leg}组", short=f"{yr[2:]}MARCH·{leg}组", date=date, mode="individual", category="track", distance_km=10.0, leg_label=f"第{leg}组", nature="对抗赛", is_long=False)
    if ev == "八王子10000_25":
        return dict(name=f"2025 八王子长距离 10000m 第{leg}组", short=f"25八王子·{leg}组", date=date, mode="individual", category="track", distance_km=10.0, leg_label=f"第{leg}组", nature="记录会", is_long=False)
    if ev == "日本锦标赛10000_26":
        return dict(name="2026 日本锦标赛 10000m 决赛", short="26日本锦标10k", date=date, mode="individual", category="track", distance_km=10.0, leg_label="决赛", nature="全国锦标赛", is_long=False)
    if ev == "金栗纪念5000_26":
        return dict(name=f"2026 金栗纪念 5000m 第{leg}组", short=f"26金栗5k·{leg}组", date=date, mode="individual", category="track", distance_km=5.0, leg_label=f"第{leg}组", nature="记录会", is_long=False)
    if ev == "金栗纪念10000_26":
        return dict(name="2026 金栗纪念 10000m 决赛", short="26金栗10k", date=date, mode="individual", category="track", distance_km=10.0, leg_label="决赛", nature="记录会", is_long=False)
    if ev.startswith("Hokuren"):
        m = re.match(r"Hokuren(.+)(5000|10000)_26", ev)
        if m:
            st, dist_s = m.group(1), m.group(2)
            grp = {1: "A组", 2: "B组", 3: "C组", 4: "D组", 5: "E组", 0: "公开组"}.get(leg, f"第{leg}组")
            dkm = 10.0 if dist_s == "10000" else 5.0
            ds = "10k" if dist_s == "10000" else "5k"
            return dict(name=f"2026 Hokuren {st}站 {dist_s}m {grp}", short=f"26Hokuren{st}{ds}", date=date, mode="individual", category="track", distance_km=dkm, leg_label=grp, nature="记录会", is_long=False)
    if ev in ("全日本选考25", "全日本选考26"):
        yr = "20" + ev[-2:]
        return dict(name=f"{yr} 全日本关东选考 第{leg}组", short=f"{yr[2:]}选考·{leg}组", date=date, mode="individual", category="track", distance_km=10.0, leg_label=f"第{leg}组", nature="选考会", is_long=False)
    if ev == "关西选考26":
        return dict(name=f"2026 全日本关西选考 第{leg}组", short=f"26关西选考·{leg}组", date=date, mode="individual", category="track", distance_km=10.0, leg_label=f"第{leg}组", nature="选考会", is_long=False)
    if ev in ("日体大333_10000_26", "日体大333_NCG5000_26", "日体大333_5000_26"):
        dist_s = "10000" if "10000" in ev else "5000"
        ncg = "NCG " if "NCG" in ev else ""
        lbl = f"第{leg}组" if leg else "决赛"
        return dict(name=f"2026 第333回日体大 {ncg}{dist_s}m {lbl}", short=f"26日体333·{dist_s[:2].replace('50','5')}k", date=date, mode="individual", category="track", distance_km=10.0 if dist_s == "10000" else 5.0, leg_label=lbl, nature="记录会", is_long=False)
    if ev.startswith(("东海大253", "东海大254", "国士馆11月", "国士馆12月", "平成国际135", "顺天堂4月", "网走夏季", "关东春季", "关东新人")):
        is10 = "10000" in ev
        yr = "2026" if ev.endswith("_26") else "2025"
        yr_s = yr[2:]
        base = ev.removesuffix("_26").removesuffix("_25").replace("10000", "").replace("5000", "")
        lbl = f"第{leg}组" if leg else "决赛"
        nat = "校际赛" if "新人" in base else "记录会"
        return dict(name=f"{yr} {base} {'10000m' if is10 else '5000m'} {lbl}", short=f"{yr_s}{base}{'10k' if is10 else '5k'}", date=date, mode="individual", category="track", distance_km=10.0 if is10 else 5.0, leg_label=lbl, nature=nat, is_long=False)
    if ev.startswith(("日本校际", "关西校际")):
        is10 = "10000" in ev
        yr = "2026" if ev.endswith("_26") else "2025"
        yr_s = yr[2:]
        base = ev.removesuffix("_26").removesuffix("_25").replace("10000", "").replace("5000", "")
        lbl = f"第{leg}组" if leg else "决赛"
        return dict(name=f"{yr} {base} {'10000m' if is10 else '5000m'} {lbl}", short=f"{yr_s}{base}{'10k' if is10 else '5k'}", date=date, mode="individual", category="track", distance_km=10.0 if is10 else 5.0, leg_label=lbl, nature="校际赛", is_long=False)
    if ev in ("箱根101", "箱根102"):
        ed = "101" if ev == "箱根101" else "102"
        dists = {1: 21.3, 2: 23.1, 3: 21.4, 4: 20.9, 5: 20.8, 6: 20.8, 7: 21.3, 8: 21.4, 9: 23.1, 10: 23.0}
        cat = "mountain_5" if leg == 5 else ("mountain_6" if leg == 6 else "ekiden")
        cn = "一二三四五六七八九十"[leg - 1]
        return dict(name=f"第{ed}届箱根 {cn}区", short=f"箱根{ed}·{cn}区", date=date, mode="ekiden", category=cat, distance_km=dists.get(leg, 21.0), leg_label=f"{cn}区" + ("(上山)" if leg == 5 else ("(下山)" if leg == 6 else "")), nature="三大驿传", is_long=True)
    if ev in ("全日本24", "全日本25", "全日本26"):
        yr = "20" + ev[-2:]
        dists = {1: 9.5, 2: 11.1, 3: 11.9, 4: 11.8, 5: 12.4, 6: 12.8, 7: 17.6, 8: 19.7}
        cn = "一二三四五六七八"[leg - 1]
        dkm = dists.get(leg, 12.0)
        return dict(name=f"{yr} 全日本 {cn}区", short=f"{yr[2:]}全日·{cn}区", date=date, mode="ekiden", category="ekiden", distance_km=dkm, leg_label=f"{cn}区", nature="三大驿传", is_long=dkm >= 15.0)
    if ev in ("出云24", "出云25", "出云26"):
        yr = "20" + ev[-2:]
        dists = {1: 8.0, 2: 5.8, 3: 8.5, 4: 6.2, 5: 6.4, 6: 10.2}
        cn = "一二三四五六"[leg - 1]
        return dict(name=f"{yr} 出云 {cn}区", short=f"{yr[2:]}出云·{cn}区", date=date, mode="ekiden", category="ekiden", distance_km=dists.get(leg, 8.0), leg_label=f"{cn}区", nature="三大驿传", is_long=False)
    if ev in ("高中驿传24", "高中驿传25"):
        yr = "20" + ev[-2:]
        dists = {1: 10.0, 2: 3.0, 3: 8.1, 4: 8.1, 5: 3.0, 6: 5.0, 7: 5.0}
        cn = "一二三四五六七"[leg - 1]
        return dict(name=f"{yr} 全国高中驿传 {cn}区", short=f"{yr[2:]}都大路·{cn}区", date=date, mode="ekiden", category="hs_ekiden", distance_km=dists.get(leg, 5.0), leg_label=f"{cn}区", nature="高中驿传", is_long=False)
    if ev == "全日本选考26":
        return dict(name=f"2026 全日本关东选考 第{leg}组", short=f"26选考·{leg}组", date=date, mode="individual", category="track", distance_km=10.0, leg_label=f"第{leg}组", nature="选考会", is_long=False)
    if "10000" in ev:
        lbl = f"第{leg}组" if leg else "决赛"
        yr = "2026 " if ev.endswith("_26") else "2025 "
        yr_s = "26" if ev.endswith("_26") else "25"
        base = ev.removesuffix("_26").replace("10000", "")
        return dict(name=f"{yr}{base} 10000m {lbl}".strip(), short=f"{yr_s}{base} 10k", date=date, mode="individual", category="track", distance_km=10.0, leg_label=lbl, nature="记录会" if ("日体大" in ev or "NCG" in ev or "早大" in ev) else "校际赛", is_long=False)
    if "5000" in ev:
        lbl = f"第{leg}组" if leg else "决赛"
        yr = "2026 " if ev.endswith("_26") else "2025 "
        yr_s = "26" if ev.endswith("_26") else "25"
        base = ev.removesuffix("_26").replace("5000", "")
        return dict(name=f"{yr}{base} 5000m {lbl}".strip(), short=f"{yr_s}{base} 5k", date=date, mode="individual", category="track", distance_km=5.0, leg_label=lbl, nature="记录会" if ("日体大" in ev or "NCG" in ev or "早大" in ev) else "校际赛", is_long=False)
    return dict(name=ev, short=ev, date=date, mode="individual", category="track", distance_km=3.0 if "3000" in ev else 5.0, leg_label=f"第{leg}组" if leg else "决赛", nature="对抗赛", is_long=False)


# ========================
# PARSERS FOR 2026 OFFICIAL SOURCES
# ========================
def parse_relay_pdf(path: Path, page_idx: int, start, step, base, dx, x1, x2, N, n):
    doc = pdf.open(path)
    g = doc[page_idx]
    c = chars_of(g)
    rows = []
    for i in range(N):
        y = start + step * i
        team = get_box(c, x1, x2, y + step / 3, 6)
        names = [get_box(c, base + j * dx, base + (j + 1) * dx, y, 3.8) for j in range(n)]
        line = get_box(c, base, 1250, y + step * 2 / 3, 3.8)
        times = re.findall(r"(?:\d:)?\d\d:\d\d", line)
        if len(times) != n or not team or "選抜" in team:
            continue
        sch = norm_school(team)
        for j in range(n):
            if names[j] and len(names[j]) >= 2:
                rows.append((j + 1, sch, names[j], times[j], None, None))
    return rows


def parse_half26(path: Path):
    rows = []
    for page in pdf.open(path):
        words = page.get_text("words")
        for x, y, _, _, t, *_ in words:
            if not (355 <= x <= 372) or not re.fullmatch(r"\d:\d\d:\d\d", t):
                continue
            def part(lo, hi, yy, eps=2.6):
                return "".join(s[4] for s in sorted(words) if lo <= s[0] < hi and abs(s[1] - yy) < eps)
            rank_s = part(35, 58, y + 4, 6)
            name = part(75, 140, y, 2.5)
            sch_raw = part(140, 210, y + 8.3, 3.0)
            if not name or not sch_raw:
                continue
            sch = norm_school(sch_raw)
            s5 = part(210, 245, y, 2.5)
            s10 = part(248, 283, y, 2.5)
            s15 = part(285, 320, y, 2.5)
            s20 = part(322, 356, y, 2.5)
            splits = [s5, s10, s15, s20, t] if all(re.match(r"^\d+:\d\d", x) for x in [s5, s10, s15, s20]) else None
            rk = int(re.findall(r"\d+", rank_s)[0]) if re.findall(r"\d+", rank_s) else None
            rows.append((0, sch, name, t, rk, splits))
    return rows


def parse_q26(path: Path):
    rows = []
    for page in pdf.open(path):
        words = page.get_text("words")
        for x, y, _, _, t, *_ in words:
            if not (412 <= x <= 445) or not re.fullmatch(r"\d:\d\d:\d\d", t):
                continue
            def part(lo, hi, yy, eps=2.5):
                return "".join(s[4] for s in sorted(words) if lo <= s[0] < hi and abs(s[1] - yy) < eps)
            rank_s = part(25, 50, y, 3.5)
            name_raw = part(70, 198, y, 2.5)
            sch_raw = part(198, 286, y, 2.5)
            if not name_raw or not sch_raw:
                continue
            # Extract grade if present e.g. (4)
            gm = re.search(r"\((\d)\)", name_raw)
            grade = int(gm.group(1)) if gm else None
            sch = norm_school(sch_raw)
            s5 = part(286, 320, y, 2.5)
            s10 = part(320, 353, y, 2.5)
            s15 = part(353, 386, y, 2.5)
            s20 = part(386, 415, y, 2.5)
            splits = [s5, s10, s15, s20, t] if all(re.match(r"^\d+:\d\d", x) for x in [s5, s10, s15, s20]) else None
            rk = int(re.findall(r"\d+", rank_s)[0]) if re.findall(r"\d+", rank_s) else None
            rows.append((0, sch, name_raw, t, rk, splits, grade))
    return rows


def parse_ageo26(path: Path):
    rows = []
    for page in pdf.open(path):
        words = page.get_text("words")
        for x, y, _, _, t, *_ in words:
            if not (620 <= x <= 645) or not re.fullmatch(r"\d:\d\d:\d\d", t):
                continue
            def part(lo, hi, yy, eps=2.5):
                return "".join(s[4] for s in sorted(words) if lo <= s[0] < hi and abs(s[1] - yy) < eps)
            rank_s = part(50, 82, y, 3.0)
            name = part(110, 188, y, 2.5)
            sch_raw = part(188, 285, y, 2.5)
            if not name or not sch_raw:
                continue
            sch = norm_school(sch_raw)
            s5 = fmt_clean_time(part(285, 332, y, 2.5))
            s10 = fmt_clean_time(part(334, 380, y, 2.5))
            s15 = fmt_clean_time(part(430, 476, y, 2.5))
            s20 = fmt_clean_time(part(526, 572, y, 2.5))
            splits = [s5, s10, s15, s20, t] if all(re.match(r"^\d+:\d\d", x) for x in [s5, s10, s15, s20]) else None
            rk = int(re.findall(r"\d+", rank_s)[0]) if re.findall(r"\d+", rank_s) else None
            rows.append((0, sch, name, t, rk, splits))
    return rows


def parse_html_table(path: Path):
    raw = path.read_bytes()
    txt = raw.decode("cp932", "ignore")
    if "順位" not in txt:
        txt = raw.decode("utf-8", "ignore")
    soup = BeautifulSoup(txt, "html.parser")
    rows = []
    for tr in soup.select("tr"):
        tds = tr.select("td")
        if len(tds) < 6:
            continue
        # Scan LEFT-TO-RIGHT from col 4 for the FIRST finish-time cell (avoids trailing net-time/PB columns!)
        t_idx = None
        for i in range(4, len(tds)):
            val = tds[i].get_text(strip=True)
            if re.fullmatch(r"(?:\d:)?\d{1,2}:\d{2}(?:\.\d{1,2})?", val):
                t_idx = i
                break
        if t_idx is None:
            continue
        t = tds[t_idx].get_text(strip=True)
        rk_txt = tds[0].get_text(strip=True)
        rk = int(re.findall(r"\d+", rk_txt)[0]) if re.findall(r"\d+", rk_txt) else None
        sch_td = tds[t_idx - 1]
        # School name is usually first text chunk before prefecture (skip if it looks like a time)
        sch_parts = sch_td.get_text(" ", strip=True).split()
        if not sch_parts or re.match(r"^\d+:\d+", sch_parts[0]):
            continue
        sch_raw = sch_parts[0]
        # Name cell: 6-col table (half) has name at col 2, 8-col table (track) has name at col 3
        name_col = 2 if len(tds) <= 6 else 3
        if name_col >= t_idx - 1:
            name_col = max(1, t_idx - 2)
        name_raw = tds[name_col].get_text(" ", strip=True)
        gm = re.search(r"\((\d)\)", name_raw)
        grade = int(gm.group(1)) if gm else None
        name_clean = name_raw.split("(")[0].strip()
        if not name_clean or not sch_raw:
            continue
        sch = norm_school(sch_raw)
        if not sch or re.search(r"\d", sch):
            continue
        rows.append((0, sch, name_clean, t, rk, None, grade))
    return rows


def parse_n26(path: Path):
    """Parse Men's 5000m (p1-11), NCG 5000m (p12), Men's 10000m (p13-18) university runners."""
    doc = pdf.open(path)
    rows = []
    for p_idx in range(min(18, len(doc))):
        page = doc[p_idx]
        lines = page.get_text().splitlines()
        title = lines[0].strip() if lines else ""
        if "女子" in title:
            continue
        if title.startswith("NCG") and "5000" in title:
            ev = "NCG5000_26"
            base_heat = 0
        elif "10000" in title:
            ev = "日体大10000_26"
            base_heat = (p_idx - 12) * 2
        else:
            ev = "日体大5000_26"
            base_heat = p_idx * 2
        words = page.get_text("words")
        for x, y, _, _, t, *_ in words:
            if not re.fullmatch(r"\d\d:\d\d\.\d\d", t):
                continue
            is_right = x > 300
            dx = 237.5 if is_right else 0
            heat = base_heat + (2 if is_right else 1)
            def part(lo, hi, yy, eps=2.4):
                return "".join(s[4] for s in sorted(words) if (lo + dx) <= s[0] < (hi + dx) and abs(s[1] - yy) < eps)
            sch_raw = part(170, 224, y)
            if "大学" not in sch_raw and "大" not in sch_raw:
                continue
            if "高" in sch_raw:
                continue
            name_raw = part(118, 170, y)
            rk_s = part(74, 94, y)
            rk = int(re.findall(r"\d+", rk_s)[0]) if re.findall(r"\d+", rk_s) else None
            # Extract grade from trailing (1)-(4)
            gs = re.findall(r"\((\d)\)", name_raw)
            grade = int(gs[-1]) if gs and gs[-1] in "1234" else None
            name_clean = name_raw.split("(")[0]
            if not name_clean or len(name_clean) < 2:
                continue
            sch = norm_school(sch_raw)
            rows.append((ev, heat, sch, name_clean, t, rk, grade, p_idx + 1))
    return rows


def clean_uni_school(raw: str) -> str:
    s = unicodedata.normalize("NFKC", raw or "").strip()
    s = re.sub(r"[・･](JPN|KEN|ETH|UGA|USA|TAN|ERI|AUS|NZL|GBR|CAN|MAR|BRN)$", "", s, flags=re.I).strip()
    if "・" in s:
        parts = [p.strip() for p in s.split("・") if p.strip()]
        s = parts[-1] if parts else s
    return norm_school(s)


def parse_march_2025(path: Path):
    """Parse MARCH対抗戦 2025 (4 heats of 10000m) from blog.neet-shikakugets.com."""
    soup = BeautifulSoup(path.read_text("utf-8", "ignore"), "html.parser")
    tbls = soup.select("table")
    rows = []
    # Tables 1..4 correspond to Heats 1..4
    for heat_idx, tbl in enumerate(tbls[1:5], 1):
        for tr in tbl.select("tr")[1:]:
            tds = [c.get_text(" ", strip=True) for c in tr.select("td")]
            if len(tds) < 4:
                continue
            rk_m = re.findall(r"\d+", tds[0])
            rk = int(rk_m[0]) if rk_m else None
            tm_m = re.search(r"\d{2}:\d{2}\.\d{2}", tds[1])
            if not tm_m:
                continue
            tm = tm_m.group(0)
            name_raw = tds[2]
            gm = re.search(r"\((\d)\)", name_raw)
            grade = int(gm.group(1)) if gm else None
            name_clean = re.sub(r"\([^)]*\)", "", name_raw).strip()
            sch = norm_school(tds[3])
            if name_clean and sch:
                rows.append((heat_idx, sch, name_clean, tm, rk, grade))
    return rows


def parse_keni_athlete_cell(cell_text: str):
    """Parse keni-sports athlete cell like '飯田 翔大 青山学院 3年' or 'ガユ サミュエル 専修'."""
    txt = unicodedata.normalize("NFKC", cell_text or "").strip()
    gm = re.search(r"(\d)年\s*$", txt)
    grade = int(gm.group(1)) if gm else None
    if gm:
        txt = txt[:gm.start()].strip()
    parts = txt.split()
    if len(parts) < 2:
        return None, None, grade
    sch_raw = parts[-1]
    name_raw = " ".join(parts[:-1])
    return norm_school(sch_raw), name_raw, grade


def parse_keni_tables(path: Path, has_heat: bool = True):
    """Parse keni-sports HTML 'タイム順' or single results table (e.g. march_2026, setagaya_2026, miyako_2026)."""
    soup = BeautifulSoup(path.read_text("utf-8", "ignore"), "html.parser")
    rows = []
    for tbl in soup.select("table"):
        trs = tbl.select("tr")
        if len(trs) < 2:
            continue
        hdr = [c.get_text(" ", strip=True) for c in trs[0].select("th,td")]
        if "選手" not in hdr or "記録" not in hdr:
            continue
        if has_heat and "組" not in hdr:
            continue
        idx_rk = hdr.index("順位") if "順位" in hdr else 0
        idx_ath = hdr.index("選手")
        idx_tm = hdr.index("記録")
        idx_ht = hdr.index("組") if "組" in hdr else None
        for tr in trs[1:]:
            tds = tr.select("td")
            if len(tds) <= max(idx_ath, idx_tm):
                continue
            tm_m = re.search(r"(?:\d:)?\d{1,2}:\d{2}(?:\.\d{1,2})?", tds[idx_tm].get_text(strip=True))
            if not tm_m:
                continue
            tm = tm_m.group(0)
            sch, nm, gr = parse_keni_athlete_cell(tds[idx_ath].get_text(" ", strip=True))
            if not sch or not nm:
                continue
            rk_m = re.findall(r"\d+", tds[idx_rk].get_text(strip=True))
            rk = int(rk_m[0]) if rk_m else None
            heat_str = tds[idx_ht].get_text(strip=True) if idx_ht is not None and idx_ht < len(tds) else ""
            ht_m = re.findall(r"\d+", heat_str)
            heat = int(ht_m[0]) if ht_m else 0
            is_ncg = "NCG" in heat_str.upper()
            rows.append((heat, is_ncg, sch, nm, tm, rk, gr))
        if rows:
            break  # Only take the first matching master table (avoid duplicate per-heat tables)
    return rows


def parse_keni_json(path: Path):
    """Parse embedded JSON data from keni-sports race pages."""
    soup = BeautifulSoup(path.read_text("utf-8", "ignore"), "html.parser")
    rows = []
    for sc in soup.select("script"):
        t = sc.get_text().strip()
        if not t.startswith("{") or '"r":[' not in t:
            continue
        try:
            obj = json.loads(t)
        except Exception:
            continue
        heats_map = obj.get("h") or {}
        for item in obj.get("r") or []:
            if len(item) < 9:
                continue
            nm, sch_raw, gr_s, _, tm, rk_s, _, h_key, ev_dist = item[:9]
            if ev_dist not in ("5000m", "10000m"):
                continue
            if not is_university_team(sch_raw):
                continue
            sch = norm_school(sch_raw)
            gr = int(gr_s) if str(gr_s).isdigit() else None
            rk = int(rk_s) if str(rk_s).isdigit() else None
            h_lbl = heats_map.get(h_key, h_key) or ""
            is_ncg = "NCG" in h_lbl.upper() or "ncg" in str(h_key).lower()
            hm = re.findall(r"(\d+)\s*組", h_lbl)
            if not hm:
                hm = re.findall(r"g(\d+)", str(h_key))
            heat = int(hm[0]) if hm else 0
            rows.append((ev_dist, is_ncg, heat, sch, nm, tm, rk, gr))
    return rows


def parse_hachioji_2025(path: Path):
    """Parse Hachioji Long Distance 2025 (7 heats of Men's 10000m, university runners)."""
    doc = pdf.open(path)
    rows = []
    for p_idx, page in enumerate(doc):
        words = page.get_text("words")
        txt = page.get_text()
        hm = re.search(r"(\d+)組", txt)
        heat = int(hm.group(1)) if hm else (p_idx + 1)
        for x, y, _, _, t, *_ in words:
            if not (310 <= x <= 355) or not re.fullmatch(r"\d\d:\d\d\.\d\d", t):
                continue
            def part(lo, hi, yy, eps=3.5):
                return "".join(s[4] for s in sorted(words) if lo <= s[0] < hi and abs(s[1] - yy) < eps)
            sch_raw = part(195, 315, y, 4.0)
            if not is_university_team(sch_raw):
                continue
            # Japanese name sits ~4-5pt above y; English name sits ~6pt below y
            name_ja = part(116, 196, y - 4.5, 4.0)
            if not name_ja or re.fullmatch(r"[A-Za-z0-9()., -]+", name_ja):
                name_ja = part(116, 196, y, 4.5)
            rk_s = part(50, 75, y, 4.0)
            rk = int(re.findall(r"\d+", rk_s)[0]) if re.findall(r"\d+", rk_s) else None
            sch = clean_uni_school(sch_raw)
            if name_ja and sch:
                rows.append((heat, sch, name_ja, t, rk, p_idx + 1))
    return rows


def parse_jpchamp_2026(path: Path):
    """Parse 2026 Japan Championships 10000m Men Final (university runners)."""
    doc = pdf.open(path)
    rows = []
    for p_idx, page in enumerate(doc):
        txt = page.get_text()
        if "Men's" not in txt or "10000" not in txt:
            continue
        words = page.get_text("words")
        for x, y, _, _, t, *_ in words:
            if not (210 <= x <= 265) or not re.fullmatch(r"\d\d:\d\d\.\d\d", t):
                continue
            def part(lo, hi, yy, eps=3.2):
                return "".join(s[4] for s in sorted(words) if lo <= s[0] < hi and abs(s[1] - yy) < eps)
            sch_raw = part(160, 218, y, 3.5)
            if not is_university_team(sch_raw):
                continue
            name_raw = part(98, 162, y, 3.5)
            rk_s = part(42, 62, y, 3.5)
            rk = int(re.findall(r"\d+", rk_s)[0]) if re.findall(r"\d+", rk_s) else None
            sch = clean_uni_school(sch_raw)
            if name_raw and sch:
                rows.append((0, sch, name_raw, t, rk, p_idx + 1))
    return rows


def parse_kanaguri_2026(path: Path):
    """Parse 2026 Kanaguri Memorial Men GP 5000m (4 heats) & 10000m Final (university runners)."""
    doc = pdf.open(path)
    rows = []
    cur_ev = None
    cur_heat = 0
    for p_idx, page in enumerate(doc):
        txt = page.get_text()
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
        head = lines[0] if lines else ""
        if "MEN" in head and ("５０００" in head or "5000" in head):
            cur_ev = "金栗纪念5000_26"
        elif "MEN" in head and ("１００００" in head or "10000" in head):
            cur_ev = "金栗纪念10000_26"
            cur_heat = 0
        elif "WOMEN" in head or "８００" in head or "１５００" in head or "3000" in head:
            cur_ev = None
            continue
        if not cur_ev:
            continue
        words = sorted(page.get_text("words"), key=lambda w: (round(w[1], 1), w[0]))
        # Track Heat markers by (is_right, y)
        heat_markers = []
        for i, w in enumerate(words):
            if w[4] == "Heat" and i + 1 < len(words) and words[i + 1][4].isdigit():
                heat_markers.append((w[0] > 290, w[1], int(words[i + 1][4])))
        for x, y, _, _, t, *_ in words:
            if not re.fullmatch(r"\d\d:\d\d\.\d\d", t):
                continue
            is_right = x > 300
            dx = 285.0 if is_right else 0.0
            if cur_ev == "金栗纪念5000_26":
                h_cands = [h for rflag, hy, h in heat_markers if rflag == is_right and hy < y]
                heat = h_cands[-1] if h_cands else (cur_heat or 1)
                cur_heat = heat
            else:
                heat = 0
            def part(lo, hi, yy, eps=3.8):
                return "".join(s[4] for s in words if (lo + dx) <= s[0] < (hi + dx) and abs(s[1] - yy) < eps)
            sch_raw = part(148, 244, y, 3.8)
            if not is_university_team(sch_raw):
                continue
            # Japanese name sits ~4pt below y (English is ~3pt above y)
            name_ja = part(90, 152, y + 4.0, 3.2)
            if not name_ja or re.fullmatch(r"[A-Za-z0-9()., -]+", name_ja):
                name_ja = part(90, 152, y - 3.0, 3.5)
            rk_s = part(42, 60, y, 3.8)
            rk = int(re.findall(r"\d+", rk_s)[0]) if re.findall(r"\d+", rk_s) else None
            sch = clean_uni_school(sch_raw)
            if name_ja and sch:
                rows.append((cur_ev, heat, sch, name_ja, t, rk, p_idx + 1))
    return rows


def parse_hokuren_2026(path: Path, station: str):
    """Parse Hokuren Distance Challenge 2026 station PDF (Men's 5000m/10000m university runners)."""
    doc = pdf.open(path)
    rows = []
    grp_map = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6}
    for p_idx, page in enumerate(doc):
        txt = page.get_text()
        if "男子" not in txt or ("5000" not in txt and "10000" not in txt):
            continue
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
        ev_line = next((ln for ln in lines if "男子" in ln and ("5000" in ln or "10000" in ln)), "")
        if not ev_line or "女子" in ev_line:
            continue
        dist_s = "10000" if "10000" in ev_line else "5000"
        gm = re.search(r"(?:5000|10000)m\s*([A-F])", ev_line)
        heat = grp_map.get(gm.group(1), 0) if gm else 0
        ev = f"Hokuren{station}{dist_s}_26"
        words = page.get_text("words")
        for x, y, _, _, t, *_ in words:
            if not (470 <= x <= 530):
                continue
            # Hokuren Shibetsu formats finish times with dots e.g. '13.28.09'
            t_norm = re.sub(r"^(\d\d)\.(\d\d)\.(\d\d)$", r"\1:\2.\3", t)
            if not re.fullmatch(r"\d\d:\d\d\.\d\d", t_norm):
                continue
            def part(lo, hi, yy, eps=3.0):
                return " ".join(s[4] for s in sorted(words) if lo <= s[0] < hi and abs(s[1] - yy) < eps)
            sch_raw = part(188, 267, y, 3.2)
            if not is_university_team(sch_raw):
                continue
            name_raw = part(96, 180, y, 3.2)
            rk_s = part(415, 448, y, 3.2)
            rk = int(re.findall(r"\d+", rk_s)[0]) if re.findall(r"\d+", rk_s) else None
            sch = clean_uni_school(sch_raw)
            if name_raw and sch:
                rows.append((ev, heat, sch, name_raw, t_norm, rk, p_idx + 1))
    return rows


def parse_kosa_2025(path: Path):
    """Parse 50th Kumamoto Kosa 10 Mile Road Race (2025-12-07, university runners)."""
    doc = pdf.open(path)
    rows = []
    for p_idx, page in enumerate(doc):
        words = page.get_text("words")
        for x, y, _, _, t, *_ in words:
            if not (495 <= x <= 550) or not re.fullmatch(r"\d:\d\d:\d\d", t):
                continue
            def part(lo, hi, yy, eps=3.0):
                return "".join(s[4] for s in sorted(words) if lo <= s[0] < hi and abs(s[1] - yy) < eps)
            sch_raw = part(360, 495, y, 3.2)
            if not is_university_team(sch_raw):
                continue
            name_raw = part(108, 358, y, 3.2)
            rk_s = part(20, 56, y, 3.2)
            rk = int(re.findall(r"\d+", rk_s)[0]) if re.findall(r"\d+", rk_s) else None
            sch = clean_uni_school(sch_raw)
            if name_raw and sch:
                rows.append((0, sch, name_raw, t, rk, p_idx + 1))
    return rows


def parse_juntendo_2026(path: Path):
    """Parse Juntendo Univ Track Meet (2026-04-19) Men's 5000m (p13-14) & 10000m (p15)."""
    doc = pdf.open(path)
    rows = []
    cur_ev = None
    left_heat, right_heat = 1, 2
    for p_idx in range(len(doc)):
        page = doc[p_idx]
        lines = [ln.strip() for ln in page.get_text().splitlines() if ln.strip()]
        title = lines[0] if lines else ""
        if title == "一般男子5000m":
            cur_ev = "顺天堂4月5000_26"
        elif title == "一般男子10000m":
            cur_ev = "顺天堂4月10000_26"
        else:
            continue
        words = page.get_text("words")
        # Detect heat headers
        for w in words:
            if re.fullmatch(r"\d+組", w[4]) and w[1] < 145:
                hn = int(re.findall(r"\d+", w[4])[0])
                if w[0] < 200:
                    left_heat = hn
                else:
                    right_heat = hn
        for x, y, _, _, t, *_ in words:
            if not re.fullmatch(r"\d\d:\d\d\.\d\d", t):
                continue
            is_right = x > 300
            if cur_ev == "顺天堂4月10000_26" and is_right:
                continue  # Right side on p15 is top-8 summary table
            dx = 258.7 if is_right else 0.0
            heat = right_heat if is_right else left_heat
            def part(lo, hi, yy, eps=2.8):
                return "".join(s[4] for s in sorted(words) if (lo + dx) <= s[0] < (hi + dx) and abs(s[1] - yy) < eps)
            sch_raw = part(160, 216, y, 2.8)
            if not is_university_team(sch_raw):
                continue
            name_raw = part(98, 161, y, 2.8)
            rk_s = part(42, 62, y, 2.8)
            rk = int(re.findall(r"\d+", rk_s)[0]) if re.findall(r"\d+", rk_s) else None
            sch = clean_uni_school(sch_raw)
            if name_raw and sch:
                rows.append((cur_ev, heat, sch, name_raw, t, rk, p_idx + 1))
    return rows


def parse_n25_full(path: Path):
    """Parse ALL Men's university results from 2025 Nittai (feasibility/raw/n1.pdf, p1-50)."""
    doc = pdf.open(path)
    rows = []
    left_heat, right_heat = 1, 2
    for p_idx in range(min(50, len(doc))):
        page = doc[p_idx]
        lines = [ln.strip() for ln in page.get_text().splitlines() if ln.strip()]
        title = lines[0] if lines else ""
        if "女子" in title:
            continue
        if title == "男子5000m":
            ev = "日体大5000"
        elif title == "NCG男子5000m":
            ev = "NCG5000"
            left_heat, right_heat = 1, 2
        elif title == "男子10000m":
            ev = "日体大10000"
        elif title == "NCG男子10000m":
            ev = "NCG10000"
            left_heat, right_heat = 1, 2
        else:
            continue
        words = page.get_text("words")
        for w in words:
            if re.fullmatch(r"\d+組", w[4]) and w[1] < 146:
                hn = int(re.findall(r"\d+", w[4])[0])
                if w[0] < 200:
                    left_heat = hn
                else:
                    right_heat = hn
        for x, y, _, _, t, *_ in words:
            if not re.fullmatch(r"\d\d:\d\d\.\d\d", t):
                continue
            is_right = x > 300
            dx = 259.0 if is_right else 0.0
            heat = right_heat if is_right else left_heat
            def part(lo, hi, yy, eps=2.8):
                return "".join(s[4] for s in sorted(words) if (lo + dx) <= s[0] < (hi + dx) and abs(s[1] - yy) < eps)
            sch_raw = part(162, 215, y, 2.8)
            if not is_university_team(sch_raw):
                continue
            name_raw = part(98, 162, y, 2.8)
            rk_s = part(42, 62, y, 2.8)
            rk = int(re.findall(r"\d+", rk_s)[0]) if re.findall(r"\d+", rk_s) else None
            gs = re.findall(r"\((\d)\)", unicodedata.normalize("NFKC", name_raw))
            grade = int(gs[-1]) if gs and gs[-1] in "1234" else None
            name_clean = name_raw.split("(")[0].split("（")[0]
            sch = clean_uni_school(sch_raw)
            if name_clean and len(name_clean) >= 2 and sch:
                rows.append((ev, heat, sch, name_clean, t, rk, grade, p_idx + 1))
    return rows


def parse_e26_entries(path: Path):
    """Parse 103rd Hakone team entries (20 schools x 16 = 320 athletes, 2026 PBs + grade + HS)."""
    out = {}
    doc = pdf.open(path)
    for page in list(doc)[:20]:
        c = chars_of(page)
        lines = page.get_text().splitlines()
        tm_line = lines[1] if len(lines) > 1 else ""
        sch = norm_school(tm_line.split(".")[-1])
        for i in range(16):
            y = 214 + 15.84 * i
            name = get_box(c, 58, 142, y, 5)
            grade_s = get_box(c, 356, 378, y, 5)
            hs = get_box(c, 575, 633, y, 5)
            p5 = get_box(c, 632, 694, y, 5)
            p10 = get_box(c, 694, 756, y, 5)
            ph = get_box(c, 756, 825, y, 5)
            if not name or grade_s not in ("1", "2", "3", "4"):
                continue
            cn = canon_name(sch, name)
            k = f"{sch}·{cn}"
            def clean_pb(v):
                return v if re.fullmatch(r"\d{1,2}:\d{2}[.:]\d{2}", v) else ""
            out[k] = {
                "school": sch,
                "name": cn,
                "grade": int(grade_s),
                "hs": hs,
                "pb": [clean_pb(p5), clean_pb(p10), clean_pb(ph)],
            }
    return out


def main():
    # Master structures
    athletes = {}  # id -> dict
    units = {}     # unit_id -> dict
    app_map = {}   # (athlete_id, unit_id) -> dict (automatic deduplication!)

    def ensure_athlete(sch, raw_name, grade=None, pb=None, h102_leg=None, hs=None, year_hint=2025):
        cn = canon_name(sch, raw_name)
        if not sch or not cn or len(cn) < 2:
            return None
        aid = f"{sch}·{cn}"
        if aid not in athletes:
            sc = SCHOOL_COLORS.get(sch)
            if not sc:
                col = FALLBACK_PALETTE[abs(hash(sch)) % len(FALLBACK_PALETTE)]
                sc = {"primary": col, "accent": col, "short": sch[:2], "zh": sch.translate(JA_TO_ZH)}
            zh_name = cn.translate(JA_TO_ZH)
            alias_extra = FOREIGN_ZH_ALIASES.get(cn, "")
            athletes[aid] = {
                "id": aid,
                "name_ja": cn,
                "name_zh": zh_name,
                "alias": alias_extra,
                "school": sch,
                "school_zh": sc["zh"],
                "school_short": sc["short"],
                "color": sc["primary"],
                "accent": sc["accent"],
                "grade": grade or 0,
                "grade_year": year_hint if grade else 0,
                "h102_leg": h102_leg or 0,
                "hs": hs or "",
                "pb": {"m5000": "", "m10000": "", "half": ""},
                "portrait_candidates": [f"portraits/{cn}.png"] + ([f"portraits/{zh_name}.png"] if zh_name != cn else []),
            }
        ath = athletes[aid]
        if grade and year_hint >= ath["grade_year"]:
            ath["grade"] = grade
            ath["grade_year"] = year_hint
        if h102_leg:
            ath["h102_leg"] = h102_leg
        if hs and not ath["hs"]:
            ath["hs"] = hs
        if pb:
            for k_pb, val in zip(("m5000", "m10000", "half"), pb):
                if val:
                    old = ath["pb"][k_pb]
                    if not old or (parse_sec(val) and parse_sec(old) and parse_sec(val) < parse_sec(old)):
                        ath["pb"][k_pb] = val
        return aid

    def add_record(ev, leg, date, sch, raw_name, time_str, src_url, rank=None, splits=None, grade=None, year_hint=2025):
        t_clean = fmt_clean_time(time_str)
        t_sec = parse_sec(t_clean)
        if not t_sec or t_sec <= 0:
            return
        aid = ensure_athlete(sch, raw_name, grade=grade, year_hint=year_hint)
        if not aid:
            return
        uid = f"{ev}__{leg}"
        if uid not in units:
            meta = event_metadata(ev, leg, date)
            units[uid] = {"id": uid, "event": ev, "leg": leg, **meta, "field_size": 0, "source_url": src_url}
        key = (aid, uid)
        if key not in app_map:
            rec = {"athlete_id": aid, "unit_id": uid, "time_str": t_clean, "time_sec": t_sec, "source_url": src_url}
            if rank:
                rec["rank"] = rank
            if splits:
                rec["splits"] = splits
            app_map[key] = rec
        else:
            if rank and "rank" not in app_map[key]:
                app_map[key]["rank"] = rank
            if splits and "splits" not in app_map[key]:
                app_map[key]["splits"] = splits

    # 1. Load extended.json (200 Hakone 102 runners: PBs, grades, Nittai25, Waseda, HS24)
    ext = json.loads((FEAS_DIR / "extended.json").read_text("utf-8"))
    src_map = ext["src"]
    dates_map = ext["dates"]
    def res_url(k):
        if k in src_map: return src_map[k]
        if "#" in k and k.split("#", 1)[0] in src_map:
            return src_map[k.split("#", 1)[0]] + "#" + k.split("#", 1)[1]
        return ""

    # 1b. Also load 102nd Hakone full team entries (entry.pdf: 320 athletes with exact 2025年度 grades, PBs, HS)
    if (OLD_RAW / "entry.pdf").exists():
        for info in parse_e26_entries(OLD_RAW / "entry.pdf").values():
            ensure_athlete(info["school"], info["name"], grade=info["grade"], pb=info["pb"], hs=info["hs"], year_hint=2025)

    for p in ext["players"]:
        sch = norm_school(p["s"])
        ensure_athlete(sch, p["n"], grade=p["g"], pb=p["pb"], h102_leg=p["l"], hs=p.get("high", ""), year_hint=2025)
        for ev, leg, tm, sk, _ in p["h"]:
            ev_n = "高中驿传24" if ev == "高中驿传" else ev
            add_record(ev_n, leg, dates_map.get(ev, "2025-01-01"), sch, p["n"], tm, res_url(sk), year_hint=2025)
        if p.get("f"):
            fev, fleg, ftm, fsk = p["f"]
            add_record(fev, fleg, "2026-01-02", sch, p["n"], ftm, res_url(fsk), year_hint=2025)

    # 2. Load ALL 1,820 rows from 个人完赛成绩.csv (992 athletes across 13 2024-2026.01 events!)
    csv_dates = {
        "出云24": "2024-10-14", "全日本24": "2024-11-03", "箱根101": "2025-01-02",
        "学生半马25": "2025-02-02", "学生个人5000": "2025-04-27",
        "关东一部10000": "2025-05-08", "关东二部10000": "2025-05-08",
        "关东一部5000": "2025-05-11", "关东二部5000": "2025-05-11",
        "出云25": "2025-10-13", "预选25": "2025-10-18", "全日本25": "2025-11-02", "箱根102": "2026-01-02",
    }
    with open(FEAS_DIR / "个人完赛成绩.csv", "r", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            ev = r["赛事"]
            leg = int(r["区间（0为个人赛）"])
            sch = norm_school(r["学校"])
            add_record(ev, leg, csv_dates.get(ev, "2025-01-01"), sch, r["选手"], r["成绩"], r["来源"], year_hint=2025)

    # 3. Load 103rd Hakone entries (e26.pdf: 320 athletes with 2026 PBs, grades, HS!)
    e26 = parse_e26_entries(OLD_RAW / "e26.pdf")
    for info in e26.values():
        ensure_athlete(info["school"], info["name"], grade=info["grade"], pb=info["pb"], hs=info["hs"], year_hint=2026)

    # 4. Load 2026 Three Major Ekidens (iz26.pdf & jp26.pdf)
    for leg, sch, nm, tm, rk, sp in parse_relay_pdf(OLD_RAW / "iz26.pdf", 0, 201.1, 38.147, 271, 81.06, 137, 228, 22, 6):
        add_record("出云26", leg, "2026-10-12", sch, nm, tm, "https://www.iuau.jp/ev2026/msenbatu/38izumo_result.pdf", year_hint=2026)
    for leg, sch, nm, tm, rk, sp in parse_relay_pdf(OLD_RAW / "jp26.pdf", 1, 132, 28.44, 194, 57.02, 101, 155, 27, 8):
        add_record("全日本26", leg, "2026-11-01", sch, nm, tm, "https://www.iuau.jp/ev2026/58meki/58meki_result.pdf", year_hint=2026)

    # 5. Load 2025 National High School Ekiden (hs26) linked to 2026 freshmen in e26
    hs26_rows = BeautifulSoup((OLD_RAW / "hs26").read_bytes(), "html.parser").select("tr")[6:]
    for i in range(0, len(hs26_rows), 3):
        a_tds = [norm(q.text) for q in hs26_rows[i].select("td")]
        t_tds = [q.get_text(strip=True) for q in hs26_rows[i + 2].select("td")]
        if len(t_tds) != 7:
            continue
        hs_team = a_tds[1].split("(")[0]
        for j, (nm, tm_raw) in enumerate(zip(a_tds[3:10], t_tds), 1):
            m_tm = re.findall(r"\d+", tm_raw)
            if len(m_tm) < 2:
                continue
            tm = f"{int(m_tm[0]):02d}:{int(m_tm[1]):02d}"
            for k, info in e26.items():
                if info["grade"] == 1 and canon_name("", nm) == info["name"]:
                    hs_norm = {"市立船橋": "市船橋", "福岡一": "福岡第一", "私立愛知": "愛知"}.get(info["hs"], info["hs"].replace("工業", "工"))
                    if hs_norm == hs_team:
                        add_record("高中驿传25", j, "2025-12-21", info["school"], info["name"], tm, "https://koukouekiden-record.mainichi.jp/record/archive/m_76/all_record.html", year_hint=2026)

    # 6. Load 2026 Official Road / Half Marathons (with 5km splits!)
    for leg, sch, nm, tm, rk, sp in parse_half26(RAW26 / "half26.pdf"):
        add_record("学生半马26", 0, "2026-02-01", sch, nm, tm, "https://www.iuau.jp/ev2025/29mhalf/29mhalf_result.pdf", rank=rk, splits=sp, year_hint=2026)
    for leg, sch, nm, tm, rk, sp, gr in parse_q26(RAW26 / "q26.pdf"):
        add_record("预选26", 0, "2026-10-17", sch, nm, tm, "https://www.kgrr.org/files/competition/147/40/103yose_kozin.PDF", rank=rk, splits=sp, grade=gr, year_hint=2026)
    for leg, sch, nm, tm, rk, sp in parse_ageo26(RAW26 / "ageo26.pdf"):
        add_record("上尾半马26", 0, "2026-11-15", sch, nm, tm, "https://ageocity-marathon.com/result/img/2026/1_h_m_daigaku.pdf", rank=rk, splits=sp, year_hint=2026)

    # 7. Load 2026 Kanto IC 105th, All-Japan Kanto Qualifier, Japan IC 95th
    html_specs = [
        ("gic26_1_5000.html", "关东一部5000_26", 0, "2026-05-24", "https://www.kgrr.org/event/event/2026/kan-currywithgyoza/rel029.html"),
        ("gic26_1_10000.html", "关东一部10000_26", 0, "2026-05-21", "https://www.kgrr.org/event/event/2026/kan-currywithgyoza/rel030.html"),
        ("gic26_1_half.html", "关东一部半马26", 0, "2026-04-05", "https://www.kgrr.org/event/event/2026/kan-currywithgyoza/rel224.html"),
        ("gic26_2_5000.html", "关东二部5000_26", 0, "2026-05-24", "https://www.kgrr.org/event/event/2026/kan-currywithgyoza/rel147.html"),
        ("gic26_2_10000.html", "关东二部10000_26", 0, "2026-05-21", "https://www.kgrr.org/event/event/2026/kan-currywithgyoza/rel086.html"),
        ("gic26_2_half.html", "关东二部半马26", 0, "2026-04-05", "https://www.kgrr.org/event/event/2026/kan-currywithgyoza/rel248.html"),
        ("gsel26_1.html", "全日本选考26", 1, "2026-05-04", "https://www.kgrr.org/event/event/2026/osejinukideisejihe/rel001.html"),
        ("gsel26_2.html", "全日本选考26", 2, "2026-05-04", "https://www.kgrr.org/event/event/2026/osejinukideisejihe/rel002.html"),
        ("gsel26_3.html", "全日本选考26", 3, "2026-05-04", "https://www.kgrr.org/event/event/2026/osejinukideisejihe/rel003.html"),
        ("gsel26_4.html", "全日本选考26", 4, "2026-05-04", "https://www.kgrr.org/event/event/2026/osejinukideisejihe/rel004.html"),
        ("ic26_5000.html", "日本校际5000_26", 0, "2026-09-06", "https://www.iuau.jp/ev2026/95ic/res/rel032.html"),
        ("ic26_10000.html", "日本校际10000_26", 0, "2026-04-24", "https://www.iuau.jp/ev2026/26kosen/res/rel115.html"),
    ]
    for fn, ev, leg, dt, u in html_specs:
        for _, sch, nm, tm, rk, _, gr in parse_html_table(RAW26 / fn):
            add_record(ev, leg, dt, sch, nm, tm, u, rank=rk, grade=gr, year_hint=2026)

    # 8. Load 2026 Nittai 334th (Nov 28-29, 2026)
    for ev, heat, sch, nm, tm, rk, gr, pno in parse_n26(RAW26 / "n26.pdf"):
        dt = "2026-11-28" if "10000" in ev else "2026-11-29"
        add_record(ev, heat, dt, sch, nm, tm, f"http://ld.nssu-athletic.com/uploads/2026/2026-11-28_result.pdf#page={pno}", rank=rk, grade=gr, year_hint=2026)

    # 9. Load FULL 2025 Nittai 326th (Nov 29-30, 2025) from feasibility/raw/n1.pdf (read-only)
    if (OLD_RAW / "n1.pdf").exists():
        for ev, heat, sch, nm, tm, rk, gr, pno in parse_n25_full(OLD_RAW / "n1.pdf"):
            dt = "2025-11-29" if "10000" in ev else "2025-11-30"
            add_record(ev, heat, dt, sch, nm, tm, f"http://ld.nssu-athletic.com/uploads/2025/2025-11-29_result.pdf#page={pno}", rank=rk, grade=gr, year_hint=2025)

    # 10. Load Major Record Meets, MARCH Matchups, Hachioji, Hokuren, Road & Regional Meets (raw_meets/)
    if RAW_MEETS.exists():
        # 10a. MARCH 2025 & MARCH 2026 (10000m, Heats 1-4)
        if (RAW_MEETS / "march_2025.html").exists():
            for heat, sch, nm, tm, rk, gr in parse_march_2025(RAW_MEETS / "march_2025.html"):
                add_record("MARCH25", heat, "2025-11-22", sch, nm, tm, "https://blog.neet-shikakugets.com/march-daigaku-taiko-2025", rank=rk, grade=gr, year_hint=2025)
        if (RAW_MEETS / "march_2026.html").exists():
            for heat, _, sch, nm, tm, rk, gr in parse_keni_tables(RAW_MEETS / "march_2026.html", has_heat=True):
                add_record("MARCH26", heat, "2026-11-22", sch, nm, tm, "https://ekiden-kiroku.keni-sports.com/races/march-2026/", rank=rk, grade=gr, year_hint=2026)

        # 10b. Setagaya 246 Half 2026 & Miyako Salmon Half 2026
        if (RAW_MEETS / "setagaya_2026.html").exists():
            for _, _, sch, nm, tm, rk, gr in parse_keni_tables(RAW_MEETS / "setagaya_2026.html", has_heat=False):
                add_record("世田谷246半马26", 0, "2026-11-08", sch, nm, tm, "https://ekiden-kiroku.keni-sports.com/races/setagaya-2026/", rank=rk, grade=gr, year_hint=2026)
        if (RAW_MEETS / "miyako_2026.html").exists():
            for _, _, sch, nm, tm, rk, gr in parse_keni_tables(RAW_MEETS / "miyako_2026.html", has_heat=False):
                add_record("宫古半马26", 0, "2026-11-08", sch, nm, tm, "https://ekiden-kiroku.keni-sports.com/races/miyako-2026/", rank=rk, grade=gr, year_hint=2026)

        # 10c. Hachioji Long Distance 2025 (10000m, 7 heats)
        if (RAW_MEETS / "hachioji_2025.pdf").exists():
            for heat, sch, nm, tm, rk, pno in parse_hachioji_2025(RAW_MEETS / "hachioji_2025.pdf"):
                add_record("八王子10000_25", heat, "2025-11-22", sch, nm, tm, f"https://www.hachioji-10000.com/wp-content/uploads/2025/11/2025hachioji-results.pdf#page={pno}", rank=rk, year_hint=2025)

        # 10d. Japan Championships 2026 10000m & Kanaguri Memorial 2026 & Kumamoto Kosa 10 Mile 2025
        if (RAW_MEETS / "jpchamp_2026_10000.pdf").exists():
            for heat, sch, nm, tm, rk, pno in parse_jpchamp_2026(RAW_MEETS / "jpchamp_2026_10000.pdf"):
                add_record("日本锦标赛10000_26", heat, "2026-12-05", sch, nm, tm, f"https://www.jaaf.or.jp/files/competition/document/2031-7.pdf#page={pno}", rank=rk, year_hint=2026)
        if (RAW_MEETS / "kanaguri_2026.pdf").exists():
            for ev, heat, sch, nm, tm, rk, pno in parse_kanaguri_2026(RAW_MEETS / "kanaguri_2026.pdf"):
                add_record(ev, heat, "2026-04-11", sch, nm, tm, f"https://www.jaaf.or.jp/files/competition/document/2034-7.pdf#page={pno}", rank=rk, year_hint=2026)
        if (RAW_MEETS / "kosa_2025.pdf").exists():
            for _, sch, nm, tm, rk, pno in parse_kosa_2025(RAW_MEETS / "kosa_2025.pdf"):
                add_record("甲佐十英里25", 0, "2025-12-07", sch, nm, tm, f"https://www.town.kosa.lg.jp/dl?q=265066_filelib_082b87369ba74d0d5b20c4eb7bf934b5.pdf#page={pno}", rank=rk, year_hint=2025)

        # 10e. Hokuren Distance Challenge 2026 (all 5 Hokkaido stations!)
        hokuren_specs = [
            ("hokuren_chitose_2026.pdf", "千岁", "2026-07-04", "https://cms.jaaf.or.jp/files/upload/202607/chitoseResult.pdf"),
            ("hokuren_abashiri_2026.pdf", "网走", "2026-07-08", "https://cms.jaaf.or.jp/files/upload/202607/abashiriResult.pdf"),
            ("hokuren_kitami_2026.pdf", "北见", "2026-07-11", "https://www.jaaf.or.jp/files/upload/202607/kitamiResult.pdf"),
            ("hokuren_fukagawa_2026.pdf", "深川", "2026-07-15", "https://www.jaaf.or.jp/files/upload/202607/fukagawaResult.pdf"),
            ("hokuren_shibetsu_2026.pdf", "士别", "2026-07-18", "https://www.jaaf.or.jp/files/upload/202607/shibetsuResult.pdf"),
        ]
        for fn, st, dt, u in hokuren_specs:
            if (RAW_MEETS / fn).exists():
                for ev, heat, sch, nm, tm, rk, pno in parse_hokuren_2026(RAW_MEETS / fn, st):
                    add_record(ev, heat, dt, sch, nm, tm, f"{u}#page={pno}", rank=rk, year_hint=2026)

        # 10f. Juntendo 2026-04-19 PDF
        if (RAW_MEETS / "juntendo_20260419.pdf").exists():
            for ev, heat, sch, nm, tm, rk, pno in parse_juntendo_2026(RAW_MEETS / "juntendo_20260419.pdf"):
                add_record(ev, heat, "2026-04-19", sch, nm, tm, f"https://iiwanet.jp/j_trackfield/wp-content/uploads/3b0d8f5c3c06b02a1c2a6474e660321f.pdf#page={pno}", rank=rk, year_hint=2026)

        # 10g. University Record Meets & Kanto Open via keni-sports embedded JSON
        # Note: Japanese academic year runs Apr 1 - Mar 31, so 2026-03-17 (spring_2026) is academic year 2025!
        keni_json_specs = [
            ("nittai333_2026.html", "日体大333_", "2026-11-07", 2026, "https://ekiden-kiroku.keni-sports.com/races/nittai333-2026/"),
            ("tokai253_2026.html", "东海大253", "2026-11-15", 2026, "https://ekiden-kiroku.keni-sports.com/races/tokai253-2026/"),
            ("tokai254_2026.html", "东海大254", "2026-11-29", 2026, "https://ekiden-kiroku.keni-sports.com/races/tokai254-2026/"),
            ("kokushikan1_2026.html", "国士馆11月", "2026-11-22", 2026, "https://ekiden-kiroku.keni-sports.com/races/kokushikan1-2026/"),
            ("kokushikan1212_2026.html", "国士馆12月", "2026-12-12", 2026, "https://ekiden-kiroku.keni-sports.com/races/kokushikan1212-2026/"),
            ("heisei135_2026.html", "平成国际135", "2026-11-23", 2026, "https://ekiden-kiroku.keni-sports.com/races/heisei135-2026/"),
            ("abashiri_2025.html", "网走夏季", "2025-07-20", 2025, "https://ekiden-kiroku.keni-sports.com/races/abashiri-2025/"),
            ("spring_2026.html", "关东春季", "2026-03-17", 2025, "https://ekiden-kiroku.keni-sports.com/races/spring-2026/"),
            ("shinjin_2025.html", "关东新人", "2025-09-26", 2025, "https://ekiden-kiroku.keni-sports.com/races/shinjin-2025/"),
        ]
        for fn, prefix, dt, yr, u in keni_json_specs:
            if not (RAW_MEETS / fn).exists():
                continue
            yr_s = str(yr)[2:]
            for ev_dist, is_ncg, heat, sch, nm, tm, rk, gr in parse_keni_json(RAW_MEETS / fn):
                d_num = "10000" if ev_dist == "10000m" else "5000"
                ncg_tag = "NCG" if (is_ncg and prefix == "日体大333_") else ""
                ev = f"{prefix}{ncg_tag}{d_num}_{yr_s}"
                add_record(ev, heat, dt, sch, nm, tm, u, rank=rk, grade=gr, year_hint=yr)

        # 10h. Official HTML tables: 2025 All-Japan Kanto Qualifier (1-4組), 2025 Japan IC (5000/10000),
        #      2026 Kanto Abashiri (5000 + 10000 1-5組), 2026 Kanto Rookies 5000, Kansai IC & Kansai Qualifier
        extra_html_specs = [
            ("senko25_1.html", "全日本选考25", 1, "2025-05-24", 2025, "https://www.kgrr.org/event/event/2025/LetsGo57Zennichi/rel001.html"),
            ("senko25_2.html", "全日本选考25", 2, "2025-05-24", 2025, "https://www.kgrr.org/event/event/2025/LetsGo57Zennichi/rel002.html"),
            ("senko25_3.html", "全日本选考25", 3, "2025-05-24", 2025, "https://www.kgrr.org/event/event/2025/LetsGo57Zennichi/rel003.html"),
            ("senko25_4.html", "全日本选考25", 4, "2025-05-24", 2025, "https://www.kgrr.org/event/event/2025/LetsGo57Zennichi/rel004.html"),
            ("ic25_5000.html", "日本校际5000_25", 0, "2025-06-07", 2025, "https://iuau.jp/ev2025/94ic/res/rel032.html"),
            ("ic25_10000.html", "日本校际10000_25", 0, "2025-06-05", 2025, "https://iuau.jp/ev2025/94ic/res/rel033.html"),
            ("kgrr_abashiri_2026_rel1.html", "网走夏季5000_26", 0, "2026-07-12", 2026, "https://www.kgrr.org/event/event/2026/abashiri/rel001.html"),
            ("kgrr_abashiri_2026_rel2.html", "网走夏季10000_26", 1, "2026-07-12", 2026, "https://www.kgrr.org/event/event/2026/abashiri/rel002.html"),
            ("kgrr_abashiri_2026_rel3.html", "网走夏季10000_26", 2, "2026-07-12", 2026, "https://www.kgrr.org/event/event/2026/abashiri/rel003.html"),
            ("kgrr_abashiri_2026_rel4.html", "网走夏季10000_26", 3, "2026-07-12", 2026, "https://www.kgrr.org/event/event/2026/abashiri/rel004.html"),
            ("kgrr_abashiri_2026_rel5.html", "网走夏季10000_26", 4, "2026-07-12", 2026, "https://www.kgrr.org/event/event/2026/abashiri/rel005.html"),
            ("kgrr_abashiri_2026_rel6.html", "网走夏季10000_26", 5, "2026-07-12", 2026, "https://www.kgrr.org/event/event/2026/abashiri/rel006.html"),
            ("kgrr_rookie_2026_5000.html", "关东新人5000_26", 0, "2026-09-25", 2026, "https://www.kgrr.org/event/event/2026/37Departure_beyond/rel054.html"),
            ("kansai_ic_5000.html", "关西校际一部5000_26", 0, "2026-05-17", 2026, "https://gold.jaic.org/icaak/record/2026/5_KSIC/rel003.html"),
            ("kansai_ic_10000.html", "关西校际一部10000_26", 0, "2026-05-14", 2026, "https://gold.jaic.org/icaak/record/2026/5_KSIC/rel004.html"),
            ("kansai_ic_half.html", "关西校际二部10000_26", 0, "2026-05-14", 2026, "https://gold.jaic.org/icaak/record/2026/5_KSIC/rel019.html"),
            ("kansai_ise_1.html", "关西选考26", 1, "2026-06-13", 2026, "https://gold.jaic.org/jaic/icaak/record/2026/6_ISE/rel005.html"),
            ("kansai_ise_2.html", "关西选考26", 2, "2026-06-13", 2026, "https://gold.jaic.org/jaic/icaak/record/2026/6_ISE/rel006.html"),
            ("kansai_ise_3.html", "关西选考26", 3, "2026-06-13", 2026, "https://gold.jaic.org/jaic/icaak/record/2026/6_ISE/rel007.html"),
            ("kansai_ise_4.html", "关西选考26", 4, "2026-06-13", 2026, "https://gold.jaic.org/jaic/icaak/record/2026/6_ISE/rel008.html"),
        ]
        for fn, ev, leg, dt, yr, u in extra_html_specs:
            if not (RAW_MEETS / fn).exists():
                continue
            for _, sch, nm, tm, rk, _, gr in parse_html_table(RAW_MEETS / fn):
                add_record(ev, leg, dt, sch, nm, tm, u, rank=rk, grade=gr, year_hint=yr)

    # Attach curated 2025 splits & relay baton gap from 档案与交手记录样例.md
    for aid, sp in [
        ("日本体育·田島駿介", ["14:58", "29:42", "44:27", "59:12", "1:02:15"]),
        ("東海·花岡寿哉", ["14:58", "29:42", "44:27", "59:05", "1:02:10"]),
    ]:
        if (aid, "预选25__0") in app_map:
            app_map[(aid, "预选25__0")]["splits"] = sp

    # Compute ranks & field sizes across every race unit
    by_unit = defaultdict(list)
    for rec in app_map.values():
        by_unit[rec["unit_id"]].append(rec)
    for uid, lst in by_unit.items():
        lst.sort(key=lambda x: x["time_sec"])
        units[uid]["field_size"] = max(len(lst), max((x.get("rank") or 0) for x in lst))
        prev_t, crk = None, 0
        for idx, x in enumerate(lst, 1):
            if prev_t is None or x["time_sec"] > prev_t:
                crk = idx
                prev_t = x["time_sec"]
            x["sample_rank"] = crk
            if "rank" not in x:
                x["rank"] = crk

    # Also update athlete PB from verified appearances if faster or missing
    for rec in app_map.values():
        u = units[rec["unit_id"]]
        ath = athletes[rec["athlete_id"]]
        pb_key = "m5000" if (u["category"] == "track" and u["distance_km"] == 5.0) else (
            "m10000" if (u["category"] == "track" and u["distance_km"] == 10.0) else (
                "half" if u["category"] == "road_half" else None
            )
        )
        if pb_key:
            cur = ath["pb"][pb_key]
            if not cur or (parse_sec(cur) and rec["time_sec"] < parse_sec(cur)):
                ath["pb"][pb_key] = rec["time_str"]

    # Normalize every athlete's grade & graduation status to CURRENT_AY = 2026 (2026-04-01 ~ 2027-03-31)
    CURRENT_AY = 2026
    last_race_by_aid = {}
    for rec in app_map.values():
        d = units[rec["unit_id"]]["date"]
        aid = rec["athlete_id"]
        if aid not in last_race_by_aid or d > last_race_by_aid[aid]:
            last_race_by_aid[aid] = d

    # Verified March 2025 graduates (2024年度 4年生 from 101st Hakone who didn't have a grade column in 个人完赛成绩.csv)
    KNOWN_GRAD_2025 = {
        "青山学院·太田蒼生", "青山学院·鶴川正也", "青山学院·若林宏樹", "青山学院·野村昭夢", "青山学院·白石光星", "青山学院·田中悠登",
        "駒澤·篠原倖太朗", "駒澤·吉本真啓", "早稲田·伊藤大志", "早稲田·石塚陽士", "早稲田·菅野雄太",
        "国学院·平林清澄", "国学院·山本歩夢", "創価·吉田響", "東洋·梅崎蓮", "東洋·石田洸介", "東洋·小林亮太",
        "中央·阿部陽樹", "中央·園木大斗", "城西·久保出雄太", "城西·平林樹", "順天堂·浅井皓貴",
    }

    cn_grade = {1: "大一", 2: "大二", 3: "大三", 4: "大四"}
    for aid, ath in athletes.items():
        last_dt = last_race_by_aid.get(aid, "")
        g = ath["grade"]
        gy = ath["grade_year"]
        if g and gy:
            proj = g + (CURRENT_AY - gy)
            if proj <= 4:
                ath["grade"] = proj
                ath["grade_year"] = CURRENT_AY
                ath["graduated"] = False
                ath["grade_label"] = cn_grade.get(proj, f"大{proj}")
            else:
                if last_dt >= "2026-04-01":
                    ath["grade"] = proj
                    ath["grade_year"] = CURRENT_AY
                    ath["graduated"] = False
                    ath["grade_label"] = "院生/5年"
                else:
                    grad_yr = gy + (5 - g)
                    ath["grade"] = 0
                    ath["grade_year"] = CURRENT_AY
                    ath["graduated"] = True
                    ath["grad_year"] = grad_yr
                    ath["grade_label"] = f"{str(grad_yr)[2:]}卒"
        elif aid in KNOWN_GRAD_2025 and last_dt < "2025-04-01":
            ath["grade"] = 0
            ath["graduated"] = True
            ath["grad_year"] = 2025
            ath["grade_label"] = "25卒"
        else:
            ath["graduated"] = False
            ath["grade_label"] = ""

    # Auto-discover verified real cutout portraits & uniform bust cutouts in prototype/portraits/
    portraits_dir = OUT_PATH.parent / "portraits"
    avail_full = {p.stem: f"portraits/{p.name}" for p in portraits_dir.glob("*.png") if not p.stem.endswith("_bust")} if portraits_dir.exists() else {}
    avail_bust = {p.stem[:-5]: f"portraits/{p.name}" for p in portraits_dir.glob("*_bust.png")} if portraits_dir.exists() else {}
    portrait_hits = 0
    for ath in athletes.values():
        p_full = avail_full.get(ath["name_ja"]) or avail_full.get(ath["name_zh"])
        p_bust = avail_bust.get(ath["name_ja"]) or avail_bust.get(ath["name_zh"])
        if p_full:
            ath["portrait"] = p_full
            portrait_hits += 1
        if p_bust:
            ath["portrait_bust"] = p_bust

    # Prune athletes with 0 appearances (e.g. non-racing entries) ONLY if they have no PB; keep all e26 entries + all raced athletes
    used_aids = {r["athlete_id"] for r in app_map.values()}
    final_athletes = [a for aid, a in athletes.items() if aid in used_aids or any(a["pb"].values())]
    final_athletes.sort(key=lambda a: (0 if a.get("portrait") else 1, -sum(1 for r in app_map.values() if r["athlete_id"] == a["id"]), a["school"], a["name_ja"]))
    final_units = sorted(units.values(), key=lambda u: (u["date"], u["event"], u["leg"]), reverse=True)
    final_apps = list(app_map.values())

    latest_date = max(u["date"] for u in final_units)

    payload = {
        "meta": {
            "title": "日本学生中长跑选手比较系统",
            "pre_obs_date": "2026-01-01",
            "post_obs_date": latest_date,
            "athlete_count": len(final_athletes),
            "unit_count": len(final_units),
            "appearance_count": len(final_apps),
        },
        "athletes": final_athletes,
        "units": final_units,
        "appearances": final_apps,
        "relay_pairs": {
            "全日本25__3__日本体育·田島駿介__東海·花岡寿哉": {
                "leader_at_start": "日本体育·田島駿介",
                "start_gap_sec": 32,
                "net_diff_sec": 17,
                "end_gap_sec": 49,
                "note": "日体大接棒时领先 32 秒，田岛个人净快 17 秒，交棒时拉开至 49 秒",
                "source_url": "https://www.iuau.jp/ev2025/57meki/57meki_result.pdf#page=2",
            }
        },
    }

    js_text = "window.EKIDEN_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    OUT_PATH.write_text(js_text, encoding="utf-8")

    # Audit summary
    ev_cnt = Counter(units[r["unit_id"]]["event"] for r in final_apps)
    print(f"=== EXPANDED DATA.JS BUILT ({OUT_PATH.stat().st_size:,} bytes) ===")
    print(f"Latest Date: {latest_date} | Athletes: {len(final_athletes)} | Race Units: {len(final_units)} | Appearances: {len(final_apps)}")
    print("Events ingested:")
    for ev, cnt in ev_cnt.most_common():
        print(f"  {ev:18s}: {cnt:4d} appearances")
    print("\nSpot-check star athletes:")
    for key in ["早稲田·工藤慎作", "東京農業·前田和摩", "青山学院·黒田朝日", "早稲田·鈴木琉胤", "中央·岡田開成", "順天堂·吉岡大翔", "早稲田·山口竣平", "日本体育·田島駿介"]:
        if key in athletes:
            a = athletes[key]
            his = sorted([f"{units[r['unit_id']]['short']}({r['time_str']})" for r in final_apps if r["athlete_id"] == key])
            print(f"  {key:16s} | G{a['grade']} | PB={a['pb']} | {len(his)} races: {', '.join(his[:8])}")
        else:
            print(f"  {key:16s} | NOT FOUND")


if __name__ == "__main__":
    main()
