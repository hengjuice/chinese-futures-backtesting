"""
Build an Excel summary of Chinese futures products using SymbolChecker.

Each row in the main sheet corresponds to one product prefix from
`chinese_symbols.py`. For each prefix, the script:
1) queries Bloomberg via SymbolChecker,
2) derives the valid rolling symbols from the live chain,
3) captures the fixed-tenor contracts currently traded,
4) stores the validated identity fields for each contract.

The workbook includes:
- `product_summary`: one row per product
- `contract_details`: one row per validated contract
"""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import pandas as pd

from chinese_symbols import CFFEX, DCE, GFEX, INE, SHFE, ZCE
from symbol_checker import SymbolChecker


OUTPUT_FILE = Path(__file__).with_name("chinese_futures_info.xlsx")


def _iter_products() -> Iterable[Tuple[str, str, str]]:
	"""Yield (exchange, product_name, prefix) tuples for all configured products."""
	for exchange, mapping in (
		("SHFE", SHFE),
		("DCE", DCE),
		("ZCE", ZCE),
		("INE", INE),
		("CFFEX", CFFEX),
		("GFEX", GFEX),
	):
		for product_name, prefix in mapping.items():
			yield exchange, product_name, prefix


def _join_list(values: List[str]) -> str:
	return " | ".join(values)


def _normalize_contract(row: Dict[str, object]) -> Dict[str, object]:
	"""Convert a contract row into plain JSON-/Excel-friendly values."""
	out = dict(row)
	for key, value in list(out.items()):
		if is_dataclass(value):
			out[key] = asdict(value)
		elif hasattr(value, "isoformat"):
			try:
				out[key] = value.isoformat()
			except Exception:
				out[key] = str(value)
		elif value is None:
			out[key] = None
	return out


def build_futures_workbook(output_file: Path = OUTPUT_FILE) -> Path:
	"""Run symbol checks for all configured Chinese futures products."""
	checker = SymbolChecker()

	summary_rows: List[Dict[str, object]] = []
	contract_rows: List[Dict[str, object]] = []
	failed_rows: List[Dict[str, object]] = []

	for exchange, product_name, prefix in _iter_products():
		if not prefix:
			failed_rows.append(
				{
					"exchange": exchange,
					"product_name": product_name,
					"prefix": prefix,
					"error": "no Bloomberg prefix configured in chinese_symbols.py",
				}
			)
			continue
		try:
			result = checker.check_prefix(prefix)
		except Exception as exc:
			failed_rows.append(
				{
					"exchange": exchange,
					"product_name": product_name,
					"prefix": prefix,
					"error": str(exc),
				}
			)
			continue

		validated_contracts = result.get("validated_contracts", [])
		rolling_symbols = result.get("rolling_symbols", [])
		fixed_tenors = result.get("fixed_tenors", [])

		summary_rows.append(
			{
				"exchange": exchange,
				"product_name": product_name,
				"prefix": prefix,
				"generic_security": result.get("generic_security"),
				"rolling_count": len(rolling_symbols),
				"rolling_symbols": _join_list(rolling_symbols),
				"fixed_count": len(fixed_tenors),
				"fixed_tenors": _join_list(fixed_tenors),
				"first_fixed_tenor": fixed_tenors[0] if fixed_tenors else None,
				"last_fixed_tenor": fixed_tenors[-1] if fixed_tenors else None,
				"validated_contracts_count": len(validated_contracts),
				"status": "ok",
			}
		)

		for contract in validated_contracts:
			row = _normalize_contract(contract)
			row.update(
				{
					"exchange": exchange,
					"product_name": product_name,
					"prefix": prefix,
				}
			)
			contract_rows.append(row)

	if failed_rows:
		for row in failed_rows:
			summary_rows.append(
				{
					"exchange": row["exchange"],
					"product_name": row["product_name"],
					"prefix": row["prefix"],
					"generic_security": None,
					"rolling_count": None,
					"rolling_symbols": None,
					"fixed_count": None,
					"fixed_tenors": None,
					"first_fixed_tenor": None,
					"last_fixed_tenor": None,
					"validated_contracts_count": None,
					"status": f"error: {row['error']}",
				}
			)

	summary_df = pd.DataFrame(summary_rows).sort_values(["exchange", "product_name"]).reset_index(drop=True)
	contract_df = pd.DataFrame(contract_rows)
	if not contract_df.empty:
		contract_df = contract_df.sort_values(["exchange", "product_name", "security"]).reset_index(drop=True)

	with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
		summary_df.to_excel(writer, sheet_name="product_summary", index=False)
		contract_df.to_excel(writer, sheet_name="contract_details", index=False)

	return output_file


def main() -> None:
	output_path = build_futures_workbook()
	print(f"Wrote futures workbook to {output_path}")


if __name__ == "__main__":
	main()
