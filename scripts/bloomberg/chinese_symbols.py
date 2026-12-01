from enum import StrEnum

# Bloomberg ticker prefixes for Chinese futures contracts.
# Generic active contract format: {prefix}1 Comdty  (e.g. "CU1 Comdty")
# CFFEX equity-index futures use "Index" suffix; bond futures use "Comdty".


class ChineseExchange(StrEnum):
    SHFE = "SHFE"
    DCE = "DCE"
    ZCE = "ZCE"
    INE = "INE"
    CFFEX = "CFFEX"
    # GFEX = "GFEX"

class CommodityProduct:
    name: str
    prefix: str
    exchange: str
    future: bool
    option: bool
    max_rolling_tenor: int
    
# ---------------------------------------------------------------------------
# SHFE — Shanghai Futures Exchange (上海期货交易所)
# ---------------------------------------------------------------------------

SHFE = {
    # Metal
    "Copper":              "CU",   # 铜
    # "Bonded Copper":       "",   # 国际铜 (INE)
    "Aluminum":            "AA",   # 铝
    "Zinc":                "ZNA",   # 锌
    "Lead":                "PBL",   # 铅
    "Nickel":              "XII",   # 镍
    "Tin":                 "XOO",   # 锡
    "Aluminum Oxide":      "ANO",   # 氧化铝 alumina
    "Cast Aluminum Alloy": "ADS",   # 铝合金
    "Gold":                "AUA",   # 黄金
    "Silver":              "SAI",   # 白银
    "Steel Rebar":         "RBT",   # 螺纹钢
    "Steel Wire Rod":      "WRT",   # 线材
    "Hot Rolled Coil":     "ROC",   # 热轧卷板
    "Stainless Steel":     "ZST",   # 不锈钢
    
    # Energy
    # "Crude Oil":           "SC",   # 原油 (INE)
    # "Low Sulfur Fuel Oil": "LU",   # 低硫燃料油 (INE)
    "Fuel Oil":            "FO",   # 燃料油
    "Bitumen":             "BIT",   # 沥青

    # Chemical and Others
    # "Butadiene Rubber":    "BR",   # 丁二烯橡胶 (INE)
    "Natural Rubber":      "RT",   # 天然橡胶
    # "TSR 20":          "NR",   # 20号胶 (INE)
    "Woodpulp":            "KSP",   # 木浆
    "Offset Paper":        "OPL",   # 胶版纸
    # "Crude Palm Oil":      "",   # 棕榈油
}

# ---------------------------------------------------------------------------
# INE — Shanghai International Energy Exchange (上海国际能源交易中心)
# ---------------------------------------------------------------------------
INE = {
    "Bonded Copper":       "IBC",   # 国际铜
    "Crude Oil":           "SCP",   # 原油
    "Low Sulfur Fuel Oil": "SLS",   # 低硫燃料油
    "TSR 20":              "SRB",   # 20号胶
    "Butadiene Rubber":    "BDR",   # 丁二烯橡胶
}

# ---------------------------------------------------------------------------
# DCE — Dalian Commodity Exchange (大连商品交易所)
# ---------------------------------------------------------------------------
DCE = {
    # Agricultural products
    "Soybean No.1":        "AK",   # 黄大豆1号
    "Soybean No.2":        "BP",   # 黄大豆2号
    "Soybean Meal":        "AE",   # 豆粕
    "Soybean Oil":         "SH",  # 豆油
    "RBD Palm Olein":      "PAL",  # 棕榈油
    "Corn":                "AC",   # 玉米
    "Corn Starch":         "DCS",  # 玉米淀粉
    "Japonica Rice":       "DPR",  # 粳米 (Polished round grain rice)
    "Egg":                 "DCE",  # 鸡蛋
    "Live Hog":            "LHD",  # 生猪
    "Fibreboard":          "FRE",   # 纤维板
    "Blockboard":          "BLC",   # 大芯板
    "Log":                 "LGT",   # 原木
    
    # Ferrous Metallurgy
    "Coke":                "KEE",  # 焦炭
    "Coking Coal":         "JM",   # 焦煤
    "Iron Ore":            "IOE",  # 铁矿石
    
    # Energy and Chemical Industry
    "LLDPE":               "POL",  # 线型低密度聚乙烯
    "LLDPE MAF":           "",  # 线型低密度聚乙烯（中东）
    "PVC":                 "PVC",  # 聚氯乙烯
    "PVC MAF":             "",  # 聚氯乙烯（中东）
    "Polypropylene":       "PYL",  # 聚丙烯
    "Polypropylene MAF":   "",  # 聚丙烯（中东）
    "Ethylene Glycol":     "LGE",  # 乙二醇
    "Ethenylbenzene":      "SYR",  # 乙炔苯
    "LPG":                 "PGR",  # 液化石油气
    # "Styrene Monomer/Ethenylbenzene": "",
    "Benzene":             "BND",   # 苯
    
}

# ---------------------------------------------------------------------------
# ZCE — Zhengzhou Commodity Exchange (郑州商品交易所)
# ---------------------------------------------------------------------------
ZCE = {
    # Agriculture
    "Strong Gluten Wheat": "VN",   # 强麦
    "Common Wheat":        "VO",   # 普麦
    "Cotton":              "VV",   # 棉花
    "White Sugar":         "CB",   # 白糖,
    "Rapeseed Oil":        "ZRO",   # 菜籽油
    "Early Rice":          "IRI",   # 早稻
    "Rapeseed":            "ZRC",   # 油菜籽
    "Rapeseed Meal":       "ZRR",   # 菜籽粕
    "Japonica Rice":       "ZVB",   # 粳米
    "Late Indica Rice":    "IRL",   # 晚稻
    "Cotton Yarn":         "QCY",   # 棉纱
    "Apple":               "APW",   # 苹果
    "Dried Jujube":        "JCI",   # 红枣
    "Peanut Kernel":       "PKR",   # 花生仁

    # Non Agriculutre
    "PTA":                 "PT",   # 对苯二甲酸
    "Methanol":            "ZME",   # 甲醇
    "Glass":               "FGL",   # 玻璃
    "Thermal Coal":        "TRC",   # 动力煤
    "Ferrosilicon":        "IRE",   # 硅铁
    "Manganese Silicon":   "IMR",   # 锰硅
    "Urea":                "URI",   # 尿素
    "Soda Ash":            "ZSY",   # 纯碱
    "Polyester Staple":    "ZZP",   # 短纤
    "Paraxylene":          "PXL",   # 对二甲苯
    "Sodium Hydroxide":    "SHY",   # 烧碱
    "Polyethylene Terephthalate Resin For Bottles": "PRT",   # 瓶用聚酯树脂
    "Propylene":           "PLR",   # 丙烯
}


# ---------------------------------------------------------------------------
# CFFEX — China Financial Futures Exchange (中国金融期货交易所)
# Equity index futures: {prefix}1 Index   e.g. "IF1 Index"
# Treasury bond futures: {prefix}1 Comdty e.g. "T1 Comdty"
# ---------------------------------------------------------------------------
CFFEX = {
    "CSI 300 Index":       "IF",   # 沪深300指数
    "CSI 500 Index":       "IC",   # 中证500指数
    "SSE 50 Index":        "IH",   # 上证50指数
    "CSI 1000 Index":      "IM",   # 中证1000指数

    # "2Y Treasury Bond":    "TS",   # 2年期国债
    # "5Y Treasury Bond":    "TF",   # 5年期国债
    # "10Y Treasury Bond":   "T",    # 10年期国债
    # "30Y Treasury Bond":   "TL",   # 30年期国债
}

# ---------------------------------------------------------------------------
# GFEX — Guangzhou Futures Exchange (广州期货交易所)
# Bloomberg prefixes not confirmed yet ("SI"/"LC"/"PS" are Sina's codes, not
# Bloomberg's). Empty prefixes are skipped and listed as "not configured".
# ---------------------------------------------------------------------------
GFEX = {
    "Industrial Silicon":  "",   # 工业硅
    "Lithium Carbonate":   "",   # 碳酸锂
    "Polysilicon":         "",   # 多晶硅
}
