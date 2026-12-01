"""
Production-safe Bloomberg symbol checker for Chinese futures.

Features
--------
1) Given a futures prefix (e.g. AA), discover the live futures chain from the
   generic contract, validate each resolved contract, and output:
   - all valid rolling symbols (prefix1..prefixN), where N = chain length
   - all fixed-tenor contracts currently returned by the chain

2) Given a specific security (e.g. AAU26 Comdty), return identity / validation
   fields for that security.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

from tradelab.data.sources.bloomberg import BlapiWrapper
from symbol_constructor import SymbolConstructor


MONTH_CODES = "FGHJKMNQUVXZ"


@dataclass
class ContractInfo:
	security: str
	last_tradeable_dt: Optional[datetime]
	exch_code: Optional[str]
	id_exch_symbol: Optional[str]
	name: Optional[str]
	market_sector_des: Optional[str]
	security_typ: Optional[str]


class SymbolChecker:
	"""Validate futures symbols using Bloomberg futures chain + reference fields."""

	def __init__(self, bbg: Optional[BlapiWrapper] = None):
		self._external_bbg = bbg

	def _infer_suffix(self, prefix: str) -> str:
		return "Index" if prefix.upper() in {"IF", "IC", "IH", "IM"} else "Comdty"

	def _security_for_prefix(self, prefix: str) -> str:
		suffix = self._infer_suffix(prefix)
		return f"{prefix.upper()}1 {suffix}"

	def _build_reference_request(
		self,
		bbg: BlapiWrapper,
		securities: List[str],
		fields: List[str],
	):
		service = bbg._ensure_service("//blp/refdata")
		request = service.createRequest("ReferenceDataRequest")
		for sec in securities:
			request.append("securities", sec)
		for field in fields:
			request.append("fields", field)
		return request

	def _fetch_chain_entries(
		self,
		bbg: BlapiWrapper,
		generic_security: str,
		include_expired: bool = False,
		chain_start_date: Optional[str] = None,
	) -> List[Dict[str, object]]:
		"""
		Fetch FUT_CHAIN_LAST_TRADE_DATES and parse into list of rows with keys:
		- security (str)
		- last_tradeable_dt (datetime | None)
		"""
		req = self._build_reference_request(
			bbg,
			[generic_security],
			["FUT_CHAIN_LAST_TRADE_DATES"],
		)

		if include_expired:
			ov_elem = req.getElement("overrides")
			ov1 = ov_elem.appendElement()
			ov1.setElement("fieldId", "INCLUDE_EXPIRED_CONTRACTS")
			ov1.setElement("value", "Y")
			if chain_start_date:
				ov2 = ov_elem.appendElement()
				ov2.setElement("fieldId", "CHAIN_DATE")
				ov2.setElement("value", chain_start_date)

		messages = bbg._send_and_collect(req)

		entries: List[Dict[str, object]] = []
		for msg in messages:
			if not msg.hasElement("securityData"):
				continue
			sec_data_arr = msg.getElement("securityData")
			for i in range(sec_data_arr.numValues()):
				sec_data = sec_data_arr.getValueAsElement(i)
				if sec_data.hasElement("securityError"):
					continue
				if not sec_data.hasElement("fieldData"):
					continue
				fdata = sec_data.getElement("fieldData")
				if not fdata.hasElement("FUT_CHAIN_LAST_TRADE_DATES"):
					continue

				chain_array = fdata.getElement("FUT_CHAIN_LAST_TRADE_DATES")
				for j in range(chain_array.numValues()):
					row = chain_array.getValueAsElement(j)
					security = self._extract_chain_security(row)
					last_tradeable_dt = self._extract_chain_last_trade_date(row)
					if security:
						entries.append({
							"security": security,
							"last_tradeable_dt": last_tradeable_dt,
						})

		return entries

	def _extract_chain_security(self, row) -> Optional[str]:
		candidates = (
			"Security Description",
			"Security",
			"Ticker",
			"Ticker and Exchange Code",
			"Contract Ticker",
		)
		for name in candidates:
			if row.hasElement(name):
				val = row.getElementAsString(name).strip()
				if val:
					return val

		# Fallback: scan sub-elements for something that looks like a BBG ticker.
		for k in range(row.numElements()):
			el = row.getElement(k)
			try:
				val = str(el.getValue()).strip()
			except Exception:
				continue
			if val.endswith(" Comdty") or val.endswith(" Index"):
				return val
		return None

	def _extract_chain_last_trade_date(self, row) -> Optional[datetime]:
		date_field_candidates = (
			"Last Tradeable Date",
			"Last Tradeable Dt",
			"Last Trade Date",
		)
		for name in date_field_candidates:
			if row.hasElement(name):
				try:
					return row.getElementAsDatetime(name)
				except Exception:
					return None

		for k in range(row.numElements()):
			el = row.getElement(k)
			nm = str(el.name())
			if "Last Trade" not in nm:
				continue
			try:
				return el.getValueAsDatetime()
			except Exception:
				return None
		return None

	def _is_fixed_tenor(self, security: str, prefix: str, suffix: str) -> bool:
		pattern = rf"^{re.escape(prefix)}[{MONTH_CODES}]\d{{1,2}}\s+{re.escape(suffix)}$"
		return bool(re.match(pattern, security, flags=re.IGNORECASE))

	def _validate_contracts(self, bbg: BlapiWrapper, securities: List[str]) -> List[ContractInfo]:
		if not securities:
			return []

		fields = [
			"EXCH_CODE",
			"ID_EXCH_SYMBOL",
			"NAME",
			"MARKET_SECTOR_DES",
			"SECURITY_TYP",
		]
		df = bbg.get_reference_data(securities, fields)

		out: List[ContractInfo] = []
		for security in securities:
			if security not in df.index:
				out.append(
					ContractInfo(
						security=security,
						last_tradeable_dt=None,
						exch_code=None,
						id_exch_symbol=None,
						name=None,
						market_sector_des=None,
						security_typ=None,
					)
				)
				continue

			row = df.loc[security]
			out.append(
				ContractInfo(
					security=security,
					last_tradeable_dt=None,
					exch_code=row.get("EXCH_CODE"),
					id_exch_symbol=row.get("ID_EXCH_SYMBOL"),
					name=row.get("NAME"),
					market_sector_des=row.get("MARKET_SECTOR_DES"),
					security_typ=row.get("SECURITY_TYP"),
				)
			)
		return out

	def check_prefix(
		self,
		prefix: str,
		include_expired: bool = False,
		chain_start_date: Optional[str] = None,
	) -> Dict[str, object]:
		"""
		For a prefix (e.g. AA), return:
		- rolling_symbols: all valid rolling symbols inferred from chain length
		- fixed_tenors: all fixed-tenor contracts from chain
		- validated_contracts: identity fields for each fixed-tenor contract
		"""
		generic = self._security_for_prefix(prefix)
		constructor = SymbolConstructor(prefix)
		suffix = constructor.suffix

		if self._external_bbg is not None:
			bbg = self._external_bbg
			rows = self._fetch_chain_entries(bbg, generic, include_expired, chain_start_date)
			fixed = self._dedupe(
				[r["security"] for r in rows if self._is_fixed_tenor(str(r["security"]), prefix.upper(), suffix)]
			)
			validated = self._validate_contracts(bbg, fixed)
			self._attach_last_trade_dates(validated, rows)
			rolling = constructor.rolling_tenors(len(fixed)) if fixed else []
			return {
				"generic_security": generic,
				"rolling_symbols": rolling,
				"fixed_tenors": fixed,
				"validated_contracts": [self._as_dict(c) for c in validated],
			}

		with BlapiWrapper() as bbg:
			rows = self._fetch_chain_entries(bbg, generic, include_expired, chain_start_date)
			fixed = self._dedupe(
				[r["security"] for r in rows if self._is_fixed_tenor(str(r["security"]), prefix.upper(), suffix)]
			)
			validated = self._validate_contracts(bbg, fixed)
			self._attach_last_trade_dates(validated, rows)
			rolling = constructor.rolling_tenors(len(fixed)) if fixed else []
			return {
				"generic_security": generic,
				"rolling_symbols": rolling,
				"fixed_tenors": fixed,
				"validated_contracts": [self._as_dict(c) for c in validated],
			}

	def security_info(self, security: str) -> Dict[str, object]:
		"""Return identity and classification fields for one explicit security."""
		fields = [
			"EXCH_CODE",
			"ID_EXCH_SYMBOL",
			"NAME",
			"MARKET_SECTOR_DES",
			"SECURITY_TYP",
			"LAST_TRADEABLE_DT",
			"FUT_FIRST_TRADE_DT",
			"FUT_NOTICE_FIRST",
			"FUT_CONT_SIZE",
			"FUT_VAL_PT",
			"FUT_TICK_SIZE",
			"QUOTED_CRNCY",
		]

		if self._external_bbg is not None:
			df = self._external_bbg.get_reference_data(security, fields)
		else:
			with BlapiWrapper() as bbg:
				df = bbg.get_reference_data(security, fields)

		if df.empty or security not in df.index:
			return {"security": security, "found": False}

		row = df.loc[security]
		out = {"security": security, "found": True}
		for f in fields:
			out[f] = row.get(f)
		return out

	@staticmethod
	def _dedupe(items: List[str]) -> List[str]:
		seen = set()
		out = []
		for item in items:
			if item in seen:
				continue
			seen.add(item)
			out.append(item)
		return out

	@staticmethod
	def _as_dict(c: ContractInfo) -> Dict[str, object]:
		return {
			"security": c.security,
			"last_tradeable_dt": c.last_tradeable_dt,
			"exch_code": c.exch_code,
			"id_exch_symbol": c.id_exch_symbol,
			"name": c.name,
			"market_sector_des": c.market_sector_des,
			"security_typ": c.security_typ,
		}

	@staticmethod
	def _attach_last_trade_dates(validated: List[ContractInfo], rows: List[Dict[str, object]]) -> None:
		date_by_sec: Dict[str, Optional[datetime]] = {}
		for r in rows:
			sec = str(r.get("security"))
			if sec not in date_by_sec:
				date_by_sec[sec] = r.get("last_tradeable_dt")
		for c in validated:
			c.last_tradeable_dt = date_by_sec.get(c.security)


def _print_prefix_result(prefix: str, result: Dict[str, object]) -> None:
	print(f"Prefix: {prefix.upper()}")
	print(f"Generic used for chain: {result['generic_security']}")
	print()

	rolling = result.get("rolling_symbols", [])
	print(f"Rolling symbols ({len(rolling)}):")
	for sym in rolling:
		print(f"  {sym}")

	fixed = result.get("fixed_tenors", [])
	print()
	print(f"Fixed tenors traded ({len(fixed)}):")
	for sym in fixed:
		print(f"  {sym}")

	validated = result.get("validated_contracts", [])
	print()
	print("Validated contract details:")
	for row in validated:
		print(
			f"  {row['security']} | EXCH_CODE={row['exch_code']} | "
			f"ID_EXCH_SYMBOL={row['id_exch_symbol']} | NAME={row['name']} | "
			f"LAST_TRADEABLE_DT={row['last_tradeable_dt']}"
		)


def _print_security_result(result: Dict[str, object]) -> None:
	print(f"Security: {result['security']}")
	print(f"Found: {result['found']}")
	if not result.get("found"):
		return

	for k, v in result.items():
		if k in {"security", "found"}:
			continue
		print(f"{k}: {v}")


def _build_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(description="Bloomberg futures symbol checker")
	group = parser.add_mutually_exclusive_group(required=True)
	group.add_argument("--prefix", type=str, help="Futures prefix, e.g. AA")
	group.add_argument("--security", type=str, help="Full BBG security, e.g. AAU26 Comdty")
	parser.add_argument(
		"--include-expired",
		action="store_true",
		help="Include expired contracts in chain query",
	)
	parser.add_argument(
		"--chain-start-date",
		type=str,
		default=None,
		help="Used with --include-expired, format YYYYMMDD",
	)
	return parser


def main() -> None:
	args = _build_parser().parse_args()
	checker = SymbolChecker()

	if args.prefix:
		res = checker.check_prefix(
			prefix=args.prefix,
			include_expired=args.include_expired,
			chain_start_date=args.chain_start_date,
		)
		_print_prefix_result(args.prefix, res)
		return

	res = checker.security_info(args.security)
	_print_security_result(res)


if __name__ == "__main__":
	main()
