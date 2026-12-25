# QuantForg MT5 reader (free direct connection)

Lets customers connect MT5 with broker, server, login and investor password,
with no per-account fee. QuantForg's own MT5 terminal logs into each account
in turn and reads balance, equity, open positions and the full deal history.
Read-only: it never sends orders.

## Setup (once)
1. A Windows machine that stays on (a small Windows VPS or an always-on PC).
2. Install Python 3.12 and a MetaTrader 5 terminal. A portable copy in
   `C:\QuantForgReader\MT5` works best (copy the MT5 folder, start once with `/portable`).
3. On Railway, add the variable `QF_READER_TOKEN` with a long random value
   (32+ characters). Use the same value below.
4. PowerShell as Administrator, in this folder:
   `./install.ps1 -ReaderToken "<the same value>"`

Customers then see "Log in" in Link an account. Accounts are read about once a
minute; one terminal handles dozens of accounts.
