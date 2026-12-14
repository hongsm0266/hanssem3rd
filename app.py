import streamlit as st
import pandas as pd
from datetime import date
import re
import os
import json
import time
import gspread
from google.oauth2.service_account import Credentials
import io
import urllib.request
import urllib.parse
import base64

# 1. 화면 기본 설정
st.set_page_config(page_title="충청호남팀 견적 관리 및 TM 진도", layout="wide")

# --- 구글 시트 연동 설정 ---
SHEET_NAME = "견적관리대장로우"
IMGBB_API_KEY = "1cecb3f4e313203e40d78882356ef1ca"


def _load_service_account_dict():
    if "gcp_service_account" in st.secrets:
        sa_raw = dict(st.secrets["gcp_service_account"])
        if "private_key" in sa_raw and isinstance(sa_raw["private_key"], str):
            sa_raw["private_key"] = sa_raw["private_key"].replace("\\n", "\n")
        return sa_raw
    if "gcp" in st.secrets:
        gcp_sec = st.secrets["gcp"]
        if "key" in gcp_sec:
            raw_k = gcp_sec["key"]
            creds_dict = dict(raw_k) if isinstance(raw_k, dict) else json.loads(raw_k)
            if "private_key" in creds_dict and isinstance(creds_dict["private_key"], str):
                creds_dict["private_key"] = creds_dict["private_key"].replace("\\n", "\n")
            return creds_dict
    raise KeyError("st.secrets에 'gcp_service_account' 또는 'gcp' 설정이 없습니다.")


@st.cache_resource
def init_connection():
    try:
        creds_dict = _load_service_account_dict()
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive"
        ]
        creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
        client = gspread.authorize(creds)
        return client
    except Exception as e:
        st.error("구글 API 키(Secrets) 설정이 안 되어 있거나 오류가 발생했습니다. 세팅을 확인해주세요.")
        return None


client = init_connection()

if os.path.exists("logo.png"):
    HANSSEM_CI_URL = "logo.png"
elif os.path.exists("hanssem.png"):
    HANSSEM_CI_URL = "hanssem.png"
else:
    HANSSEM_CI_URL = "https://raw.githubusercontent.com/github/explore/main/topics/png/png.png"

# --- 커스텀 CSS (PAPERLOGY 폰트 + 타이트한 행/여백 압축 + 대리점 필터 강조) ---
st.markdown("""
<style>
    @font-face { font-family: 'Paperlogy'; src: url('https://cdn.jsdelivr.net/gh/projectnoonnu/2408-3@1.0/Paperlogy-8Bold.woff2') format('woff2'); font-weight: 700; font-display: swap; }
    @font-face { font-family: 'Paperlogy'; src: url('https://cdn.jsdelivr.net/gh/projectnoonnu/2408-3@1.0/Paperlogy-9Black.woff2') format('woff2'); font-weight: 900; font-display: swap; }
    @font-face { font-family: 'Paperlogy'; src: url('https://cdn.jsdelivr.net/gh/projectnoonnu/2408-3@1.0/Paperlogy-6SemiBold.woff2') format('woff2'); font-weight: 600; font-display: swap; }
    @font-face { font-family: 'Paperlogy'; src: url('https://cdn.jsdelivr.net/gh/projectnoonnu/2408-3@1.0/Paperlogy-5Medium.woff2') format('woff2'); font-weight: 500; font-display: swap; }
    @font-face { font-family: 'Paperlogy'; src: url('https://cdn.jsdelivr.net/gh/projectnoonnu/2408-3@1.0/Paperlogy-4Regular.woff2') format('woff2'); font-weight: 400; font-display: swap; }

    html, body, p, span, label, button, input, select, textarea, h1, h2, h3, h4, h5, h6, th, td, text {
        font-family: 'Paperlogy', -apple-system, sans-serif !important;
    }
    .stIconMaterial, .material-icons, [data-testid*="stIcon"], [data-baseweb="icon"] {
        font-family: "Material Symbols Rounded", "Material Icons", sans-serif !important;
        font-weight: 400 !important;
    }
    .main .block-container, [data-testid="stMainBlockContainer"], [data-testid="stAppViewBlockContainer"] {
        max-width: 100% !important;
        padding-left: 1rem !important; padding-right: 1rem !important;
        padding-top: 0.6rem !important; padding-bottom: 0.6rem !important;
    }
    div[data-testid="stVerticalBlock"] > div {
        gap: 0.45rem !important;
    }
    hr {
        margin-top: 0.5rem !important;
        margin-bottom: 0.5rem !important;
    }
    h1, h2, h3 { font-weight: 900 !important; color: #0f172a !important; font-size: 21px !important; letter-spacing: -0.5px !important; margin-bottom: 0.2rem !important; padding-top: 0 !important; }
    .login-card-title { color: #0f172a; font-size: 22px !important; font-weight: 900 !important; margin-top: 15px; margin-bottom: 5px; }
    .login-card-sub { color: #64748b; font-size: 13px; margin-bottom: 20px; font-weight: 600; }
    div.stButton > button {
        background: linear-gradient(180deg, #2563eb 0%, #1d4ed8 100%) !important; color: white !important; font-size: 14px !important; font-weight: 800 !important;
        border-radius: 8px !important; padding: 7px 12px !important; border: none !important; height: auto !important; min-height: 38px; box-shadow: 0 3px 5px rgba(0,0,0,0.1) !important;
        border-bottom: 3px solid #1e3a8a !important; transition: all 0.1s ease !important;
    }
    div.stButton > button:hover { transform: translateY(-1px) !important; }
    div.stButton > button:active { transform: translateY(1px) !important; border-bottom: 1px solid #1e3a8a !important; }
    div.element-container:has(.red-btn) + div.element-container div.stButton > button { background: linear-gradient(180deg, #ef4444 0%, #dc2626 100%) !important; border-bottom: 3px solid #991b1b !important; }
    div.element-container:has(.yellow-btn) + div.element-container div.stButton > button { background: linear-gradient(180deg, #facc15 0%, #eab308 100%) !important; border-bottom: 3px solid #a16207 !important; color: #1c1917 !important; }
    .user-info-box { background-color: #f1f5f9; border: 2px solid #0284c7; padding: 6px 12px; border-radius: 8px; text-align: right; }
    .user-info-name { font-size: 15px !important; font-weight: 900 !important; color: #0369a1 !important; }
    .user-info-sub { font-size: 11px !important; color: #64748b !important; font-weight: 600; }
    .table-header-banner { background-color: #0056b3; color: white; padding: 8px 14px; border-radius: 6px 6px 0 0; font-weight: 800; font-size: 15px; margin-bottom: -8px; display: flex; justify-content: space-between; align-items: center;}
    [data-testid="stDataFrame"] th svg { display: none !important; }
    [data-testid="stDataFrame"] th { font-weight: 900 !important; color: #0f172a !important; font-size: 13px !important; background-color: #f8fafc !important; }
    [data-testid="stExpander"] {
        background-color: #f8fafc !important;
        border: 2px solid #cbd5e1 !important;
        border-radius: 10px !important;
        box-shadow: 0 2px 4px rgba(0,0,0,0.04) !important;
    }
    [data-testid="stExpander"] summary {
        background-color: #e0f2fe !important;
        border-radius: 8px 8px 0 0 !important;
        padding-top: 8px !important;
        padding-bottom: 8px !important;
        border-bottom: 1px solid #bae6fd !important;
    }
    [data-testid="stExpander"] summary p {
        font-size: 14.5px !important;
        font-weight: 900 !important;
        color: #0369a1 !important;
    }
    .region-banner-blue {
        background: linear-gradient(90deg, #1e3a8a 0%, #2563eb 100%);
        color: white; padding: 6px 14px; border-radius: 8px; margin-bottom: 6px;
        display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px;
        box-shadow: 0 2px 4px rgba(30, 58, 138, 0.15);
    }
    .region-banner-green {
        background: linear-gradient(90deg, #065f46 0%, #059669 100%);
        color: white; padding: 6px 14px; border-radius: 8px; margin-top: 8px; margin-bottom: 6px;
        display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px;
        box-shadow: 0 2px 4px rgba(6, 95, 70, 0.15);
    }
    .region-summary-pill {
        background: rgba(255, 255, 255, 0.18); padding: 2px 10px; border-radius: 20px;
        font-size: 12px; font-weight: 800; color: #ffffff; border: 1px solid rgba(255,255,255,0.3);
    }
    .dealer-donut-card {
        background: #ffffff; border: 2px solid #e2e8f0; border-radius: 10px; padding: 8px 10px;
        text-align: center; box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04); transition: transform 0.15s ease;
    }
    .dealer-donut-card:hover {
        transform: translateY(-2px); border-color: #93c5fd; box-shadow: 0 6px 12px rgba(37, 99, 235, 0.1);
    }
    .dealer-card-title {
        font-size: 15px; font-weight: 900; color: #0f172a; margin-bottom: 4px;
        padding-bottom: 4px; border-bottom: 1.5px dashed #e2e8f0;
    }
    .metric-badge-row {
        display: flex; flex-direction: column; gap: 4px; margin-top: 4px;
    }
    .metric-pill-tm {
        background: #fef2f2; border: 1px solid #fecaca; border-radius: 6px; padding: 4px 8px;
        display: flex; justify-content: space-between; align-items: center; font-size: 12px;
    }
    .metric-pill-cont {
        background: #ecfdf5; border: 1px solid #a7f3d0; border-radius: 6px; padding: 4px 8px;
        display: flex; justify-content: space-between; align-items: center; font-size: 12px;
    }
    .dealer-filter-highlight {
        background: linear-gradient(90deg, #eff6ff 0%, #dbeafe 100%);
        border: 2.5px solid #2563eb;
        border-radius: 10px;
        padding: 10px 16px 6px 16px;
        margin-top: 4px;
        margin-bottom: 4px;
        box-shadow: 0 4px 10px rgba(37, 99, 235, 0.12);
    }
    div[data-testid="stRadio"] > div[role="radiogroup"] {
        gap: 8px !important;
        flex-wrap: wrap !important;
    }
    div[data-testid="stRadio"] label {
        background-color: #ffffff !important;
        border: 1.5px solid #93c5fd !important;
        border-radius: 20px !important;
        padding: 4px 12px !important;
        font-weight: 800 !important;
        font-size: 13px !important;
        box-shadow: 0 1px 2px rgba(0,0,0,0.04) !important;
    }
    div[data-testid="stRadio"] label:has(input:checked) {
        background-color: #1d4ed8 !important;
        border-color: #1e3a8a !important;
    }
    div[data-testid="stRadio"] label:has(input:checked) p,
    div[data-testid="stRadio"] label:has(input:checked) span {
        color: #ffffff !important;
        font-weight: 900 !important;
    }
</style>
""", unsafe_allow_html=True)

# 🚨 영업사원 명단 (세종 신재민·여수 김가영 추가, 복수 HC_ID 보유 인원도 HC명 기준 합산 지원)
HC_DB = {
    "00033448": {"name": "장재형", "dealer": "둔산"},
    "00038617": {"name": "이대운", "dealer": "둔산"},
    "00041990": {"name": "강지인", "dealer": "둔산"},
    "00040110": {"name": "장영종", "dealer": "광양"},
    "00040112": {"name": "임현", "dealer": "광양"},
    "00040113": {"name": "하행우", "dealer": "광양"},
    "00042008": {"name": "김경율", "dealer": "세종"},
    "00044894": {"name": "김경율", "dealer": "세종"},
    "00044932": {"name": "강희성", "dealer": "세종"},
    "00045514": {"name": "강희성", "dealer": "세종"},
    "00044933": {"name": "한유진", "dealer": "세종"},
    "00045515": {"name": "한유진", "dealer": "세종"},
    "00040744": {"name": "빙지영", "dealer": "목포"},
    "00040755": {"name": "윤덕수", "dealer": "목포"},
    "00043657": {"name": "최병하", "dealer": "익산"},
    "00043825": {"name": "이은혜", "dealer": "익산"},
    "00033249": {"name": "임준수", "dealer": "충주"},
    "00033479": {"name": "류승태", "dealer": "여수"},
    "00042423": {"name": "라태현", "dealer": "여수"},
    "00044183": {"name": "김동휘", "dealer": "여수"},
    "00045152": {"name": "천민선", "dealer": "둔산"},
    "00045153": {"name": "박준수", "dealer": "둔산"},
    "00043761": {"name": "한지훈", "dealer": "둔산"},
    "신재민": {"name": "신재민", "dealer": "세종"},
    "김가영": {"name": "김가영", "dealer": "여수"},
}

NAME_TO_DEALER = {
    "장재형": "둔산", "이대운": "둔산", "강지인": "둔산", "천민선": "둔산", "박준수": "둔산", "한지훈": "둔산",
    "장영종": "광양", "임현": "광양", "하행우": "광양",
    "김경율": "세종", "강희성": "세종", "한유진": "세종", "신재민": "세종",
    "빙지영": "목포", "윤덕수": "목포",
    "최병하": "익산", "이은혜": "익산",
    "임준수": "충주",
    "류승태": "여수", "라태현": "여수", "김동휘": "여수", "김가영": "여수",
}

REGION_MAP = {
    "충청상권": ["둔산", "세종", "목포", "충주"],
    "호남상권": ["광양", "익산", "여수"]
}

PRODUCT_KEYWORDS = {
    "침실단품": ["화장대", "서랍장", "리즈"],
    "수납": ["붙박이장", "드레스룸", "옷장", "샘키즈", "샘베딩", "뮤트", "스케치", "아임빅", "바흐"],
    "침실": ["침대", "매트리스", "포시즌", "노뜨", "그로브오크", "포에트", "호텔침대", "어반글로우"],
    "거실": ["소파", "리클라이너", "스위브", "뉴플루드", "인피니", "뉴인피니", "테이즈", "키안티", "페타", "플로에", "거실장", "아카이브", "MVME"],
    "다이닝": ["식탁", "테이블", "식탁의자", "디아고", "리브업", "인칸토", "리니아"],
    "책상의자 - 알로/조이": ["책상의자", "알로"],
    "자녀방 책상": ["조이"]
}

if 'logged_in' not in st.session_state:
    st.session_state.update({'logged_in': False, 'hc_id': '', 'hc_name': '', 'dealer': '', 'is_master': False})
if 'success_msg' not in st.session_state:
    st.session_state['success_msg'] = ""
if 'warning_msg' not in st.session_state:
    st.session_state['warning_msg'] = ""
if 'uploader_key' not in st.session_state:
    st.session_state['uploader_key'] = 0
if 'confirm_delete' not in st.session_state:
    st.session_state['confirm_delete'] = False
if 'to_del_list' not in st.session_state:
    st.session_state['to_del_list'] = []
if 'table_dealer_filter' not in st.session_state:
    st.session_state['table_dealer_filter'] = "🌟 전체"

if not st.session_state['logged_in']:
    st.write("")
    st.write("")
    col_left, col_center, col_right = st.columns([1, 1.2, 1])
    with col_center:
        st.markdown("<div style='text-align:center;'>", unsafe_allow_html=True)
        st.image(HANSSEM_CI_URL, width=180)
        st.markdown("""<div class="login-card-title">충청호남팀 견적관리 로그인</div><div class="login-card-sub">견적 등록 및 TM 진도율 실시간 통합 시스템</div></div>""", unsafe_allow_html=True)
        login_id = st.text_input("아이디 (사번)", placeholder="사번 8자리를 입력하세요")
        login_pw = st.text_input("비밀번호", type="password", placeholder="비밀번호를 입력하세요")
        st.write("")
        if st.button("로그인", use_container_width=True):
            raw_id = str(login_id).strip() if login_id else ""
            pad_id = raw_id.zfill(8) if raw_id.isdigit() else raw_id
            input_pw = str(login_pw).strip()

            if pad_id == "00000000" and input_pw == "0000":
                st.session_state.update({'logged_in': True, 'hc_id': "0000", 'hc_name': "총괄관리자", 'dealer': "마스터", 'is_master': True})
                st.rerun()
            elif pad_id in HC_DB and raw_id == input_pw:
                info = HC_DB[pad_id]
                st.session_state.update({'logged_in': True, 'hc_id': pad_id, 'hc_name': info['name'], 'dealer': info['dealer'], 'is_master': False})
                st.rerun()
            elif raw_id in ["신재민", "김가영"] and raw_id == input_pw:
                info = HC_DB[raw_id]
                st.session_state.update({'logged_in': True, 'hc_id': raw_id, 'hc_name': info['name'], 'dealer': info['dealer'], 'is_master': False})
                st.rerun()
            else:
                st.error("정보가 일치하지 않습니다.")
    st.stop()

today = date.today()
my_id, my_name, my_dealer, is_master = (
    st.session_state['hc_id'],
    st.session_state['hc_name'],
    st.session_state['dealer'],
    st.session_state['is_master'],
)

ALL_HC_NAMES = [
    "장재형", "이대운", "강지인", "천민선", "박준수", "한지훈",
    "장영종", "임현", "하행우",
    "김경율", "강희성", "한유진", "신재민",
    "빙지영", "윤덕수",
    "최병하", "이은혜",
    "임준수",
    "류승태", "라태현", "김동휘", "김가영",
]


def _safe_sheet_write(ws, values):
    for attempt in range(5):
        try:
            ws.clear()
            ws.update('A1', values)
            return True
        except gspread.exceptions.APIError as e:
            if "429" in str(e) and attempt < 4:
                time.sleep(3 * (attempt + 1))
                continue
            raise e
        except Exception:
            if attempt < 2:
                time.sleep(1.5)
                continue
            raise


def _normalize_dealer_name(d_val, hc_nm=""):
    s = str(d_val or "").strip()
    if any(k in s for k in ["한밭", "가온디자인", "세종", "701347", "701292"]):
        return "세종"
    if "여수" in s or "700933" in s:
        return "여수"
    if "둔산" in s or "이원" in s or "700964" in s:
        return "둔산"
    if "광양" in s or "엘에프" in s or "701207" in s:
        return "광양"
    if "목포" in s or "701240" in s:
        return "목포"
    if "익산" in s or "701329" in s:
        return "익산"
    if "충주" in s or "700922" in s:
        return "충주"
    if hc_nm in NAME_TO_DEALER:
        return NAME_TO_DEALER[hc_nm]
    return s


def clean_and_enforce_types(df):
    req_cols = [
        '선택/삭제', '상담일', '상담번호', 'HC_ID', 'HC명', '대리점명', '고객명', '연락처',
        '주소', '상품', '현장유형', '견적금액', '1차_TM', '1차_TM_일자', '1차_증빙',
        '2차_TM', '2차_TM_일자', '2차_증빙', '3차_TM', '3차_TM_일자', '3차_증빙',
        '계약완료', '계약완료금액', '상담메모', 'is_self', '세부품목'
    ]
    if df is None or df.empty:
        edf = pd.DataFrame(columns=req_cols)
        for col in ['선택/삭제', '1차_TM', '2차_TM', '3차_TM', '계약완료', 'is_self']:
            edf[col] = False
        edf['견적금액'] = 0
        edf['계약완료금액'] = 0
        return edf
    df = df.copy()
    if '상품(대분류)' in df.columns:
        df = df.rename(columns={'상품(대분류)': '상품'})
    for col in req_cols:
        if col not in df.columns:
            df[col] = False if col in ['선택/삭제', '1차_TM', '2차_TM', '3차_TM', '계약완료', 'is_self'] else ''
    for col in ['상담일', '1차_TM_일자', '2차_TM_일자', '3차_TM_일자']:
        df[col] = pd.to_datetime(df[col], errors='coerce').dt.date
        df[col] = df[col].apply(lambda x: None if pd.isna(x) else x)
    for col in ['선택/삭제', '1차_TM', '2차_TM', '3차_TM', '계약완료', 'is_self']:
        df[col] = df[col].apply(lambda x: True if str(x).strip().upper() == 'TRUE' or x is True or x == 1 or x == '1' else False).astype(bool)

    df['견적금액'] = pd.to_numeric(df['견적금액'], errors='coerce').fillna(0).astype(int)
    df['계약완료금액'] = pd.to_numeric(df['계약완료금액'], errors='coerce').fillna(0).astype(int)

    for col in ['HC_ID', '상담번호', '연락처', '상담메모', '고객명', '주소', '상품', '현장유형', 'HC명', '대리점명', '1차_증빙', '2차_증빙', '3차_증빙', '세부품목']:
        df[col] = df[col].astype(str).replace(['nan', 'NaN', 'None', '<NA>'], '').str.strip()
        if col == 'HC_ID':
            df[col] = df[col].str.replace(r'\.0$', '', regex=True).apply(
                lambda x: str(x).strip().zfill(8) if str(x).strip().isdigit() else str(x).strip()
            )
        elif col == '상담번호':
            df[col] = df[col].str.replace(r'\.0$', '', regex=True)

    missing_hc_mask = df['HC명'] == ''
    if missing_hc_mask.any():
        df.loc[missing_hc_mask, 'HC명'] = df.loc[missing_hc_mask, 'HC_ID'].map(
            lambda hid: HC_DB.get(hid, {}).get('name', '')
        )

    df['대리점명'] = [
        _normalize_dealer_name(d_v, h_v) for d_v, h_v in zip(df['대리점명'], df['HC명'])
    ]
    return df[req_cols]


def get_or_create_sheet(spreadsheet, sheet_name):
    try:
        return spreadsheet.worksheet(sheet_name)
    except Exception:
        return spreadsheet.add_worksheet(title=sheet_name, rows="1000", cols="27")


def load_data_from_sheet(gc_client, is_master_mode, current_user):
    try:
        spreadsheet = gc_client.open(SHEET_NAME)
        existing_titles = {ws.title.strip(): ws for ws in spreadsheet.worksheets()}
        if is_master_mode:
            all_records = []
            for name in ALL_HC_NAMES:
                ws = existing_titles.get(name)
                if ws is None:
                    continue
                try:
                    records = ws.get_all_records()
                    if records:
                        for rec in records:
                            if not str(rec.get('HC명', '')).strip():
                                rec['HC명'] = name
                        all_records.extend(records)
                except Exception:
                    continue
            return clean_and_enforce_types(pd.DataFrame(all_records) if all_records else None)
        else:
            ws = existing_titles.get(current_user) or get_or_create_sheet(spreadsheet, current_user)
            try:
                records = ws.get_all_records()
                for rec in records:
                    if not str(rec.get('HC명', '')).strip():
                        rec['HC명'] = current_user
            except Exception:
                records = []
            return clean_and_enforce_types(pd.DataFrame(records) if records else None)
    except Exception:
        return clean_and_enforce_types(None)


def save_data_to_sheet(gc_client, df, is_master_mode, current_user, prev_df=None):
    try:
        spreadsheet = gc_client.open(SHEET_NAME)
        existing_titles = {ws.title.strip(): ws for ws in spreadsheet.worksheets()}
        headers = [[
            '선택/삭제', '상담일', '상담번호', 'HC_ID', 'HC명', '대리점명', '고객명', '연락처',
            '주소', '상품', '현장유형', '견적금액', '1차_TM', '1차_TM_일자', '1차_증빙',
            '2차_TM', '2차_TM_일자', '2차_증빙', '3차_TM', '3차_TM_일자', '3차_증빙',
            '계약완료', '계약완료금액', '상담메모', 'is_self', '세부품목'
        ]]

        def _prepare(d):
            safe_list = []
            for row in [d.columns.values.tolist()] + d.values.tolist():
                safe_row = []
                for cell in row:
                    if isinstance(cell, bool):
                        safe_row.append("TRUE" if cell else "FALSE")
                    else:
                        safe_row.append("" if str(cell).strip().lower() in ['nan', 'none', 'nat', '<na>'] else str(cell))
                safe_list.append(safe_row)
            return safe_list

        if is_master_mode:
            target_names = []
            for name in ALL_HC_NAMES:
                cur_g = df[df['HC명'] == name]
                if prev_df is not None:
                    prv_g = prev_df[prev_df['HC명'] == name]
                    if cur_g.reset_index(drop=True).equals(prv_g.reset_index(drop=True)):
                        continue
                target_names.append(name)

            for name in target_names:
                group_df = df[df['HC명'] == name]
                ws = existing_titles.get(name) or get_or_create_sheet(spreadsheet, name)
                payload = _prepare(group_df) if not group_df.empty else headers
                _safe_sheet_write(ws, payload)
        else:
            ws = existing_titles.get(current_user) or get_or_create_sheet(spreadsheet, current_user)
            my_df = df[df['HC명'] == current_user]
            payload = _prepare(my_df) if not my_df.empty else headers
            _safe_sheet_write(ws, payload)
        return True
    except Exception as e:
        st.session_state['warning_msg'] = f"구글 시트 저장 중 오류 발생: {e}"
        return False


if 'data' not in st.session_state:
    loaded_data = load_data_from_sheet(client, is_master, my_name) if client else clean_and_enforce_types(None)
    if loaded_data is not None and not loaded_data.empty:
        loaded_data = loaded_data.sort_values(by='상담일', ascending=False).reset_index(drop=True)
    st.session_state['data'] = loaded_data


def upload_to_imgbb(file_obj, file_name):
    try:
        url = "https://api.imgbb.com/1/upload"
        req = urllib.request.Request(
            url,
            data=urllib.parse.urlencode({
                "key": IMGBB_API_KEY,
                "image": base64.b64encode(file_obj.read()).decode("utf-8"),
                "name": file_name.split('.')[0]
            }).encode("utf-8")
        )
        res = json.loads(urllib.request.urlopen(req).read().decode("utf-8"))
        return res["data"]["url"] if res.get("success") else None
    except Exception:
        return None


def parse_product_summary(block):
    lines = [l.strip() for l in block.split("\n") if l.strip()]
    prod_lines, in_prod = [], False
    for l in lines:
        if l in ["상담 상품", "상품정보"]:
            in_prod = True
            continue
        if l in ["구매 동기", "할인혜택 적용", "시방서", "시방서 (선택)"]:
            in_prod = False
        if l.lower() == 'goods':
            continue
        if in_prod and not re.search(r'^\d+$', l) and not re.search(r'[\d,]+원$', l) and l not in ["홈퍼니싱 솔루션", "홈플래너 설계"] and not re.match(r'^\d{6,}$', l) and len(l) > 3 and "고객님" not in l and "상담" not in l and "견적" not in l:
            prod_lines.append(l)

    res = []
    for p in prod_lines:
        matched = False
        if "책상" in p and "의자" in p:
            res.append("책상의자 - 알로/조이")
            continue
        for cat, keywords in PRODUCT_KEYWORDS.items():
            if any(k in p for k in keywords):
                res.append(cat)
                matched = True
                break
        if not matched:
            res.append("자녀방 책상" if "책상" in p else "기타(홈퍼니싱)")

    seen = set()
    top = []
    for r in res:
        if r not in seen and r != "기타(홈퍼니싱)":
            seen.add(r)
            top.append(r)
        if len(top) >= 3:
            break

    cat_summary = " / ".join(top) if top else "기타(홈퍼니싱)"
    detail_str = re.sub(r'(?i)^goods\s*,\s*', '', " , ".join(prod_lines))
    return cat_summary, detail_str


def parse_raw_text(text, master_mode):
    records, skipped = [], 0
    for block in text.split("상담일\n")[1:]:
        block = "상담일\n" + block
        hc_m = re.search(r'영업사원\n(\d+)\s+([가-힣]+)', block)
        if hc_m:
            raw_pid = hc_m.group(1).strip()
            p_id = raw_pid.zfill(8)
            p_name = hc_m.group(2).strip()
            if not master_mode and (p_name != my_name and p_id != my_id):
                skipped += 1
                continue
        else:
            p_id, p_name = my_id, my_name

        d_m = re.search(r'상담일\n([\d-]+)', block)
        n_m = re.search(r'상담번호\n(\d+)', block)
        if d_m and n_m:
            c_m = re.search(r'([가-힣]+)\s+고객님', block)
            c_name = c_m.group(1) if c_m else ""
            is_self = bool(c_name and p_name and c_name.strip() == p_name.strip())
            amt_m = re.search(r'결제 예정 금액\n([\d,]+)', block)
            ph_m = re.search(r'휴대폰 번호\n([\d-]+)', block)
            ad_m = re.search(r'주소\n(.+)', block)
            ty_m = re.search(r'현장 유형\n([^\n]+)', block)

            cat_summary, detail_str = parse_product_summary(block)
            dlr_resolved = _normalize_dealer_name(HC_DB.get(p_id, {}).get("dealer", ""), p_name) or my_dealer

            records.append({
                '선택/삭제': False, '상담일': pd.to_datetime(d_m.group(1)).date(),
                '상담번호': n_m.group(1), 'HC_ID': p_id, 'HC명': p_name,
                '대리점명': dlr_resolved,
                '고객명': f"[본인] {c_name}" if is_self else c_name,
                '연락처': ph_m.group(1) if ph_m else "", '주소': ad_m.group(1) if ad_m else "",
                '상품': cat_summary, '현장유형': ty_m.group(1) if ty_m else "",
                '견적금액': int(amt_m.group(1).replace(",", "")) if amt_m else 0,
                '1차_TM': False, '1차_TM_일자': None, '1차_증빙': '',
                '2차_TM': False, '2차_TM_일자': None, '2차_증빙': '',
                '3차_TM': False, '3차_TM_일자': None, '3차_증빙': '',
                '계약완료': False, '계약완료금액': 0, '상담메모': '', 'is_self': is_self, '세부품목': detail_str
            })
    return pd.DataFrame(records), skipped


def add_quotes_callback():
    txt = st.session_state.get('raw_input_area', '')
    if txt.strip():
        new_df, skipped = parse_raw_text(txt, is_master)
        if not new_df.empty:
            prev_df = st.session_state['data'].copy()
            udf = clean_and_enforce_types(pd.concat([prev_df, new_df], ignore_index=True) if not prev_df.empty else new_df).sort_values(by='상담일', ascending=False).reset_index(drop=True)
            if save_data_to_sheet(client, udf, is_master, my_name, prev_df=prev_df):
                st.session_state.update({'data': udf, 'success_msg': f"성공적으로 {len(new_df)}건을 추가했습니다!", 'uploader_key': st.session_state['uploader_key'] + 1})
        else:
            st.session_state['warning_msg'] = "추가된 견적이 없습니다."
        if skipped > 0:
            st.session_state['warning_msg'] = f"타 사원의 견적 {skipped}건 제외됨."
        st.session_state['raw_input_area'] = ""


def on_master_hc_change():
    sel = st.session_state.get('selected_hc', '')
    if "대리점 전체보기" in sel:
        st.session_state['table_dealer_filter'] = sel.split("[")[1].split("]")[0]
    else:
        st.session_state['table_dealer_filter'] = "🌟 전체"


# --- 상단 헤더 ---
col_head_left, col_head_right = st.columns([2.2, 1.2])
with col_head_left:
    st.title("충청호남팀 견적 관리 및 TM 진도")
    st.caption(f"기준일: {today.strftime('%Y년 %m월 %d일')} | 실시간 자동 동기화 서버 연결됨")

with col_head_right:
    sub_col1, sub_col2 = st.columns([2.8, 1.2])
    with sub_col1:
        if is_master:
            st.markdown(f"<div class='user-info-box'><span class='user-info-name'>{my_name} 님</span></div>", unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='user-info-box'><span class='user-info-name'>{my_name} 님 ({my_dealer})</span> <span class='user-info-sub'>| {my_id}</span></div>", unsafe_allow_html=True)
    with sub_col2:
        if st.button("로그아웃", use_container_width=True):
            st.session_state.clear()
            st.rerun()

    if is_master:
        if 'selected_hc' not in st.session_state:
            st.session_state['selected_hc'] = "🌟 전체보기 (모든 영업사원)"
        dealers = sorted(list(set(NAME_TO_DEALER.values())))
        all_hc_list = ["🌟 전체보기 (모든 영업사원)"]
        all_hc_list.append("🌍 [충청상권] 통합 조회")
        all_hc_list.append("🌍 [호남상권] 통합 조회")
        for d in dealers:
            all_hc_list.append(f"🏢 [{d}] 대리점 전체보기")
        for h_nm in ALL_HC_NAMES:
            all_hc_list.append(f"👤 {h_nm} ({NAME_TO_DEALER[h_nm]})")
        selected_hc = st.selectbox("마스터 전용 조회 필터", all_hc_list, key="selected_hc", on_change=on_master_hc_change, label_visibility="collapsed")

if is_master:
    my_df = st.session_state['data'].copy()
    if selected_hc == "🌟 전체보기 (모든 영업사원)":
        pass
    elif "통합 조회" in selected_hc:
        region_name = selected_hc.split("[")[1].split("]")[0]
        allowed_dealers = REGION_MAP.get(region_name, [])
        my_df = my_df[my_df['대리점명'].isin(allowed_dealers)]
    elif "대리점 전체보기" in selected_hc:
        dealer_name = selected_hc.split("[")[1].split("]")[0]
        my_df = my_df[my_df['대리점명'] == dealer_name]
    else:
        target_hc_nm = selected_hc.replace("👤 ", "").split(" (")[0].strip()
        my_df = my_df[my_df['HC명'] == target_hc_nm]
else:
    my_df = st.session_state['data'][
        (st.session_state['data']['HC명'] == my_name) | (st.session_state['data']['HC_ID'] == my_id)
    ].copy()

st.markdown("---")

# -------------------------------------------------------------
# 🚀 당월/전월 자동 인식 및 요약 지표 생성 부문 (컴팩트 레이아웃)
# -------------------------------------------------------------
st.markdown("<div style='font-size:17px; font-weight:900; color:#0f172a; margin-bottom:4px;'>📊 월별 견적 관리 지표 요약 (최근 2개월)</div>", unsafe_allow_html=True)

temp_dates = pd.to_datetime(my_df['상담일'], errors='coerce')
valid_mask = temp_dates.notna()

if valid_mask.any():
    ym_series = temp_dates[valid_mask].dt.to_period('M')
else:
    ym_series = pd.Series(dtype='period[M]')

curr_period = pd.Period(today.strftime('%Y-%m'))
prev_period = curr_period - 1

ym_unique = [curr_period, prev_period]

month_cols = st.columns(len(ym_unique))
for idx, ym in enumerate(ym_unique):
    if valid_mask.any():
        m_df = my_df[valid_mask & (ym_series == ym)]
    else:
        m_df = pd.DataFrame()

    t_quotes = len(m_df)
    t_tm1 = len(m_df[m_df['1차_TM'] == True]) if not m_df.empty else 0
    t_tm2 = len(m_df[m_df['2차_TM'] == True]) if not m_df.empty else 0
    t_tm3 = len(m_df[m_df['3차_TM'] == True]) if not m_df.empty else 0
    t_contract = int(m_df['계약완료'].sum()) if not m_df.empty else 0
    t_tm_done = len(m_df[(m_df['1차_TM'] == True) | (m_df['2차_TM'] == True) | (m_df['3차_TM'] == True)]) if not m_df.empty else 0

    t_tm_rate = (t_tm_done / t_quotes * 100) if t_quotes > 0 else 0
    t_cont_rate = (t_contract / t_quotes * 100) if t_quotes > 0 else 0

    month_badge = ""
    if idx == 0:
        month_badge = "<span style='color:white; background-color:#3b82f6; font-size:11px; padding:2px 7px; border-radius:10px; margin-left:6px; vertical-align:middle;'>(당월)</span>"
    elif idx == 1:
        month_badge = "<span style='color:white; background-color:#f59e0b; font-size:11px; padding:2px 7px; border-radius:10px; margin-left:6px; vertical-align:middle;'>(전월)</span>"

    with month_cols[idx]:
        st.markdown(f"""
        <div style="background:#f8fafc; padding:10px 14px; border-radius:10px; border:2px solid #e2e8f0; margin-bottom:4px; box-shadow: 0 2px 4px rgba(0,0,0,0.04);">
            <div style="font-size:15.5px; font-weight:900; color:#0f172a; margin-bottom:6px; border-bottom: 1.5px solid #cbd5e1; padding-bottom: 4px;">
                📅 {ym.year}년 {ym.month}월 요약본 {month_badge}
            </div>
            <div style="display:flex; justify-content:space-around; margin-bottom:6px;">
                <div style="text-align:center;"><div style="font-size:12px; color:#64748b; font-weight:bold;">총 견적</div><div style="font-size:19px; font-weight:900; color:#2563eb;">{t_quotes}건</div></div>
                <div style="text-align:center;"><div style="font-size:12px; color:#64748b; font-weight:bold;">전체 TM 진행률</div><div style="font-size:19px; font-weight:900; color:#dc2626;">{t_tm_rate:.1f}%</div></div>
                <div style="text-align:center;"><div style="font-size:12px; color:#64748b; font-weight:bold;">계약 완료(율)</div><div style="font-size:18px; font-weight:900; color:#10b981;">{t_contract}건 <span style="font-size:13px;">({t_cont_rate:.1f}%)</span></div></div>
            </div>
            <div style="font-size:13.5px; color:#334155; text-align:center; background:#e2e8f0; border-radius:6px; padding:6px;">
                <b style="color:#0f172a;">✔️ 세부 진행</b> &nbsp;👉&nbsp;
                1차 <span style="font-size:15px; font-weight:900; color:#2563eb;">{t_tm1}</span>건 &nbsp;|&nbsp;
                2차 <span style="font-size:15px; font-weight:900; color:#10b981;">{t_tm2}</span>건 &nbsp;|&nbsp;
                3차 <span style="font-size:15px; font-weight:900; color:#8b5cf6;">{t_tm3}</span>건
            </div>
        </div>
        """, unsafe_allow_html=True)

# -------------------------------------------------------------
# 🔒 총괄관리자 전용: 상권(충청팀/호남팀) 및 대리점별 컴팩트 도넛 현황판
# -------------------------------------------------------------
if is_master:
    r_head1, r_head2 = st.columns([6.5, 3.5])
    curr_opt_lbl = f"📅 당월 ({curr_period.year}년 {curr_period.month}월)"
    prev_opt_lbl = f"⏮️ 전월 ({prev_period.year}년 {prev_period.month}월)"

    with r_head1:
        st.markdown("""
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap; padding-top:4px;">
            <span style="font-size:17px; font-weight:900; color:#0f172a;">🎯 상권·대리점별 견적 관리 현황판</span>
            <span style="font-size:11.5px; font-weight:800; color:#475569; background:#f1f5f9; padding:3px 9px; border-radius:20px; border:1px solid #cbd5e1;">
                🔴 바깥 링: TM 진행률(%) &nbsp;|&nbsp; 🟢 안쪽 링: 계약 완료율(%) &nbsp;|&nbsp; ⚫ 중앙: 총 견적건
            </span>
        </div>
        """, unsafe_allow_html=True)
    with r_head2:
        sel_board_month = st.radio(
            "현황판 기준월 선택",
            options=[curr_opt_lbl, prev_opt_lbl],
            horizontal=True,
            label_visibility="collapsed",
            key="master_board_month"
        )

    target_board_period = curr_period if sel_board_month == curr_opt_lbl else prev_period

    full_df = st.session_state['data'].copy()
    full_dates = pd.to_datetime(full_df['상담일'], errors='coerce')
    full_valid = full_dates.notna()
    if full_valid.any():
        full_ym = full_dates[full_valid].dt.to_period('M')
        board_df = full_df[full_valid & (full_ym == target_board_period)]
    else:
        board_df = pd.DataFrame()

    def calc_group_stats(sub_df):
        if sub_df is None or sub_df.empty:
            return 0, 0, 0.0, 0, 0.0
        q_cnt = len(sub_df)
        tm_cnt = len(sub_df[(sub_df['1차_TM'] == True) | (sub_df['2차_TM'] == True) | (sub_df['3차_TM'] == True)])
        c_cnt = int(sub_df['계약완료'].sum())
        tm_rt = (tm_cnt / q_cnt * 100) if q_cnt > 0 else 0.0
        c_rt = (c_cnt / q_cnt * 100) if q_cnt > 0 else 0.0
        return q_cnt, tm_cnt, tm_rt, c_cnt, c_rt

    def make_donut_card_html(dealer_nm, sub_df, accent_color):
        q_cnt, tm_cnt, tm_rt, c_cnt, c_rt = calc_group_stats(sub_df)
        c_outer = 301.59
        c_inner = 219.91
        tm_dash = min(max(tm_rt, 0.0), 100.0) / 100.0 * c_outer
        cont_dash = min(max(c_rt, 0.0), 100.0) / 100.0 * c_inner

        return f"""
        <div class="dealer-donut-card" style="border-top: 4px solid {accent_color};">
            <div class="dealer-card-title">🏢 {dealer_nm} 대리점</div>
            <div style="display:flex; justify-content:center; align-items:center; margin: 2px 0;">
                <svg width="112" height="112" viewBox="0 0 120 120">
                    <circle cx="60" cy="60" r="48" fill="none" stroke="#fee2e2" stroke-width="9.5" />
                    <circle cx="60" cy="60" r="48" fill="none" stroke="#ef4444" stroke-width="9.5"
                            stroke-dasharray="{tm_dash:.1f} {c_outer:.1f}" stroke-linecap="round"
                            transform="rotate(-90 60 60)" />
                    <circle cx="60" cy="60" r="35" fill="none" stroke="#d1fae5" stroke-width="9.5" />
                    <circle cx="60" cy="60" r="35" fill="none" stroke="#10b981" stroke-width="9.5"
                            stroke-dasharray="{cont_dash:.1f} {c_inner:.1f}" stroke-linecap="round"
                            transform="rotate(-90 60 60)" />
                    <text x="60" y="55" text-anchor="middle" font-size="10" font-weight="700" fill="#64748b">총 견적</text>
                    <text x="60" y="73" text-anchor="middle" font-size="17" font-weight="900" fill="#0f172a">{q_cnt}건</text>
                </svg>
            </div>
            <div class="metric-badge-row">
                <div class="metric-pill-tm">
                    <span style="color:#991b1b; font-weight:800;">📞 TM진행</span>
                    <span style="color:#dc2626; font-weight:900; font-size:13.5px;">{tm_rt:.1f}% <span style="font-size:10.5px; color:#64748b;">({tm_cnt}건)</span></span>
                </div>
                <div class="metric-pill-cont">
                    <span style="color:#065f46; font-weight:800;">🤝 계약율</span>
                    <span style="color:#059669; font-weight:900; font-size:13.5px;">{c_rt:.1f}% <span style="font-size:10.5px; color:#64748b;">({c_cnt}건)</span></span>
                </div>
            </div>
        </div>
        """

    cc_dealers = ["둔산", "세종", "목포", "충주"]
    cc_df = board_df[board_df['대리점명'].isin(cc_dealers)] if not board_df.empty else pd.DataFrame()
    cc_q, cc_tm, cc_tm_rt, cc_c, cc_c_rt = calc_group_stats(cc_df)

    st.markdown(f"""
    <div class="region-banner-blue">
        <div style="font-size:15px; font-weight:900;">🟦 충청팀 통합 관리지표 <span style="font-size:12px; font-weight:600; color:#bfdbfe; margin-left:4px;">(둔산 · 세종 · 목포 · 충주)</span></div>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <span class="region-summary-pill">총 견적 {cc_q}건</span>
            <span class="region-summary-pill" style="background:rgba(239,68,68,0.28); border-color:#fca5a5;">TM 진행률 {cc_tm_rt:.1f}% ({cc_tm}건)</span>
            <span class="region-summary-pill" style="background:rgba(16,185,129,0.28); border-color:#6ee7b7;">계약 완료율 {cc_c_rt:.1f}% ({cc_c}건)</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    cc_cols = st.columns(4)
    for i, d_nm in enumerate(cc_dealers):
        d_sub = board_df[board_df['대리점명'] == d_nm] if not board_df.empty else pd.DataFrame()
        with cc_cols[i]:
            st.markdown(make_donut_card_html(d_nm, d_sub, "#2563eb"), unsafe_allow_html=True)

    hn_dealers = ["광양", "익산", "여수"]
    hn_df = board_df[board_df['대리점명'].isin(hn_dealers)] if not board_df.empty else pd.DataFrame()
    hn_q, hn_tm, hn_tm_rt, hn_c, hn_c_rt = calc_group_stats(hn_df)

    st.markdown(f"""
    <div class="region-banner-green">
        <div style="font-size:15px; font-weight:900;">🟩 호남팀 통합 관리지표 <span style="font-size:12px; font-weight:600; color:#a7f3d0; margin-left:4px;">(광양 · 익산 · 여수)</span></div>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <span class="region-summary-pill">총 견적 {hn_q}건</span>
            <span class="region-summary-pill" style="background:rgba(239,68,68,0.28); border-color:#fca5a5;">TM 진행률 {hn_tm_rt:.1f}% ({hn_tm}건)</span>
            <span class="region-summary-pill" style="background:rgba(16,185,129,0.28); border-color:#6ee7b7;">계약 완료율 {hn_c_rt:.1f}% ({hn_c}건)</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    hn_cols = st.columns([1, 1, 1, 1])
    for i, d_nm in enumerate(hn_dealers):
        d_sub = board_df[board_df['대리점명'] == d_nm] if not board_df.empty else pd.DataFrame()
        with hn_cols[i]:
            st.markdown(make_donut_card_html(d_nm, d_sub, "#059669"), unsafe_allow_html=True)

st.markdown("---")

# -------------------------------------------------------------
# 🔎 상세 견적 목록 상단 타이틀 + 대리점 필터 연동
# -------------------------------------------------------------
display_df = my_df.copy()

dealer_quick_opts = ["🌟 전체", "둔산", "세종", "목포", "충주", "광양", "익산", "여수"]
if st.session_state.get('table_dealer_filter') not in dealer_quick_opts:
    st.session_state['table_dealer_filter'] = "🌟 전체"

active_dealer_filter = st.session_state['table_dealer_filter'] if is_master else "🌟 전체"
if is_master and active_dealer_filter != "🌟 전체":
    display_df = display_df[display_df['대리점명'] == active_dealer_filter]

col_list_title, col_download = st.columns([4, 1])
with col_list_title:
    if is_master:
        badge_txt = f"🏢 [{active_dealer_filter}] 대리점 필터 적용 중" if active_dealer_filter != "🌟 전체" else (
            st.session_state['selected_hc'] if st.session_state.get('selected_hc') != "🌟 전체보기 (모든 영업사원)" else "🌟 모든 영업사원 통합"
        )
        st.markdown(f"<h3>견적 및 TM 목록 <span style='color: #0369a1; font-size: 16px; background-color: #e0f2fe; padding: 3px 10px; border-radius: 8px; border: 1.5px solid #7dd3fc; margin-left: 8px; vertical-align: middle;'>👉 현재 선택: {badge_txt} ({len(display_df)}건)</span></h3>", unsafe_allow_html=True)
    else:
        st.subheader("견적 및 TM 목록")

with col_download:
    if not display_df.empty:
        csv_data = display_df.to_csv(index=False).encode('utf-8-sig')
        if is_master:
            file_title = f"관리자_{active_dealer_filter.replace('🌟 ', '')}"
            btn_label = "📥 현재 화면 엑셀 다운로드"
        else:
            file_title = f"{my_name}_내견적조회"
            btn_label = "📥 내 견적 엑셀 다운로드"

        st.download_button(
            label=btn_label,
            data=csv_data,
            file_name=f"견적관리대장_{file_title}_{today.strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )

col_add, col_up = st.columns([1, 1])

with col_add:
    with st.expander("➕ 한샘 시스템 복사해서 새 견적 추가", expanded=True):
        st.text_area("텍스트를 붙여넣으세요", height=115, key="raw_input_area", label_visibility="collapsed")
        st.button("🚀 견적 추가 및 시트 저장", on_click=add_quotes_callback, use_container_width=True)

with col_up:
    with st.expander("📸 TM 증빙 퀵 업로더 (적용할 견적을 확인 후 바로 올리세요!)", expanded=True):
        temp_df = display_df.copy()
        if not temp_df.empty:
            quote_list = ["--- 견적을 선택하세요 ---"] + (temp_df['상담일'].astype(str) + " | " + temp_df['고객명'] + " (" + temp_df['상담번호'] + ")").tolist()

            u1, u2 = st.columns([2, 1])
            with u1:
                sel_quote = st.selectbox("견적 선택", quote_list, label_visibility="collapsed", key=f"q_{st.session_state['uploader_key']}")
            with u2:
                sel_tm = st.selectbox("TM 차수", ["1차_증빙", "2차_증빙", "3차_증빙"], label_visibility="collapsed", key=f"t_{st.session_state['uploader_key']}")

            u3, u4 = st.columns([2, 1])
            with u3:
                uploaded_img = st.file_uploader("사진 선택", type=['jpg', 'jpeg', 'png'], label_visibility="collapsed", key=f"f_{st.session_state['uploader_key']}")
            with u4:
                if st.button("📤 사진 즉시 업로드", use_container_width=True, type="primary"):
                    if sel_quote == "--- 견적을 선택하세요 ---" or not uploaded_img:
                        st.warning("견적 선택 및 사진을 올려주세요!")
                    else:
                        q_no = re.search(r'\((.*?)\)', sel_quote).group(1)
                        with st.spinner("서버에 전송 중..."):
                            img_url = upload_to_imgbb(io.BytesIO(uploaded_img.read()), f"{q_no}_{sel_tm}_{today.strftime('%Y%m%d')}.jpg")
                            if img_url:
                                prev_df = st.session_state['data'].copy()
                                updated_df = prev_df.copy()
                                updated_df.loc[updated_df['상담번호'] == q_no, sel_tm] = img_url
                                if save_data_to_sheet(client, updated_df, is_master, my_name, prev_df=prev_df):
                                    st.session_state['data'] = updated_df
                                    st.success("업로드 완료!")
                                    st.session_state['uploader_key'] += 1
                                    st.rerun()
                                else:
                                    st.error("시트 저장 실패.")
        else:
            st.info("표시할 견적이 없습니다.")

if st.session_state['success_msg']:
    st.success(st.session_state['success_msg'])
    st.session_state['success_msg'] = ""
if st.session_state['warning_msg']:
    st.warning(st.session_state['warning_msg'])
    st.session_state['warning_msg'] = ""

# -------------------------------------------------------------
# 🏢 상세 견적 목록 전용 대리점 원클릭 필터 바 (시인성 강조)
# -------------------------------------------------------------
if is_master:
    st.markdown("""
    <div class="dealer-filter-highlight">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
            <span style="font-size:14.5px; font-weight:900; color:#1e3a8a;">🔎 상세 견적 목록 — 대리점 퀵 필터 (클릭 시 아래 표 즉시 전환)</span>
            <span style="font-size:12px; font-weight:700; color:#2563eb;">충청(둔산·세종·목포·충주) / 호남(광양·익산·여수)</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.radio(
        "상세 목록 대리점 필터",
        options=dealer_quick_opts,
        horizontal=True,
        key="table_dealer_filter",
        label_visibility="collapsed"
    )

if not display_df.empty:
    alert_list = []
    for _, row in display_df.iterrows():
        msgs = []
        for i in [1, 2, 3]:
            if row.get(f'{i}차_TM') == True:
                missing = []
                d_val = row.get(f'{i}차_TM_일자')
                p_val = row.get(f'{i}차_증빙')
                if pd.isna(d_val) or str(d_val).strip() in ['', 'None']:
                    missing.append("일자")
                if pd.isna(p_val) or str(p_val).strip() in ['', 'None']:
                    missing.append("증빙")
                if missing:
                    msgs.append(f"{i}차({','.join(missing)})")
        if msgs:
            alert_list.append(" ".join(msgs))
        else:
            alert_list.append("")
    display_df['🚨 TM누락 확인'] = alert_list

col_order = [
    "선택/삭제", "상담일", "상담번호", "HC명", "대리점명", "고객명", "연락처", "주소",
    "상품", "세부품목", "현장유형", "견적금액", "🚨 TM누락 확인",
    "1차_TM", "1차_TM_일자", "1차_증빙", "2차_TM", "2차_TM_일자", "2차_증빙",
    "3차_TM", "3차_TM_일자", "3차_증빙", "계약완료", "계약완료금액", "상담메모"
] if is_master else [
    "선택/삭제", "상담일", "상담번호", "고객명", "연락처", "주소", "상품", "세부품목",
    "현장유형", "견적금액", "🚨 TM누락 확인", "1차_TM", "1차_TM_일자", "1차_증빙",
    "2차_TM", "2차_TM_일자", "2차_증빙", "3차_TM", "3차_TM_일자", "3차_증빙",
    "계약완료", "계약완료금액", "상담메모"
]

if not display_df.empty:
    action_placeholder = st.empty()

    col_banner, col_check = st.columns([3.2, 0.8])
    with col_banner:
        st.markdown(f"<div style='margin-top: 2px;' class='table-header-banner'><span>상세 견적 목록 — 총 {len(display_df)}건 (수정 후 위쪽 '2번 최종 저장' 버튼을 꼭 눌러주세요!)</span></div>", unsafe_allow_html=True)
    with col_check:
        st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
        select_all_key = f"sel_all_{st.session_state['uploader_key']}"
        prev_sel_all = st.session_state.get(f"{select_all_key}_prev", False)
        select_all = st.checkbox("✅ 현재 목록 전체 선택", key=select_all_key)
        if select_all and not prev_sel_all:
            display_df['선택/삭제'] = True
        elif (not select_all) and prev_sel_all:
            display_df['선택/삭제'] = False
        st.session_state[f"{select_all_key}_prev"] = select_all

    edited_df = st.data_editor(
        display_df,
        column_order=col_order,
        column_config={
            "선택/삭제": st.column_config.CheckboxColumn("선택/삭제", width="small"),
            "상담일": st.column_config.DateColumn("상담일", format="MM/DD", width="small"),
            "상담번호": st.column_config.TextColumn("상담번호", width="small", disabled=True),
            "고객명": st.column_config.TextColumn("고객명", width="small"),
            "연락처": st.column_config.TextColumn("연락처", width="small"),
            "주소": st.column_config.TextColumn("주소", width="medium"),
            "상품": st.column_config.TextColumn("상품", width="small"),
            "세부품목": st.column_config.TextColumn("세부품목 (더블클릭)", width="medium", help="더블클릭하여 전체 내용을 확인하세요."),
            "현장유형": st.column_config.TextColumn("현장유형", width="small"),
            "견적금액": st.column_config.NumberColumn("견적금액", format="%,d", width="small"),
            "🚨 TM누락 확인": st.column_config.TextColumn("🚨 TM누락 확인", width="small", disabled=True),
            "1차_TM": st.column_config.CheckboxColumn("1차", width="small"),
            "1차_TM_일자": st.column_config.DateColumn("1차 일자", format="MM/DD", width="small"),
            "1차_증빙": st.column_config.LinkColumn("1차 증빙", display_text="🔗보기", width="small"),
            "2차_TM": st.column_config.CheckboxColumn("2차", width="small"),
            "2차_TM_일자": st.column_config.DateColumn("2차 일자", format="MM/DD", width="small"),
            "2차_증빙": st.column_config.LinkColumn("2차 증빙", display_text="🔗보기", width="small"),
            "3차_TM": st.column_config.CheckboxColumn("3차", width="small"),
            "3차_TM_일자": st.column_config.DateColumn("3차 일자", format="MM/DD", width="small"),
            "3차_증빙": st.column_config.LinkColumn("3차 증빙", display_text="🔗보기", width="small"),
            "계약완료": st.column_config.CheckboxColumn("계약완료", width="small"),
            "계약완료금액": st.column_config.NumberColumn("최종계약액", format="%,d", width="small"),
            "상담메모": st.column_config.TextColumn("상담메모", width="medium")
        },
        hide_index=True,
        use_container_width=True,
        height=520,
        key=f"quote_editor_{st.session_state['uploader_key']}"
    )

    with action_placeholder.container():
        action_col2, action_col3 = st.columns([1, 1])
        with action_col2:
            if not st.session_state['confirm_delete']:
                st.markdown('<span class="red-btn"></span>', unsafe_allow_html=True)
                if st.button("🗑️ 1번 - 선택한 견적 완전 삭제하기", use_container_width=True):
                    checked_rows = edited_df[edited_df['선택/삭제'] == True]
                    to_del = [str(x).strip() for x in checked_rows['상담번호'].tolist() if str(x).strip()]
                    if to_del:
                        st.session_state['confirm_delete'] = True
                        st.session_state['to_del_list'] = to_del
                        st.rerun()
                    else:
                        st.warning("삭제할 항목을 먼저 체크해 주세요!")
            else:
                st.markdown(f"<div style='background-color:#fee2e2; border: 2px solid #ef4444; padding:6px; border-radius:8px; color:#b91c1c; font-weight:900; text-align:center; margin-bottom:6px;'>⚠️ 정말 {len(st.session_state['to_del_list'])}건을 영구 삭제하시겠습니까? (되돌릴 수 없습니다!)</div>", unsafe_allow_html=True)
                del_c1, del_c2 = st.columns(2)
                with del_c1:
                    st.markdown('<span class="red-btn"></span>', unsafe_allow_html=True)
                    if st.button("✅ 네, 완전히 삭제합니다", use_container_width=True):
                        with st.spinner("삭제 중..."):
                            prev_df = st.session_state['data'].copy()
                            del_set = {str(x).strip() for x in st.session_state['to_del_list'] if str(x).strip()}
                            rem_df = clean_and_enforce_types(
                                prev_df[~prev_df['상담번호'].astype(str).str.strip().isin(del_set)]
                            ).sort_values(by='상담일', ascending=False).reset_index(drop=True)
                            if save_data_to_sheet(client, rem_df, is_master, my_name, prev_df=prev_df):
                                st.session_state['data'] = rem_df
                                st.session_state['success_msg'] = f"{len(del_set)}건이 완전히 삭제되었습니다!"
                                st.session_state['uploader_key'] += 1
                                st.session_state['confirm_delete'] = False
                                st.rerun()
                            else:
                                st.error("구글 시트 반영에 실패했습니다. 잠시 후 다시 시도해 주세요.")
                with del_c2:
                    if st.button("❌ 아니오, 취소합니다", use_container_width=True):
                        st.session_state['confirm_delete'] = False
                        st.rerun()

        with action_col3:
            st.markdown('<span class="yellow-btn"></span>', unsafe_allow_html=True)
            if st.button("💾 2번 - 견적 리스트 작성 / 수정 후 최종 저장 (필수)", use_container_width=True):
                with st.spinner("저장 중..."):
                    prev_df = st.session_state['data'].copy()
                    tdf = edited_df.copy()
                    if '🚨 TM누락 확인' in tdf.columns:
                        tdf = tdf.drop(columns=['🚨 TM누락 확인'])
                    tdf['선택/삭제'] = False

                    tdf_nos = set(tdf['상담번호'].astype(str).str.strip()) - {''}
                    global_df = prev_df.copy()
                    if tdf_nos:
                        global_df = global_df[~global_df['상담번호'].astype(str).str.strip().isin(tdf_nos)]
                    new_global_df = clean_and_enforce_types(
                        pd.concat([global_df, tdf], ignore_index=True)
                    ).sort_values(by='상담일', ascending=False).reset_index(drop=True)

                    if save_data_to_sheet(client, new_global_df, is_master, my_name, prev_df=prev_df):
                        st.session_state['data'] = new_global_df
                        st.session_state['success_msg'] = "안전하게 전체 수정사항이 덮어쓰기 되었습니다!"
                        st.session_state['uploader_key'] += 1
                        st.rerun()
                    else:
                        st.error("구글 시트 저장에 실패했습니다. 잠시 후 다시 시도해 주세요.")
else:
    st.info("선택한 조건에 해당하는 견적 데이터가 없습니다.")
