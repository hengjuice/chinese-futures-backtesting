"""
Bloomberg field discovery helpers for Chinese futures.

This module provides a practical way to collect a broad set of fields that are
relevant to Chinese futures contracts, including:
- market data fields such as PX_*, OPEN_INT, VOLUME
- futures metadata fields such as FUT_*
- fair-value-related fields such as FAIR_VALUE_* and timestamped snapshot fields

It can optionally use Bloomberg's field search service to discover extra fields
matching common futures-related search terms.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Set

from tradelab.data.sources.bloomberg import BlapiWrapper
from tradelab.data.sources.bloomberg.fields import FIELD_BUNDLES


DEFAULT_CHINESE_FUTURES_SEARCH_TERMS = [
	"futures",
	"future",
	"fut",
	"fair value",
	"fair value snapshot",
	"open interest",
	"volume",
	"price",
]


def _chunk(items: Sequence[str], size: int) -> List[List[str]]:
	return [list(items[i : i + size]) for i in range(0, len(items), size)]


def _add_fields_by_prefix(out: Set[str], field_names: Iterable[str], prefixes: Sequence[str]) -> None:
	for field in field_names:
		upper = field.upper()
		if any(upper.startswith(prefix) for prefix in prefixes):
			out.add(field)

def _discover_apiflds_matches(bbg: BlapiWrapper, search_terms: Sequence[str]) -> Set[str]:
	"""Use //blp/apiflds to discover additional candidate field mnemonics."""
	out: Set[str] = set()
	apiflds = bbg._ensure_service("//blp/apiflds")

	for term in search_terms:
		req = apiflds.createRequest("FieldSearchRequest")
		req.set("searchSpec", term)
		# req.set("exclude", "")
		req.set("returnFieldDocumentation", True)

		messages = bbg._send_and_collect(req)
		for msg in messages:
			if not msg.hasElement("fieldData"):
				continue
			arr = msg.getElement("fieldData")
			for i in range(arr.numValues()):
				field_data = arr.getValueAsElement(i)
				field_info = field_data.getElement("fieldInfo")
				mnemonic = field_info.getElementAsString("mnemonic")
				description = field_info.getElementAsString("description")
				mn = mnemonic.upper()
				desc = description.lower()

				if (
					mn.startswith("PX_")
					or mn.startswith("FUT_")
					or mn.startswith("FAIR_VALUE")
					or mn.startswith("OPEN_INT")
					or mn.startswith("VOLUME")
					or "fair value" in desc
					or "futures" in desc
					or "open interest" in desc
					or "volume" in desc
				):
					out.add(mnemonic)

	return out


def get_chinese_futures_fields(
	bbg: Optional[BlapiWrapper] = None,
	search_terms: Sequence[str] = DEFAULT_CHINESE_FUTURES_SEARCH_TERMS,
	include_field_search: bool = True,
	include_bundles: Sequence[str] = ("market_data", "px", "fair_value", "fair_value_snapshot"),
	) -> List[str]:
	"""
	Return a broad set of Bloomberg field mnemonics relevant to Chinese futures.

	The result is built from:
	- curated bundles in blapi.fields
	- optional Bloomberg field search discovery via //blp/apiflds

	Args:
		bbg: Optional open BlapiWrapper. If omitted, the function opens and closes
		     its own session.
		search_terms: Field search terms used when include_field_search is True.
		include_field_search: If True, query Bloomberg's field master for extra
		                      matching field mnemonics.
		include_bundles: Names from tradelab.data.sources.bloomberg.fields.FIELD_BUNDLES to seed the result.

	Returns:
		Sorted list of unique field mnemonics.
	"""
	seed: Set[str] = set()
	for bundle_name in include_bundles:
		seed.update(FIELD_BUNDLES.get(bundle_name, []))

	# Chinese-futures-relevant metadata and chain fields that are useful even if
	# they do not appear in the generic bundles.
	seed.update(
		[
			"EXCH_CODE",
			"ID_EXCH_SYMBOL",
			"NAME",
			"MARKET_SECTOR_DES",
			"SECURITY_TYP",
			"FUT_CHAIN_LAST_TRADE_DATES",
			"FUT_FIRST_TRADE_DT",
			"FUT_NOTICE_FIRST",
			"LAST_TRADEABLE_DT",
			"LAST_TRADEABLE_DT_1",
			"QUOTED_CRNCY",
			"FUT_CONT_SIZE",
			"FUT_VAL_PT",
			"FUT_TICK_SIZE",
		]
	)

	# Common generic futures variants worth probing.
	_add_fields_by_prefix(seed, seed, ("PX_", "FUT_", "FAIR_VALUE", "OPEN_INT", "VOLUME"))

	if include_field_search:
		if bbg is not None:
			seed.update(_discover_apiflds_matches(bbg, search_terms))
		else:
			with BlapiWrapper() as live_bbg:
				seed.update(_discover_apiflds_matches(live_bbg, search_terms))

	return sorted(seed)


def get_chinese_futures_fields_by_prefix(prefix: str) -> List[str]:
	"""
	Backwards-compatible convenience wrapper.

	This returns the broad field set for a Chinese futures product prefix, but it
	does not require Bloomberg connectivity if you only want the curated defaults.
	"""
	return get_chinese_futures_fields()


__all__ = [
	"DEFAULT_CHINESE_FUTURES_SEARCH_TERMS",
	"get_chinese_futures_fields",
	"get_chinese_futures_fields_by_prefix",
]
