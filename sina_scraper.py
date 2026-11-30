import requests, pandas as pd
from datetime import datetime, timedelta, date
from io import StringIO
from pymongo import ASCENDING
from apscheduler.schedulers.blocking import BlockingScheduler
from typing import Any, Dict, Optional
from loguru import logger as log
 
# from IronOre.iron_utils import collection_iron_brokers_positions
# from Helpers.log_helper import Logger
 
TENOR_1 = "I2605"
TENOR_2 = "I2609"
BASE_URL = "https://vip.stock.finance.sina.com.cn/q/view/vFutures_Positions_cjcc.php"
HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://vip.stock.finance.sina.com.cn/",
}
BROKER_MAP = {
    "国泰君安": "Guotai Junan",
    "中信期货": "CITIC Futures",
    "中信建投": "CITIC Securities",
    "永安期货": "Yongan Futures",
    "银河期货": "Galaxy Futures",
    "东证期货": "Dongzheng Futures",
    "南华期货": "Nanhua Futures",
    "光大期货": "Everbright Futures",
    "中泰期货": "Zhongtai Futures",
    "华泰期货": "Huatai Futures",
    "浙商期货": "Zheshang Futures",
    "广发期货": "GF Futures",
    "海通期货": "Haitong Futures",
    "方正中期": "Founder CITIC Futures",
    "申银万国": "Shenwan Hongyuan Futures",
    "国投期货": "SDIC Futures",
    "国元期货": "Guoyuan Futures",
    "瑞达期货": "Ruida Futures",
    "新湖期货": "Xinhu Futures",
    "招商期货": "China Merchants Futures",
    "金瑞期货": "Jinrui Futures",
    "民生期货": "Minmetals Futures",
    "建信期货": "CCB Futures",
    "五矿期货": "Minmetals Futures",
    "平安期货": "Ping An Futures",
    "冠通期货": "Guantong Futures",
    "国信期货": "Guosen Futures",
    "物产中大": "Wuchan Zhongda",
    "海证期货": "Sealand Securities Futures",
    "东吴期货": "Dongwu Futures",
    "一德期货": "Yide Futures",
    "徽商期货": "Huishang Futures",
    "创元期货": "Chuangyuan Futures",
    "国贸期货": "Guomao Futures",
    "中粮期货": "COFCO Futures",
    "乾坤期货": "Qiankun Futures",
    "兴证期货": "Industrial Securities Futures",
    "国联期货": "Guolian Futures",
    "东海期货": "Donghai Futures",
    "渤海期货": "Bohai Futures",
    "宏源期货": "Hongyuan Futures",
    "华闻期货": "Huawen Futures",
    "摩根大通": "JPMorgan",
    "中金财富": "CICC Wealth Management",
    "紫金天风": "Zijin Tianfeng",
    "安粮期货": "Anliang Futures",
}
# log = Logger()
 
 
def normalize(df, value_col_name):
    df = df.copy()
    df = df.rename(columns={
        df.columns[0]: "rank",
        df.columns[1]: "broker",
        df.columns[2]: value_col_name,
        df.columns[3]: "delta_of_previous",
    })
 
    mapped = df["broker"].map(BROKER_MAP)
    df["broker"] = df["broker"].where(mapped.isna(), mapped)
 
    for c in ["rank", value_col_name, "delta_of_previous"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
 
    df = df.dropna(subset=["rank", value_col_name], how="all")
    return df[["rank", "broker", value_col_name, "delta_of_previous"]]
 
 
def fetch_day_for_tenor(date_str: str, tenor: str) -> Optional[Dict[str, Any]]:
    params = {"t_breed": tenor, "t_date": date_str}
    r = requests.get(BASE_URL, params=params, headers=HEADERS, timeout=20)
    r.raise_for_status()
    r.encoding = "gbk"
    tables = pd.read_html(StringIO(r.text))
 
    volume_df = normalize(tables[2], "trading_volume")
    if volume_df.empty:
        return None
 
    return {
        "tenor": tenor,
        "volume": volume_df.to_dict("records"),
        "long": normalize(tables[3], "long_positions").to_dict("records"),
        "short": normalize(tables[4], "short_positions").to_dict("records"),
    }
 
 
def ensure_indexes(collection) -> None:
    collection.create_index([("date", ASCENDING)], unique=True, name="uniq_date")
 
 
def upsert_day_two_tenors(
    collection,
    date_str: str,
    tenor_1: str,
    tenor_2: str,
    data_1: Optional[Dict[str, Any]],
    data_2: Optional[Dict[str, Any]],
) -> bool:
 
    day_dt = datetime.strptime(date_str, "%Y-%m-%d")
 
    def strip_tenor_field(d: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not d:
            return None
        return {k: v for k, v in d.items() if k != "tenor"}
 
    doc_to_insert = {
        "date": day_dt,
        "tenor_1": tenor_1,
        "tenor_2": tenor_2,
        "tenor_1_data": strip_tenor_field(data_1),
        "tenor_2_data": strip_tenor_field(data_2),
        "updated_at": datetime.utcnow(),
    }
 
    res = collection.update_one(
        {"date": day_dt},
        {"$setOnInsert": doc_to_insert},
        upsert=True,
    )
    return res.upserted_id is not None
 
 
def backfill_days(days: int, collection) -> None:
    ensure_indexes(collection)
 
    log.debug(f"Fetching Started")
    for i in range(days, -1, -1):
        d = (date.today() - timedelta(days=i)).strftime("%Y-%m-%d")
        try:
            d1 = fetch_day_for_tenor(d, TENOR_1)
            d2 = fetch_day_for_tenor(d, TENOR_2)
 
            if not d1 and not d2:
                log.debug(f"No data for {d} (both tenors missing).")
                continue
 
            inserted = upsert_day_two_tenors(collection, d, TENOR_1, TENOR_2, d1, d2)
            if inserted:
                log.debug(f"Inserted {d}")
            else:
                log.debug(f"Exists already, skipped {d}")
 
        except Exception as e:
            log.debug(f"ERROR {d}: {e}")
    log.debug(f"Fetching Finished\n")
 
def run_daily_job(collection) -> None:
    ensure_indexes(collection)
    d = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")
 
    try:
        d1 = fetch_day_for_tenor(d, TENOR_1)
        d2 = fetch_day_for_tenor(d, TENOR_2)
 
        if not d1 and not d2:
            log.debug(f"[{datetime.now()}] No data for {d} (maybe not published yet).")
            return
 
        inserted = upsert_day_two_tenors(collection, d, TENOR_1, TENOR_2, d1, d2)
        if inserted:
            log.debug(f"[{datetime.now()}] Inserted {d}")
        else:
            log.debug(f"[{datetime.now()}] Exists already, skipped {d}")
 
    except Exception as e:
        log.debug(f"[{datetime.now()}] ERROR {d}: {e}")


def smoke_test_scrape(test_date: Optional[str] = None) -> None:
    """Quick scrape sanity check without MongoDB writes."""
    if test_date is None:
        test_date = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")

    log.debug(f"Running scrape smoke test for {test_date}")
    for tenor in (TENOR_1, TENOR_2):
        try:
            data = fetch_day_for_tenor(test_date, tenor)
            print(pd.DataFrame(data))
            if not data:
                log.debug(f"[{tenor}] No data returned for {test_date}")
                continue

            volume_rows = len(data.get("volume", []))
            long_rows = len(data.get("long", []))
            short_rows = len(data.get("short", []))
            sample_broker = data["volume"][0]["broker"] if data.get("volume") else "n/a"

            log.debug(
                f"[{tenor}] OK | volume={volume_rows}, long={long_rows}, short={short_rows}, sample_broker={sample_broker}"
            )
        except Exception as e:
            log.debug(f"[{tenor}] ERROR during scrape test: {e}")
 
 
# backfill_days(4, collection_iron_brokers_positions)

if __name__ == "__main__":
    smoke_test_scrape()