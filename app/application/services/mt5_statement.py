"""Read closed trades from an MT5 account history report or a CSV file.

Supported:
• MT5 "Report" saved as HTML (Toolbox → History → right click → Report →
  HTML). MT5 writes these files in UTF-16; UTF-8 also works. The
  "Positions" section is read (one row per closed position).
• CSV with a header row. Recognised column names (case-insensitive):
  ticket/position/id, symbol, type/side/direction, volume/lots/size,
  open time/open_time/entry time, open price/entry price,
  close time/close_time/exit time, close price/exit price,
  commission, swap, profit/pnl, sl/stop loss, tp/take profit.

Nothing is guessed: rows that do not have a symbol, a buy/sell side, two
times and a profit are skipped and counted.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser

MAX_BYTES = 8 * 1024 * 1024
MAX_TRADES = 20_000

_DT = re.compile(
    r"^\s*(\d{4})[.\-/](\d{2})[.\-/](\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?\s*$"
)


class StatementError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ParsedTrade:
    ticket: str
    symbol: str
    side: str  # "buy" | "sell"
    volume: float
    open_time: datetime
    open_price: float
    close_time: datetime
    close_price: float
    sl: float | None
    tp: float | None
    commission: float
    swap: float
    profit: float

    @property
    def net(self) -> float:
        return round(self.profit + self.commission + self.swap, 2)


@dataclass(frozen=True, slots=True)
class ParseResult:
    trades: list[ParsedTrade]
    skipped: int
    account: str | None
    currency: str | None
    fmt: str


def parse_time(raw: str) -> datetime | None:
    m = _DT.match(raw or "")
    if not m:
        return None
    y, mo, d, h, mi, s = m.groups()
    try:
        # MT5 prints broker server time; stored as given, marked UTC for ordering.
        return datetime(
            int(y), int(mo), int(d), int(h), int(mi), int(s or 0), tzinfo=UTC
        )
    except ValueError:
        return None


def parse_num(raw: str | None) -> float | None:
    if raw is None:
        return None
    text = str(raw).strip().replace("\u00a0", "").replace(" ", "")
    if "/" in text:  # "0.10 / 0.10" volume cells
        text = text.split("/")[0]
    if text in {"", "-", "—"}:
        return None
    text = (
        text.replace(",", "")
        if re.search(r"\d,\d{3}", text)
        else text.replace(",", ".")
    )
    try:
        return float(text)
    except ValueError:
        return None


def _decode(data: bytes) -> str:
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16")
    if len(data) > 3 and data[1:2] == b"\x00" and data[3:4] == b"\x00":
        return data.decode("utf-16-le", errors="replace")
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


class _Rows(HTMLParser):
    """Collects table rows as lists of visible cell texts."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None
        self._hidden = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            cls = dict(attrs).get("class") or ""
            self._hidden = "hidden" in cls.split()
            self._cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._row is not None and self._cell is not None:
            if not self._hidden:
                self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
            self._hidden = False
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)


def _from_position_row(cells: list[str]) -> ParsedTrade | None:
    if len(cells) < 10:
        return None
    t1 = parse_time(cells[0])
    if t1 is None:
        return None
    side = cells[3].strip().lower()
    if side not in ("buy", "sell"):
        return None
    j = next((i for i in range(5, len(cells)) if parse_time(cells[i])), None)
    if j is None or j < 6:
        return None
    t2 = parse_time(cells[j])
    tail = [parse_num(c) for c in cells[j + 1 :]]
    tail_nums = [x for x in tail if x is not None]
    volume, open_price = parse_num(cells[4]), parse_num(cells[5])
    if t2 is None or volume is None or open_price is None or len(tail_nums) < 2:
        return None
    sl = parse_num(cells[j - 2]) if j - 2 > 5 else None
    tp = parse_num(cells[j - 1]) if j - 1 > 5 else None
    profit = tail_nums[-1]
    swap = tail_nums[-2] if len(tail_nums) >= 3 else 0.0
    commission = tail_nums[-3] if len(tail_nums) >= 4 else 0.0
    return ParsedTrade(
        ticket=cells[1].strip()[:40] or f"{cells[0]}-{cells[2]}",
        symbol=cells[2].strip().upper()[:24],
        side=side,
        volume=volume,
        open_time=t1,
        open_price=open_price,
        close_time=t2,
        close_price=tail_nums[0],
        sl=sl or None,
        tp=tp or None,
        commission=commission,
        swap=swap,
        profit=profit,
    )


def parse_html(text: str) -> ParseResult:
    p = _Rows()
    p.feed(text)
    trades: list[ParsedTrade] = []
    skipped = 0
    in_positions = False
    account = currency = None
    for row in p.rows:
        joined = " ".join(row).strip()
        low = joined.lower()
        if len(row) <= 2 and low in (
            "positions",
            "orders",
            "deals",
            "open positions",
            "working orders",
            "summary",
            "results",
        ):
            in_positions = low == "positions"
            continue
        if (
            row
            and row[0].strip().lower().startswith("account")
            and len(row) > 1
            and account is None
        ):
            account = row[1].strip()[:80]
            m = re.search(r"\b([A-Z]{3})\b", row[1])
            currency = m.group(1) if m else None
        if not in_positions or not row or parse_time(row[0]) is None:
            continue
        t = _from_position_row(row)
        if t is None:
            skipped += 1
        else:
            trades.append(t)
    return ParseResult(trades, skipped, account, currency, "mt5-html")


_ALIASES: dict[str, tuple[str, ...]] = {
    "ticket": ("ticket", "position", "id", "order", "trade id"),
    "symbol": ("symbol", "instrument", "item", "market"),
    "side": ("type", "side", "direction", "action"),
    "volume": ("volume", "lots", "size", "quantity", "lot"),
    "open_time": ("open time", "open_time", "entry time", "opened", "time open"),
    "open_price": ("open price", "open_price", "entry price", "entry"),
    "close_time": ("close time", "close_time", "exit time", "closed", "time close"),
    "close_price": ("close price", "close_price", "exit price", "exit"),
    "commission": ("commission", "commissions", "fee", "fees"),
    "swap": ("swap", "swaps", "rollover"),
    "profit": ("profit", "pnl", "p/l", "net profit", "result"),
    "sl": ("sl", "s/l", "stop loss", "stop"),
    "tp": ("tp", "t/p", "take profit", "target"),
}


def parse_csv(text: str) -> ParseResult:
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    header = next(reader, None)
    if not header:
        raise StatementError("The file is empty.")
    names = [h.strip().lower() for h in header]
    col: dict[str, int] = {}
    for key, aliases in _ALIASES.items():
        for i, n in enumerate(names):
            if n in aliases:
                col.setdefault(key, i)
    need = {"symbol", "side", "open_time", "close_time", "profit"}
    missing = need - col.keys()
    if missing:
        raise StatementError(
            "The CSV needs these columns: symbol, type, open time, close time, profit. "
            f"Missing: {', '.join(sorted(missing))}."
        )
    trades: list[ParsedTrade] = []
    skipped = 0
    for idx, row in enumerate(reader):

        def get(k: str, row: list[str] = row) -> str:
            i = col.get(k)
            return row[i] if i is not None and i < len(row) else ""

        side = get("side").strip().lower()
        side = (
            "buy"
            if side.startswith("b") or side == "long"
            else "sell" if side.startswith("s") or side == "short" else ""
        )
        t1, t2 = parse_time(get("open_time")), parse_time(get("close_time"))
        profit = parse_num(get("profit"))
        symbol = get("symbol").strip().upper()
        if not side or t1 is None or t2 is None or profit is None or not symbol:
            skipped += 1
            continue
        trades.append(
            ParsedTrade(
                ticket=(get("ticket").strip() or f"csv-{idx}")[:40],
                symbol=symbol[:24],
                side=side,
                volume=parse_num(get("volume")) or 0.0,
                open_time=t1,
                open_price=parse_num(get("open_price")) or 0.0,
                close_time=t2,
                close_price=parse_num(get("close_price")) or 0.0,
                sl=parse_num(get("sl")),
                tp=parse_num(get("tp")),
                commission=parse_num(get("commission")) or 0.0,
                swap=parse_num(get("swap")) or 0.0,
                profit=profit,
            )
        )
    return ParseResult(trades, skipped, None, None, "csv")


def parse_statement(data: bytes, filename: str = "") -> ParseResult:
    if not data:
        raise StatementError("The file is empty.")
    if len(data) > MAX_BYTES:
        raise StatementError("The file is larger than 8 MB.")
    text = _decode(data)
    is_html = (
        filename.lower().endswith((".htm", ".html")) or "<table" in text[:20000].lower()
    )
    result = parse_html(text) if is_html else parse_csv(text)
    if not result.trades:
        raise StatementError(
            "No closed trades were found. Export the MT5 history as a Report (HTML), "
            "or use a CSV with symbol, type, open time, close time and profit columns."
        )
    if len(result.trades) > MAX_TRADES:
        raise StatementError(f"The file has more than {MAX_TRADES:,} trades.")
    return result
