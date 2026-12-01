"""
Common Bloomberg field bundles used by this project.

These are curated defaults for request construction. Depending on asset class,
exchange, and entitlements, some fields may be unavailable for a given security.
"""

from __future__ import annotations


def _generate_fair_value_snapshot_fields_30m() -> list[str]:
	"""Generate FAIR_VALUE_SNAPSHOT_AT_HHMM fields from 0000 to 2330."""
	fields: list[str] = []
	for hour in range(24):
		for minute in (0, 30):
			fields.append(f"FAIR_VALUE_SNAPSHOT_AT_{hour:02d}{minute:02d}")
	return fields


# Core market data / pricing fields
MARKET_DATA_FIELDS = [
	"PX_OPEN",
	"PX_HIGH",
	"PX_LOW",
	"PX_LAST",
	"PX_CLOSE",
	"PX_SETTLE",
	"PX_BID",
	"PX_ASK",
	"PX_MID",
	"PX_YEST_CLOSE",
	"PX_PREV_CLOSE",
	"OPEN",
	"HIGH",
	"LOW",
	"LAST_PRICE",
	"BID",
	"ASK",
	"BID_SIZE",
	"ASK_SIZE",
	"OPEN_INT",
	"OPEN_INT_1D_CHG",
	"VOLUME",
	"PX_VOLUME",
	"TURNOVER",
	"VWAP",
	"NUM_TRADES",
]


# Common PX_* subset for convenience when only price-style fields are needed
PX_FIELDS = [
	"PX_OPEN",
	"PX_HIGH",
	"PX_LOW",
	"PX_LAST",
	"PX_CLOSE",
	"PX_SETTLE",
	"PX_BID",
	"PX_ASK",
	"PX_MID",
	"PX_YEST_CLOSE",
	"PX_PREV_CLOSE",
	"PX_VOLUME",
]


# Fair value fields (common, plus FAIR_VALUE_* variants)
FAIR_VALUE_FIELDS = [
	"FAIR_VALUE",
	"FAIR_VALUE_HIGH",
	"FAIR_VALUE_LOW",
	"FAIR_VALUE_MID",
	"FAIR_VALUE_BID",
	"FAIR_VALUE_ASK",
	"FAIR_VALUE_CLOSE",
	"FAIR_VALUE_OPEN",
	"FAIR_VALUE_PX",
	"FAIR_VALUE_CHANGE",
	"FAIR_VALUE_PCT_CHG",
	"FAIR_VALUE_SPREAD",
	"FAIR_VALUE_PREMIUM",
	"FAIR_VALUE_DISCOUNT",
	"FUT_THEORETICAL_VALUE",
	"IMPLIED_SPOT",
	"IMPLIED_FORWARD",
]


FAIR_VALUE_SNAPSHOT_FIELDS = _generate_fair_value_snapshot_fields_30m()


# Full fair-value bundle including timestamped snapshot fields.
FAIR_VALUE_ALL_FIELDS = FAIR_VALUE_FIELDS + FAIR_VALUE_SNAPSHOT_FIELDS


# Convenience mapping for downstream code that picks field bundles by name
FIELD_BUNDLES = {
	"market_data": MARKET_DATA_FIELDS,
	"px": PX_FIELDS,
	"fair_value": FAIR_VALUE_ALL_FIELDS,
	"fair_value_snapshot": FAIR_VALUE_SNAPSHOT_FIELDS,
}


__all__ = [
	"MARKET_DATA_FIELDS",
	"PX_FIELDS",
	"FAIR_VALUE_FIELDS",
	"FAIR_VALUE_SNAPSHOT_FIELDS",
	"FAIR_VALUE_ALL_FIELDS",
	"FIELD_BUNDLES",
]

