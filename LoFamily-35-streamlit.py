import streamlit as st
import webbrowser
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta, timezone, date
import urllib.parse
import time
import pandas as pd
import math

# ==========================================
# 依賴套件檢查與匯入
# ==========================================
try:
    import googlemaps
except ImportError:
    googlemaps = None

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None

try:
    import twder
except ImportError:
    twder = None

try:
    import altair as alt
except ImportError:
    alt = None

try:
    from lunarcalendar import Converter, Solar
except ImportError:
    Converter = None
    Solar = None

# ==========================================
# 設定：Google Maps API Key
# ==========================================
GOOGLE_MAPS_API_KEY = "AIzaSyBK2mfGSyNnfytW7sRkNM5ZWqh2SVGNabo" 

# ==========================================
# Streamlit 頁面設定 (必須是第一個 Streamlit 指令)
# ==========================================
st.set_page_config(
    page_title="四維家族 綜合工具箱",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==========================================
# CSS 樣式注入 (針對手機深色模式與圖表進行修復)
# ==========================================
st.markdown("""
    <style>
    /* === 強制全域背景與文字顏色 (解決 iPhone 深色模式白字問題) === */
    .stApp {
        background-color: #f5f5f5;
    }
    
    /* 強制所有基本文字為深灰色，避免在深色模式下變成白色 */
    .stMarkdown, .stText, p, h1, h2, h3, h4, h5, h6, li, span, div {
        color: #333333;
    }

    /* === 針對 Streamlit Tabs (分頁) 的修正 === */
    /* 強制 Tab 按鈕文字顏色 */
    button[data-baseweb="tab"] div p {
        color: #000000 !important; 
        font-weight: bold;
    }
    /* 選中狀態的 Tab */
    button[data-baseweb="tab"][aria-selected="true"] div p {
        color: #e74c3c !important;
    }
    
    /* === 標題樣式 === */
    .main-title {
        font-family: "Microsoft JhengHei", sans-serif;
        font-size: 36px;
        font-weight: bold;
        text-align: center;
        color: #000000 !important;
        margin-bottom: 10px;
    }
    .section-title {
        font-family: "Microsoft JhengHei", sans-serif;
        font-size: 24px;
        font-weight: bold;
        color: #000000 !important;
        margin-top: 5px;
        margin-bottom: 5px;
        border-bottom: 2px solid #ccc;
    }
    
    /* === 數據框樣式 (維持原設計，強制內部文字顏色) === */
    .data-box {
        background-color: #2c3e50;
        padding: 15px;
        border-radius: 5px;
        font-family: "Consolas", "Microsoft JhengHei", sans-serif; 
        font-size: 24px;
        font-weight: bold;
        line-height: 1.5;
        margin-bottom: 10px;
        color: #ecf0f1 !important; /* 數據框內維持亮色文字 */
    }

    /* === 路況卡片樣式 === */
    .traffic-card {
        background-color: #2c3e50;
        border: 1px solid #546E7A;
        border-radius: 4px;
        padding: 10px 15px;
        margin-bottom: 12px;
        font-family: "Microsoft JhengHei", sans-serif;
    }
    .traffic-card-title {
        color: #ecf0f1 !important;
        font-size: 18px;
        font-weight: normal;
        margin-bottom: 8px;
        border-bottom: 1px solid #455a64;
        display: inline-block;
        padding-right: 10px;
        padding-bottom: 2px;
    }
    .traffic-row {
        display: block;
        font-size: 24px;
        font-weight: bold;
        margin-bottom: 5px;
        text-decoration: none !important;
    }
    .traffic-row:hover {
        opacity: 0.8;
    }

    /* === 顏色定義 (加上 !important 確保覆蓋) === */
    .text-gold { color: #ffca28 !important; }
    .text-cyan { color: #26c6da !important; }
    .text-green { color: #2ecc71 !important; } 
    .text-red { color: #ff5252 !important; }    
    .text-white { color: #ffffff !important; }
    
    /* 修正數據框內的 span 文字顏色繼承問題 */
    .data-box span, .traffic-card span {
        color: inherit;
    }

    .stButton>button {
        font-family: "Microsoft JhengHei", sans-serif;
        font-weight: bold;
        border-radius: 5px;
    }

    /* === 家族時光樣式 === */
    .stMetric {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 10px;
        border: 1px solid #ddd;
    }
    /* 強制 Metric 標籤顏色 */
    div[data-testid="stMetricLabel"] label {
        color: #555 !important;
    }
    div[data-testid="stMetricValue"] {
        color: #000000 !important;
    }

    .birthday-card {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin-bottom: 20px;
        border-left: 5px solid #ff4b4b;
    }
    .big-font {
        font-size: 20px !important;
        font-weight: bold;
        color: #333 !important;
    }
    .sub-font {
        font-size: 14px;
        color: #555 !important;
    }
    .highlight {
        color: #ff4b4b !important;
        font-weight: bold;
    }
    .top-card-highlight {
        border-left: 8px solid #ff4b4b !important;
        background-color: #fff9f9 !important;
        border: 1px solid #ffebeb;
    }
    
    /* 修正 Streamlit 圖表上方的工具列背景 */
    div[data-testid="stToolbar"] {
        background-color: rgba(255, 255, 255, 0.5);
        border-radius: 5px;
    }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 邏輯功能函式庫 (工具類)
# ==========================================

def get_time_str(dt):
    return dt.strftime("%H:%M:%S")

def get_world_clock():
    now_utc = datetime.now(timezone.utc)
    try:
        if ZoneInfo:
            time_tw = now_utc.astimezone(ZoneInfo("Asia/Taipei"))
            time_bos = now_utc.astimezone(ZoneInfo("America/New_York"))
            time_ger = now_utc.astimezone(ZoneInfo("Europe/Berlin"))
        else:
            raise ImportError
    except:
        time_tw = now_utc + timedelta(hours=8)
        time_bos = now_utc - timedelta(hours=5)
        time_ger = now_utc + timedelta(hours=1)
    
    return {
        "TW": get_time_str(time_tw),
        "BOS": get_time_str(time_bos),
        "GER": get_time_str(time_ger)
    }

@st.cache_data(ttl=600) 
def get_currency_rate_data():
    if not twder:
        return "⚠️ 需安裝 twder"
    try:
        # 索引 2 是現金賣出
        usd = twder.now('USD')[2]
        eur = twder.now('EUR')[2]
        jpy = twder.now('JPY')[2]
        return f"美金 : {usd}<br>歐元 : {eur}<br>日圓 : {jpy}"
    except Exception:
        return f"匯率讀取失敗"

@st.cache_data(ttl=600) 
def get_weather_data_html():
    locations = [
        {"name": "苗栗", "lat": 24.51, "lon": 120.82},
        {"name": "新竹", "lat": 24.80, "lon": 120.99},
        {"name": "芎林", "lat": 24.77, "lon": 121.07},
        {"name": "木柵", "lat": 24.99, "lon": 121.57}, 
        {"name": "內湖", "lat": 25.08, "lon": 121.56},
        {"name": "波士頓", "lat": 42.36, "lon": -71.06},
        {"name": "德國", "lat": 51.05, "lon": 13.74},
    ]
    
    result_html = ""
    
    for loc in locations:
        try:
            url = f"https://api.open-meteo.com/v1/forecast?latitude={loc['lat']}&longitude={loc['lon']}&current=temperature_2m,weather_code&hourly=precipitation_probability&timezone=auto&forecast_days=1"
            res = requests.get(url, timeout=5)
            
            if res.status_code == 200:
                data = res.json()
                temp = data['current']['temperature_2m']
                w_code = data['current'].get('weather_code', -1)
                
                icon = ""
                rain_text = ""
                try:
                    current_time_str = data['current']['time']
                    try:
                        cur_dt = datetime.strptime(current_time_str, "%Y-%m-%dT%H:%M")
                    except ValueError:
                        cur_dt = datetime.strptime(current_time_str, "%Y-%m-%dT%H:%M:%S")
                    
                    cur_hour_dt = cur_dt.replace(minute=0, second=0)
                    search_time = cur_hour_dt.strftime("%Y-%m-%dT%H:%M")
                    hourly_times = data['hourly']['time']
                    
                    if search_time in hourly_times:
                        idx = hourly_times.index(search_time)
                        future_probs = data['hourly']['precipitation_probability'][idx : idx+5]
                        
                        if future_probs:
                            max_prob = max(future_probs)
                            
                            is_snow_code = w_code in [56, 57, 66, 67, 71, 73, 75, 77, 85, 86]
                            is_thunder_code = w_code in [95, 96, 99]

                            if is_snow_code:
                                icon = "❄️"
                            elif is_thunder_code:
                                icon = "⛈️"
                            else:
                                if max_prob <= 10:
                                    icon = "☀️"
                                elif max_prob <= 40:
                                    icon = "☁️"
                                else:
                                    if temp <= 0:
                                        icon = "❄️"
                                    elif max_prob <= 70:
                                        icon = "🌦️"
                                    else:
                                        icon = "☔"
                            
                            rain_text = f" ({icon}{max_prob}%)"
                except Exception:
                    pass 

                name_display = loc['name']
                if len(name_display) == 2: name_display += "&emsp;" 
                
                result_html += f"{name_display}: {temp}°C{rain_text}<br>"
            else:
                result_html += f"{loc['name']}: N/A<br>"
        except:
            result_html += f"{loc['name']}: Err<br>"
            
    if not result_html:
        return "暫無氣象資料"
    return result_html

@st.cache_data(ttl=3600)
def get_gas_price():
    url = "https://gas.goodlife.tw/"
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = 'utf-8'
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            cpc_main = soup.find("div", {"id": "cpc"})
            if cpc_main:
                prices = cpc_main.find_all("li")
                data = {"92": "--", "95": "--", "98": "--"}
                for p in prices:
                    text = p.get_text().strip()
                    if "92" in text: data['92'] = text.split(':')[-1].strip()
                    if "95" in text: data['95'] = text.split(':')[-1].strip()
                    if "98" in text: data['98'] = text.split(':')[-1].strip()
                return f"92無鉛: {data['92']} | 95無鉛: {data['95']} | 98無鉛: {data['98']}"
    except:
        pass
    return "油價連線失敗"

def parse_duration_to_minutes(text):
    try:
        total_mins = 0
        remaining_text = text
        if "小時" in text:
            parts = text.split("小時")
            hours = int(parts[0].strip())
            total_mins += hours * 60
            remaining_text = parts[1]
        if "分鐘" in remaining_text:
            mins_part = remaining_text.replace("分鐘", "").strip()
            if mins_part.isdigit():
                total_mins += int(mins_part)
        return total_mins
    except:
        return 0

def get_google_maps_url(start, end):
    s_enc = urllib.parse.quote(start)
    e_enc = urllib.parse.quote(end)
    return f"https://www.google.com.tw/maps/dir/{s_enc}/{e_enc}"

def calculate_traffic(gmaps, start_addr, end_addr, std_time, label_prefix):
    url = get_google_maps_url(start_addr, end_addr)
    
    if not gmaps:
        return f"{label_prefix} : API未設定", "text-white", url

    try:
        matrix = gmaps.distance_matrix(
            origins=start_addr,
            destinations=end_addr,
            mode='driving',
            departure_time=datetime.now(),
            language='zh-TW'
        )
        el = matrix['rows'][0]['elements'][0]
        
        if 'duration_in_traffic' in el:
            time_str = el['duration_in_traffic']['text']
        elif 'duration' in el:
            time_str = el['duration']['text']
        else:
            time_str = "無法估算"
            
        cur_mins = parse_duration_to_minutes(time_str)
        
        if "往苗栗" in label_prefix:
            base_class = "text-gold"
        else:
            base_class = "text-cyan"
            
        if cur_mins > 0:
            diff = cur_mins - std_time
            sign = "+" if diff > 0 else ""
            
            if diff > 20:
                diff_part = f"<span style='color: #ff5252 !important;'>({sign}{diff}分)</span>"
            else:
                diff_part = f"({sign}{diff}分)"
            
            display_text = f"{label_prefix} : {time_str} {diff_part}"
            color_class = base_class 
            
        else:
            display_text = f"{label_prefix} : {time_str}"
            color_class = base_class
            
        return display_text, color_class, url
        
    except Exception:
        return f"{label_prefix} : 查詢失敗", "text-white", url

# ==========================================
# 邏輯功能函式庫 (家族時光類)
# ==========================================

def get_western_zodiac(day, month):
    """計算星座"""
    zodiac_signs = [
        (1, 20, "摩羯座"), (2, 19, "水瓶座"), (3, 20, "雙魚座"), (4, 20, "白羊座"),
        (5, 20, "金牛座"), (6, 21, "雙子座"), (7, 22, "巨蟹座"), (8, 23, "獅子座"),
        (9, 23, "處女座"), (10, 23, "天秤座"), (11, 22, "天蠍座"), (12, 22, "射手座"),
        (12, 31, "摩羯座")
    ]
    for m, d, sign in zodiac_signs:
        if (month == m and day <= d) or (month == m - 1 and day > d and not (m == 1 and day <= 20)):
            return sign
    return "摩羯座"

def get_chinese_zodiac(year):
    """計算生肖"""
    zodiacs = ["鼠", "牛", "虎", "兔", "龍", "蛇", "馬", "羊", "猴", "雞", "狗", "豬"]
    return zodiacs[(year - 4) % 12]

def calculate_detailed_age(birth_date):
    """計算歲數與天數"""
    today = date.today()
    delta = today - birth_date
    years = today.year - birth_date.year
    
    if (today.month, today.day) < (birth_date.month, birth_date.day):
        years -= 1
    
    return years, delta.days

def get_lunar_date_str(birth_date):
    """國曆轉農曆"""
    try:
        if Converter and Solar:
            solar = Solar(birth_date.year, birth_date.month, birth_date.day)
            lunar = Converter.Solar2Lunar(solar)
            return f"{lunar.month}/{lunar.day}"
        else:
            return "N/A"
    except ImportError:
        return "N/A"

def get_next_birthday_days(birth_date):
    """計算距離下次生日還有幾天"""
    today = date.today()
    this_year_bday = date(today.year, birth_date.month, birth_date.day)
    
    if this_year_bday < today:
        next_bday = date(today.year + 1, birth_date.month, birth_date.day)
    else:
        next_bday = this_year_bday
        
    return (next_bday - today).days

# ==========================================
# 共享資料管理 (Session State)
# ==========================================

if 'family_data' not in st.session_state:
    st.session_state.family_data = [
        {"name": "阿婆", "birth_date": date(1939, 8, 12), "category": "苗栗家"},
        {"name": "永昌", "birth_date": date(1962, 3, 10), "category": "苗栗家"},
        {"name": "光輝", "birth_date": date(1963, 1, 29), "category": "光輝家"},
        {"name": "秋瑗", "birth_date": date(1963, 12, 24), "category": "苗栗家"},
        {"name": "秋華", "birth_date": date(1964, 7, 15), "category": "光輝家"},
        {"name": "進文", "birth_date": date(1964, 8, 20), "category": "進文家"},
        {"name": "月華", "birth_date": date(1966, 7, 10), "category": "進文家"},
        {"name": "永達", "birth_date": date(1968, 4, 11), "category": "苗栗家"},
        {"name": "孟竹", "birth_date": date(1988, 10, 31), "category": "孟竹家"},
        {"name": "孟岐", "birth_date": date(1990, 5, 9), "category": "苗栗家"},
        {"name": "衣宸", "birth_date": date(1993, 6, 7), "category": "孟竹家"},
        {"name": "閔佑", "birth_date": date(1993, 8, 14), "category": "苗栗家"},
        {"name": "永祥", "birth_date": date(1995, 5, 16), "category": "進文家"},
        {"name": "彥凱", "birth_date": date(1995, 9, 10), "category": "光輝家"},
        {"name": "品瑄", "birth_date": date(1998, 2, 26), "category": "光輝家"},
        {"name": "家瑜", "birth_date": date(1998, 5, 3), "category": "進文家"},
        {"name": "庭瑋", "birth_date": date(1999, 9, 17), "category": "進文家"},
        {"name": "沁玹", "birth_date": date(2022, 4, 12), "category": "孟竹家"},
        {"name": "承豐", "birth_date": date(2023, 10, 17), "category": "孟竹家"},
    ]

FAMILY_GROUPS = ["苗栗家", "孟竹家", "進文家", "光輝家", "其他"]

# ==========================================
# 側邊欄：新增成員
# ==========================================
with st.sidebar:
    st.header("➕ 新增家庭成員")
    new_name = st.text_input("姓名")
    new_date = st.date_input("國曆生日", min_value=date(1900, 1, 1))
    new_category = st.selectbox("歸屬家族", FAMILY_GROUPS, index=4) 
    
    if st.button("加入名單"):
        if new_name:
            st.session_state.family_data.append({
                "name": new_name,
                "birth_date": new_date,
                "category": new_category
            })
            st.success(f"已加入 {new_name} 到 {new_category}！")
        else:
            st.error("請輸入姓名")
            
    st.divider()
    if st.button("重置/清空名單"):
        st.session_state.family_data = []
        st.rerun()

# ==========================================
# 主程式 UI 佈局
# ==========================================

st.markdown('<div class="main-title">四維家族 綜合工具箱</div>', unsafe_allow_html=True)

# 建立分頁
tab1, tab2 = st.tabs(["🛠️ 日常工具 & 路況", "🎂 家族生日 & 時光"])

# ------------------------------------------------------------------
# TAB 1: 日常工具
# ------------------------------------------------------------------
with tab1:
    # 手動更新按鈕
    if st.button("🔄 點擊手動更新所有即時資訊 (時間/路況/天氣)", use_container_width=True, key="refresh_tab1"):
        st.cache_data.clear()
        st.rerun()

    # 內容分欄 (左欄: 資訊 / 右欄: 路況)
    col_left, col_right = st.columns([1, 1], gap="medium")

    # --- 左欄內容 ---
    with col_left:
        sub_c1, sub_c2 = st.columns(2)
        
        with sub_c1:
            # 世界時間
            st.markdown('<div class="section-title">世界時間 (Live)</div>', unsafe_allow_html=True)
            clock_data = get_world_clock()
            st.markdown(f"""
            <div class="data-box text-gold">
                台灣&emsp;: {clock_data['TW']}<br>
                波士頓: {clock_data['BOS']}<br>
                德國&emsp;: {clock_data['GER']}
            </div>
            """, unsafe_allow_html=True)
            
            # 即時匯率
            st.markdown('<div class="section-title">即時匯率 (台銀)</div>', unsafe_allow_html=True)
            currency_html = get_currency_rate_data()
            st.markdown(f"""
            <div class="data-box text-green">
                {currency_html}
            </div>
            """, unsafe_allow_html=True)

        with sub_c2:
            # 即時氣溫
            st.markdown('<div class="section-title">即時氣溫 & 降雨率</div>', unsafe_allow_html=True)
            weather_html = get_weather_data_html()
            st.markdown(f"""
            <div class="data-box text-cyan" style="font-size: 22px;">
                {weather_html}
            </div>
            """, unsafe_allow_html=True)

        # 油價
        st.markdown('<div class="section-title">今日即時油價 (中油)</div>', unsafe_allow_html=True)
        gas_info = get_gas_price()
        st.markdown(f"""
        <div class="data-box text-red" style="text-align: center;">
            {gas_info}
        </div>
        """, unsafe_allow_html=True)

    # --- 右欄內容 (路況) ---
    with col_right:
        st.markdown('<div class="section-title">即時路況 (Google Map)</div>', unsafe_allow_html=True)
        st.markdown('<span style="color:#333; font-size:14px;">※ 點擊下方文字可直接開啟 Google 地圖導航</span>', unsafe_allow_html=True)
        
        base_addr = "苗栗縣公館鄉鶴山村11鄰鶴山146號"
        
        target_locations = [
            ("月華家", "文山區木柵路二段109巷137號", "反木柵", 76, 74),
            ("秋華家", "新竹的名人大矽谷", "反芎林", 33, 35),
            ("孟竹家", "新竹市東區太原路128號", "反新竹", 31, 32),
            ("小凱家", "台北市內湖區文湖街21巷", "反內湖", 76, 78)
        ]
        
        gmaps_client = None
        if GOOGLE_MAPS_API_KEY and "YOUR_KEY" not in GOOGLE_MAPS_API_KEY:
            try:
                gmaps_client = googlemaps.Client(key=GOOGLE_MAPS_API_KEY)
            except:
                pass
        
        for name, target_addr, return_label, std_go, std_back in target_locations:
            
            txt_go, cls_go, url_go = calculate_traffic(gmaps_client, target_addr, base_addr, std_go, "往苗栗")
            txt_back, cls_back, url_back = calculate_traffic(gmaps_client, base_addr, target_addr, std_back, return_label)
            
            st.markdown(f"""
            <div class="traffic-card">
                <div class="traffic-card-title">{name}</div>
                <a href="{url_go}" target="_blank" class="traffic-row {cls_go}">{txt_go}</a>
                <a href="{url_back}" target="_blank" class="traffic-row {cls_back}">{txt_back}</a>
            </div>
            """, unsafe_allow_html=True)
    
    # Coding-1 Footer
    st.divider()
    col_f1, col_f2 = st.columns([1, 4])
    with col_f1:
        st.markdown("""
            <style>
            div.stButton > button:first-child {
                background-color: #e74c3c;
                color: white;
                font-size: 16px;
            }
            </style>
        """, unsafe_allow_html=True)
        st.link_button("YouTube 轉 MP3", "https://yt1s.ai/zh-tw/youtube-to-mp3/", use_container_width=True)

    with col_f2:
        st.markdown('<div style="margin-top: 10px; color: #555; font-size: 16px;">← 點擊左側按鈕開啟轉檔 | ※ 點擊路況文字可直接開啟 Google 地圖</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------
# TAB 2: 家族時光
# ------------------------------------------------------------------
with tab2:
    st.caption(f"今天是 {date.today().strftime('%Y年%m月%d日')}")

    if not st.session_state.family_data:
        st.info("目前沒有資料，請從左側新增成員。")
    else:
        # 處理數據
        processed_data = []
        for person in st.session_state.family_data:
            b_date = person['birth_date']
            years, total_days = calculate_detailed_age(b_date)
            zodiac_animal = get_chinese_zodiac(b_date.year)
            zodiac_sign = get_western_zodiac(b_date.day, b_date.month)
            lunar_str = get_lunar_date_str(b_date)
            days_to_next = get_next_birthday_days(b_date)
            
            category = person.get('category', '未分類')

            processed_data.append({
                "姓名": person['name'],
                "家族": category,
                "國曆生日": b_date.strftime("%Y/%m/%d"),
                "農曆": lunar_str,
                "生肖": zodiac_animal,
                "星座": zodiac_sign,
                "歲數": years,
                "總天數": total_days,
                "距離下次生日(天)": days_to_next,
                "詳細年齡字串": f"{years} 歲 又 {total_days % 365} 天"
            })

        df = pd.DataFrame(processed_data)
        
        # 按照距離下次生日天數排序
        df_birthday_sorted = df.sort_values(by="距離下次生日(天)")
        
        # --- 頂部儀表板：顯示最近壽星的詳細卡片 + 成員數 ---
        upcoming = df_birthday_sorted.iloc[0]
        
        # 計算該壽星的 "又幾天" 邏輯，需轉回 datetime object 計算
        b_date_obj_upcoming = datetime.strptime(upcoming['國曆生日'], "%Y/%m/%d").date()
        days_mod_upcoming = (date.today() - b_date_obj_upcoming).days % 365
        
        # 建立版面：左邊放大卡片，右邊放簡單數據
        top_col1, top_col2 = st.columns([2, 1])
        
        with top_col1:
            st.subheader("🎉 最近的壽星")
            html_card_upcoming = f"""
            <div class="birthday-card top-card-highlight">
                <div class="big-font">
                    {upcoming['姓名']} 
                    <span style="font-size:14px; background-color:#eee; padding:2px 6px; border-radius:4px; margin-left:5px;">{upcoming['家族']}</span>
                    <span style="font-size:12px; color:gray">({upcoming['生肖']})</span>
                </div>
                <hr style="margin: 5px 0;">
                <div class="sub-font">🎂 國曆: {upcoming['國曆生日']}</div>
                <div class="sub-font">🌑 農曆: {upcoming['農曆']}</div>
                <div class="sub-font">✨ 星座: {upcoming['星座']}</div>
                <div style="margin-top: 10px;">
                    <span class="highlight">{upcoming['歲數']} 歲</span> 
                    <span style="font-size: 12px; color: #555;">又 {days_mod_upcoming} 天</span>
                </div>
                <div style="margin-top: 5px; font-size: 14px; color: #ff4b4b; font-weight: bold;">
                    ⏳ 距離生日還有: {upcoming['距離下次生日(天)']} 天
                </div>
            </div>
            """
            st.markdown(html_card_upcoming, unsafe_allow_html=True)
            
        with top_col2:
            st.write("") 
            st.write("")
            st.metric("👨‍👩‍👧‍👦 家庭成員數", f"{len(df)} 人")

        st.divider()

        # --- 快速瀏覽模式 (順序1：生日倒數) ---
        st.subheader("📋 生日倒數 (下個生日是誰)")
        st.dataframe(
            df_birthday_sorted[["姓名", "家族", "國曆生日", "農曆", "生肖", "星座", "詳細年齡字串", "距離下次生日(天)"]],
            use_container_width=True,
            hide_index=True,
            column_config={
                "距離下次生日(天)": st.column_config.ProgressColumn(
                    "生日倒數",
                    format="%d 天",
                    min_value=0,
                    max_value=365,
                ),
            }
        )

        st.divider()

        # --- 家族長幼序 (手機版優化：改為橫條圖 Horizontal Bar Chart) ---
        st.subheader("🧓 家族長幼序 (依年齡排序：由上到下)")
        
        # 按照總天數降序排列 (總天數多=年紀大)
        df_age_sorted = df.sort_values(by="總天數", ascending=False).reset_index(drop=True)
        
        # 建立明確的排序清單，供 Altair 繪圖使用 (確保阿婆在最上面)
        sort_order = df_age_sorted['姓名'].tolist()
        
        chart_rendered = False
        
        if alt:
            try:
                # 定義顏色映射
                domain_colors = ["苗栗家", "孟竹家", "進文家", "光輝家", "其他"]
                range_colors = ["#E63946", "#5DADE2", "#F1948A", "#154360", "#95A5A6"]

                # 基礎圖表設定
                # === 修改點：從 x=姓名 改為 y=姓名，變成橫條圖，解決手機顯示問題 ===
                base = alt.Chart(df_age_sorted).encode(
                    y=alt.Y('姓名:N', sort=sort_order, title=None, axis=alt.Axis(labelFontSize=15, labelFontWeight='bold')), 
                    x=alt.X('歲數:Q', title='年齡 (歲)', axis=alt.Axis(grid=False)), 
                    tooltip=['姓名', '家族', '歲數', '生肖', '國曆生日']
                )

                # 橫條圖 (Bar)
                bars = base.mark_bar(
                    cornerRadiusTopRight=5, 
                    cornerRadiusBottomRight=5,
                    height=25 # 設定每個 Bar 的高度，確保手機上好按
                ).encode(
                    color=alt.Color('家族:N', 
                                    scale=alt.Scale(domain=domain_colors, range=range_colors), 
                                    legend=alt.Legend(title="家族分類", orient='top')) # Legend 放到上面比較不佔手機寬度
                )

                # 文字標籤 (Text) - 顯示在 Bar 的右側
                text = base.mark_text(
                    align='left',
                    baseline='middle',
                    dx=8, # 增加一點間距，讓數字不要離 Bar 太近
                    fontSize=15, # 稍微加大字體
                    fontWeight='bold',
                    color='#000000' # ★ 強制指定黑色，解決手機深色模式字體消失問題
                ).encode(
                    text=alt.Text('歲數:Q', format='.0f')
                )
                
                # 組合圖表
                final_chart = (bars + text).properties(
                    title="家族成員年齡分佈",
                    height=len(df_age_sorted) * 35 # 動態計算高度，人越多圖越長，不用擠
                ).configure(
                    background='#ffffff' # ★ 強制圖表背景為白色，確保黑字可見 (無視手機深色設定)
                ).configure_title(
                    color='#000000' # 強制標題顏色
                ).configure_axis(
                    labelColor='#000000', # 強制軸標籤顏色
                    titleColor='#000000'  # 強制軸標題顏色
                ).configure_legend(
                    labelColor='#000000', # 強制圖例文字顏色
                    titleColor='#000000'
                )
                
                st.altair_chart(final_chart, use_container_width=True)
                chart_rendered = True

            except Exception as e:
                st.warning(f"圖表繪製發生錯誤: {e}")
                pass
        else:
             st.warning("未安裝 altair 套件，無法顯示圖表。")

        # 若 Altair 真的完全掛掉，顯示備用表格
        if not chart_rendered:
            try:
                st.bar_chart(df_age_sorted, x="歲數", y="姓名", color="家族")
            except:
                 st.dataframe(df_age_sorted[["姓名", "家族", "歲數"]])

        st.divider()

        # --- 詳細卡片模式 (家族分類) ---
        st.subheader("📇 詳細資料卡片 (家族分類)")
        
        available_groups = ["全部"] + sorted(list(set(df['家族'].unique())), key=lambda x: FAMILY_GROUPS.index(x) if x in FAMILY_GROUPS else 99)
        
        tabs_family = st.tabs(available_groups)
        
        for i, group_name in enumerate(available_groups):
            with tabs_family[i]:
                if group_name == "全部":
                    current_df = df_birthday_sorted
                else:
                    current_df = df_birthday_sorted[df_birthday_sorted['家族'] == group_name]
                
                if current_df.empty:
                    st.write("此分類尚無成員。")
                else:
                    cols = st.columns(3)
                    for idx, row in current_df.iterrows():
                        loc_idx = current_df.index.get_loc(idx)
                        
                        with cols[loc_idx % 3]:
                            # 重新計算天數給下方卡片使用
                            b_date_obj_row = datetime.strptime(row['國曆生日'], "%Y/%m/%d").date()
                            days_mod_row = (date.today() - b_date_obj_row).days % 365

                            html_card = f"""
                            <div class="birthday-card">
                                <div class="big-font">
                                    {row['姓名']} 
                                    <span style="font-size:14px; background-color:#eee; padding:2px 6px; border-radius:4px; margin-left:5px;">{row['家族']}</span>
                                    <span style="font-size:12px; color:gray">({row['生肖']})</span>
                                </div>
                                <hr style="margin: 5px 0;">
                                <div class="sub-font">🎂 國曆: {row['國曆生日']}</div>
                                <div class="sub-font">🌑 農曆: {row['農曆']}</div>
                                <div class="sub-font">✨ 星座: {row['星座']}</div>
                                <div style="margin-top: 10px;">
                                    <span class="highlight">{row['歲數']} 歲</span> 
                                    <span style="font-size: 12px; color: #555;">又 {days_mod_row} 天</span>
                                </div>
                                <div style="margin-top: 5px; font-size: 12px; color: #ff4b4b;">
                                    距離生日還有: {row['距離下次生日(天)']} 天
                                </div>
                            </div>
                            """
                            st.markdown(html_card, unsafe_allow_html=True)