"""
Fetch fair value snapshot data for AA1 Comdty.

This script:
1) Discovers Bloomberg field mnemonics related to fair value snapshots
   using //blp/apiflds FieldSearchRequest.
2) Requests those fields for AA1 Comdty via ReferenceDataRequest.
3) Prints the results and writes them to fair_value_snapshot_AA1_Comdty.csv.
"""

from __future__ import annotations

from typing import Dict, List, Set

from tradelab.data.sources.bloomberg import BlapiWrapper


SECURITY = "AA1 Comdty"


def _discover_fvs_fields(bbg: BlapiWrapper) -> List[str]:
	"""
	Discover field mnemonics that likely correspond to fair value snapshots.

	Bloomberg does not expose a single canonical "all fair value snapshot fields"
	endpoint, so we run multiple field searches and then filter by mnemonic and
	description text.
	"""
	apiflds = bbg._ensure_service("//blp/apiflds")

	# Broaden search terms so we capture more candidates across naming variants.
	search_specs = [
		"fair value snapshot",
		"fair value",
		"fvs",
	]

	fields: Set[str] = set()
	for search_spec in search_specs:
		req = apiflds.createRequest("FieldSearchRequest")
		req.set("searchSpec", search_spec)
		req.set("exclude", "")
		req.set("returnFieldDocumentation", False)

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
					mn.startswith("FVS")
					or "fair value snapshot" in desc
					or "fair value" in desc
				):
					fields.add(mnemonic)

	return sorted(fields)


def _chunk(items: List[str], size: int) -> List[List[str]]:
	return [items[i : i + size] for i in range(0, len(items), size)]


def fetch_fair_value_snapshot(security: str = SECURITY) -> Dict[str, object]:
	"""Fetch and return fair value snapshot field values for a single security."""
	with BlapiWrapper() as bbg:
		fields = _discover_fvs_fields(bbg)
		if not fields:
			raise RuntimeError("No fair-value-snapshot-like fields were discovered.")

		# Keep request size moderate to avoid very large single requests.
		parts = _chunk(fields, size=50)

		values: Dict[str, object] = {}
		for part in parts:
			df = bbg.get_reference_data(security, part)
			if df.empty:
				continue

			row = df.loc[security]
			for field in part:
				if field in row.index:
					values[field] = row[field]

		return values


def main() -> None:
	values = fetch_fair_value_snapshot(SECURITY)
	if not values:
		print(f"No fair value snapshot values returned for {SECURITY}.")
		return

	print(f"Fair value snapshot values for {SECURITY} ({len(values)} fields):")
	for field in sorted(values):
		print(f"{field}: {values[field]}")


if __name__ == "__main__":
	main()
