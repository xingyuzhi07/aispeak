from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.cost_report import load_rates, price_usage


def test_cost_requires_fully_confirmed_rates(tmp_path: Path) -> None:
    rates_file = tmp_path / "rates.csv"
    rates_file.write_text(
        "provider,event_type,unit,unit_price,currency,effective_from,source,confirmed_by,notes\n"
        "deepseek,analysis,input_tokens,0.001,CNY,2026-12-17,invoice,reviewer,\n",
        encoding="utf-8",
    )
    rates = load_rates(rates_file)
    assert price_usage("deepseek", "analysis", "input_tokens", 100, rates) == (Decimal("0.1"), "CNY", "invoice")
    assert price_usage("deepseek", "analysis", "output_tokens", 100, rates) is None
    assert price_usage("moss", "realtime", "milliseconds", 1000, rates) is None
