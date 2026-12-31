"""Give a slot terminal a server list that knows the customer's broker.

``Config/servers.dat`` is MT5's list of broker servers. A freshly installed
terminal only knows a few, and a terminal that does not know the server never
opens a connection: no journal line, no rejection, and the Python API times out
(``-10005``). That is how a customer's Exness login waited for hours.

Order tried for a server: the list that last logged into it on this host, then
the broker's own list (``QuantForg-ServerList/lists/<broker>.dat``, taken from its
official MT5 installer), then the list prepared for QuantForg (every broker searched once in MT5), then the
other lists found on this host, largest (most brokers) first. A failed login
moves on to the next list. The file holds server names and addresses only, never
accounts or passwords; ``accounts.dat`` is not touched, and other terminals'
files are only read.
"""

from __future__ import annotations

import hashlib
import logging
import os
import shutil
from pathlib import Path

from services.mt5_worker_agent.paths import slot_root

logger = logging.getLogger("quantforg.mt5_worker_agent.server_list")

_NAME = "servers.dat"


def _key(server: str) -> str:
    return "".join((server or "").lower().split())


def _known_good(server: str) -> Path:
    digest = hashlib.sha256(_key(server).encode()).hexdigest()[:16]
    return slot_root() / "_server_lists" / f"{digest}.dat"


def _tried_file(server: str) -> Path:
    return _known_good(server).with_suffix(".tried")


def _tried(server: str) -> int:
    """How many lists failed so far. On disk: each login is its own process."""
    try:
        return int(_tried_file(server).read_text(encoding="ascii"))
    except (OSError, ValueError):
        return 0


def _prepared_list() -> Path:
    root = Path.home() / "QuantForg-ServerList" / "MetaTrader 5"
    return root / "Config" / _NAME


def _broker_lists() -> list[Path]:
    return sorted((Path.home() / "QuantForg-ServerList" / "lists").glob("*.dat"))


def _is_brokers_own(path: Path, server: str) -> bool:
    """``ic-markets.dat`` is IC Markets' own list for ``ICMarketsSC-MT5-3``."""
    broker = path.stem.lower().replace("-", "")
    return path.parent.name == "lists" and _key(server).startswith(broker)


def _host_lists() -> list[Path]:
    out: list[Path] = []
    explicit = (os.environ.get("QF_MT5_SERVER_LIST") or "").strip()
    if explicit:
        out.append(Path(explicit))
    out += _broker_lists()
    out.append(_prepared_list())
    roaming = (os.environ.get("APPDATA") or "").strip()
    if roaming:
        base = Path(roaming) / "MetaQuotes" / "Terminal"
        out += sorted(base.glob(f"*/config/{_NAME}"))
    out.append(Path(r"C:\QuantForgReader\MT5\Config") / _NAME)
    return out


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def candidates(server: str) -> list[Path]:
    """Distinct readable lists for ``server``, best first."""
    sized: list[tuple[int, Path]] = []
    for path in _host_lists():
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size > 0:
            sized.append((size, path))
    ordered = [p for _s, p in sorted(sized, key=lambda t: -t[0])]
    prepared = _prepared_list()
    if prepared in ordered:
        ordered.remove(prepared)
        ordered.insert(0, prepared)
    ordered.sort(key=lambda p: not _is_brokers_own(p, server))
    good = _known_good(server)
    if good.is_file():
        ordered.insert(0, good)
    seen: set[str] = set()
    out: list[Path] = []
    for path in ordered:
        try:
            digest = _digest(path)
        except OSError:
            continue
        if digest not in seen:
            seen.add(digest)
            out.append(path)
    return out


def _slot_list(terminal_exe: Path) -> Path:
    root = terminal_exe.parent
    cfg = root / "config"
    if (root / "Config").is_dir():
        cfg = root / "Config"
    return cfg / _NAME


def seed(terminal_exe: Path | str, server: str) -> str:
    """Install the next list to try. Call only while the slot is stopped.

    Returns the source used ("" when nothing was changed). Never raises.
    """
    try:
        lists = candidates(server)
        if not lists:
            return ""
        source = lists[_tried(server) % len(lists)]
        dest = _slot_list(Path(terminal_exe))
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not (dest.is_file() and _digest(dest) == _digest(source)):
            shutil.copyfile(source, dest)
        logger.info(
            "slot_server_list_seeded server=%s source=%s bytes=%s of=%s",
            server,
            source,
            source.stat().st_size,
            len(lists),
        )
        return str(source)
    except Exception:
        logger.exception("slot_server_list_seed_failed")
        return ""


def more_to_try(server: str) -> bool:
    """True while a list on this host has not been tried for ``server``."""
    return _tried(server) + 1 < len(candidates(server))


def record_result(terminal_exe: Path | str, server: str, *, reached: bool) -> None:
    """Remember the list that reached the broker, or move on to the next one."""
    try:
        good = _known_good(server)
        good.parent.mkdir(parents=True, exist_ok=True)
        if not reached:
            _tried_file(server).write_text(str(_tried(server) + 1), encoding="ascii")
            return
        _tried_file(server).unlink(missing_ok=True)
        source = _slot_list(Path(terminal_exe))
        if source.is_file():
            shutil.copyfile(source, good)
    except Exception:
        logger.exception("slot_server_list_save_failed")
