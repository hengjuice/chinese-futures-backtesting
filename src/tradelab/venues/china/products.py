"""Products listed on the Chinese futures exchanges.

To add a product, add its Sina code and English name under its exchange.
Delisted products stay listed so their history still loads.
"""

from __future__ import annotations

# Standard futures month codes (F=Jan ... Z=Dec)
MONTH_CODES: dict[str, int] = {
    "F": 1, "G": 2, "H": 3, "J": 4, "K": 5, "M": 6,
    "N": 7, "Q": 8, "U": 9, "V": 10, "X": 11, "Z": 12,
}

# Product code -> English product name, grouped by exchange.
# Includes some delisted products so historical bars don't silently drop.
EXCHANGES: dict[str, dict[str, str]] = {
    "DCE": {
        "A": "Soybean No.1", "B": "Soybean No.2", "M": "Soybean Meal",
        "Y": "Soybean Oil", "P": "Palm Oil", "C": "Corn", "CS": "Corn Starch",
        "JD": "Egg", "L": "LLDPE", "V": "PVC", "PP": "Polypropylene",
        "J": "Coke", "JM": "Coking Coal", "I": "Iron Ore",
        "EG": "Ethylene Glycol", "EB": "Styrene", "PG": "LPG",
        "LH": "Live Hog", "RR": "Japonica Rice", "FB": "Fiberboard",
        "BB": "Plywood",
    },
    "ZCE": {
        "CF": "Cotton", "SR": "Sugar", "TA": "PTA", "OI": "Rapeseed Oil",
        "MA": "Methanol", "FG": "Glass", "RM": "Rapeseed Meal",
        "SF": "Ferrosilicon", "SM": "Manganese Silicon", "CY": "Cotton Yarn",
        "ZC": "Thermal Coal", "AP": "Apple", "CJ": "Red Date",
        "UR": "Urea", "SA": "Soda Ash", "PF": "PTA Short Fiber",
        "PK": "Peanut", "RS": "Rapeseed", "WH": "Strong Wheat",
        "JR": "Japonica Rice", "LR": "Late Indica Rice", "PM": "Common Wheat",
        "RI": "Early Indica Rice", "SH": "Caustic Soda",
    },
    "SHFE": {
        "CU": "Copper", "AL": "Aluminum", "ZN": "Zinc", "PB": "Lead",
        "NI": "Nickel", "SN": "Tin", "AU": "Gold", "AG": "Silver",
        "RB": "Steel Rebar", "HC": "Hot-rolled Coil", "WR": "Wire Rod",
        "SS": "Stainless Steel", "FU": "Fuel Oil", "BU": "Bitumen",
        "RU": "Natural Rubber", "SP": "Paper Pulp", "AO": "Alumina",
        "BR": "Butadiene Rubber",
    },
    "INE": {
        "SC": "Crude Oil", "LU": "Low-Sulfur Fuel Oil", "NR": "TSR20 Rubber",
        "BC": "Intl Copper", "EC": "Container Shipping Index",
    },
    "GFEX": {
        "SI": "Industrial Silicon", "LC": "Lithium Carbonate",
        "PS": "Polysilicon",
    },
    "CFFEX": {
        "IF": "CSI 300 Index", "IH": "SSE 50 Index", "IC": "CSI 500 Index",
        "IM": "CSI 1000 Index", "TS": "2-Year Treasury Bond", "TF": "5-Year Treasury Bond",
        "T": "10-Year Treasury Bond", "TL": "30-Year Treasury Bond",
    },
}
