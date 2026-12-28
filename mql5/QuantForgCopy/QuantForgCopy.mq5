//+------------------------------------------------------------------+
//| QuantForg Copy (MQL5)                                            |
//| Copies the QuantForg robot's XAUUSD trades into THIS account.    |
//| Orders are placed by this EA, on your own terminal, sized from   |
//| your own risk settings on quantforg.com. QuantForg never sees    |
//| your trading password.                                           |
//|                                                                  |
//| Setup:                                                           |
//| 1. Tools > Options > Expert Advisors: tick "Allow algorithmic    |
//|    trading" and "Allow WebRequest for listed URL", and add the   |
//|    server below (InpServer).                                     |
//| 2. Open an XAUUSD (gold) chart, attach this EA, paste your Copy  |
//|    key (quantforg.com > Copy trading).                           |
//| 3. Keep the terminal running (a VPS works best).                 |
//|                                                                  |
//| Trading carries risk of loss. Copying does not promise profit.   |
//+------------------------------------------------------------------+
#property copyright "QuantForg"
#property link      "https://www.quantforg.com"
#property version   "1.00"
#property description "Copies QuantForg robot gold trades with your own risk limits. Trading carries risk of loss."
#property strict

#include <Trade/Trade.mqh>

input string InpKey         = "";   // Copy key (starts with qfcp_)
input string InpServer      = "https://quantforg-production-a5773849.up.railway.app"; // QuantForg API server
input string InpSymbol      = "";   // Broker gold symbol (empty = this chart's symbol)
input int    InpIntervalSec = 5;    // Seconds between checks (3-60)
input int    InpMaxSpreadPts = 0;   // Skip entries when spread is above this, in points (0 = off)
input ulong  InpMagic       = 5150777;

#define EA_VERSION "1.00"

CTrade   trade;
string   g_symbol     = "";
string   g_status     = "Starting";
string   g_report     = "";
int      g_failures   = 0;
int      g_dayKey     = -1;
double   g_dayStartEq = 0.0;
ulong    g_modTicket[50];
datetime g_modFailAt[50];
int      g_modNext    = 0;

// Settings from the server
bool   g_tradeAllowed = false;
string g_reason       = "";
string g_message      = "";
double g_riskPct      = 1.0;
double g_maxLot       = 1.0;
double g_dailyLossPct = 5.0;
int    g_maxAgeS      = 600;

//+------------------------------------------------------------------+
string JsonEscape(const string s)
{
   string out = "";
   int n = StringLen(s);
   for(int i = 0; i < n; i++)
   {
      ushort c = StringGetCharacter(s, i);
      if(c == '"')       out += "\\\"";
      else if(c == '\\') out += "\\\\";
      else if(c < 32)    continue;
      else               out += ShortToString(c);
   }
   return out;
}

string TradeModeText()
{
   long mode = AccountInfoInteger(ACCOUNT_TRADE_MODE);
   if(mode == ACCOUNT_TRADE_MODE_DEMO)    return "demo";
   if(mode == ACCOUNT_TRADE_MODE_CONTEST) return "contest";
   if(mode == ACCOUNT_TRADE_MODE_REAL)    return "real";
   return "unknown";
}

bool IsGoldSymbol(const string s)
{
   string u = s;
   StringToUpper(u);
   return (StringFind(u, "XAU") >= 0 || StringFind(u, "GOLD") >= 0);
}

string BaseUrl()
{
   string base = InpServer;
   while(StringLen(base) > 0 && StringSubstr(base, StringLen(base) - 1) == "/")
      base = StringSubstr(base, 0, StringLen(base) - 1);
   return base + "/api/v1/copy/ea";
}

// Returns HTTP status; body in `response`.
int Http(const string path, const string body, const string contentType, string &response)
{
   char data[];
   char result[];
   string resultHeaders;
   int len = StringToCharArray(body, data, 0, WHOLE_ARRAY, CP_UTF8);
   if(len > 0) ArrayResize(data, len - 1); // drop the trailing zero
   string headers = "Content-Type: " + contentType + "\r\nX-QF-Copy: " + InpKey + "\r\n";
   ResetLastError();
   int code = WebRequest("POST", BaseUrl() + path, headers, 10000, data, result, resultHeaders);
   response = CharArrayToString(result, 0, WHOLE_ARRAY, CP_UTF8);
   if(code == -1)
   {
      int err = GetLastError();
      if(err == 4014)
         g_status = "Add " + InpServer + " to Tools > Options > Expert Advisors > WebRequest";
      else
         g_status = "No connection (error " + IntegerToString(err) + ")";
   }
   return code;
}

//+------------------------------------------------------------------+
int OnInit()
{
   if(StringLen(InpKey) < 10 || StringFind(InpKey, "qfcp_") != 0)
   {
      Alert("QuantForg Copy: paste your Copy key (starts with qfcp_) from quantforg.com > Copy trading.");
      return INIT_PARAMETERS_INCORRECT;
   }
   g_symbol = (StringLen(InpSymbol) > 0 ? InpSymbol : _Symbol);
   if(!SymbolSelect(g_symbol, true) || !IsGoldSymbol(g_symbol))
   {
      Alert("QuantForg Copy: attach the EA to your broker's gold (XAUUSD) chart, or set InpSymbol.");
      return INIT_PARAMETERS_INCORRECT;
   }
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(50);
   trade.SetTypeFillingBySymbol(g_symbol);
   int sec = MathMax(3, MathMin(60, InpIntervalSec));
   EventSetTimer(sec);
   g_status = "Connecting";
   UpdateChart();
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   EventKillTimer();
   Comment("");
}

void OnTimer()
{
   Poll();
   UpdateChart();
}

//+------------------------------------------------------------------+
void UpdateChart()
{
   string mode = TradeModeText();
   string copying = (g_tradeAllowed ? "ON" : "OFF");
   Comment("QuantForg Copy " + EA_VERSION + "\n",
           "Account: ", AccountInfoInteger(ACCOUNT_LOGIN), " (", mode, ")\n",
           "Symbol: ", g_symbol, "\n",
           "New trades: ", copying, (g_tradeAllowed ? "" : "  -  " + g_message), "\n",
           "Risk per trade: ", DoubleToString(g_riskPct, 2), "%   Max lot: ", DoubleToString(g_maxLot, 2),
           "   Daily loss limit: ", DoubleToString(g_dailyLossPct, 1), "%\n",
           "Status: ", g_status);
}

void Report(const string action, const string signalId, const string status,
            const ulong ticket, const double lots, const double price, const string message)
{
   string msg = message;
   StringReplace(msg, "|", " ");
   StringReplace(msg, "\n", " ");
   g_report += action + "|" + signalId + "|" + status + "|" +
               (ticket > 0 ? IntegerToString((long)ticket) : "") + "|" +
               (lots > 0 ? DoubleToString(lots, 2) : "") + "|" +
               (price > 0 ? DoubleToString(price, _Digits) : "") + "|" + msg + "\n";
}

void FlushReport()
{
   if(StringLen(g_report) == 0) return;
   string resp;
   int code = Http("/report", g_report, "text/plain", resp);
   if(code == 200) g_report = "";
   else if(StringLen(g_report) > 15000) g_report = ""; // never grow without bound
}

//+------------------------------------------------------------------+
string DoneName(const string signalId)
{
   return "QFCP_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + signalId;
}

bool IsDone(const string signalId)
{
   return GlobalVariableCheck(DoneName(signalId));
}

void MarkDone(const string signalId)
{
   GlobalVariableSet(DoneName(signalId), 1.0);
}

ulong FindPosition(const string signalId)
{
   // The ticket saved at entry survives brokers that rewrite comments.
   string gv = DoneName(signalId) + "_t";
   if(GlobalVariableCheck(gv))
   {
      ulong saved = (ulong)GlobalVariableGet(gv);
      if(saved > 0 && PositionSelectByTicket(saved) &&
         PositionGetInteger(POSITION_MAGIC) == (long)InpMagic)
         return saved;
   }
   string want = "QFCP:" + signalId;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != (long)InpMagic) continue;
      if(PositionGetString(POSITION_COMMENT) == want) return ticket;
   }
   return 0;
}

bool DailyLossHit()
{
   MqlDateTime t;
   TimeToStruct(TimeCurrent(), t);
   int key = t.year * 1000 + t.day_of_year;
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   string gv = "QFCP_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_day";
   if(key != g_dayKey)
   {
      g_dayKey = key;
      // Reuse today's start equity across terminal restarts.
      if(GlobalVariableCheck(gv) && GlobalVariableCheck(gv + "k") &&
         (int)GlobalVariableGet(gv + "k") == key)
         g_dayStartEq = GlobalVariableGet(gv);
      else
      {
         g_dayStartEq = eq;
         GlobalVariableSet(gv, eq);
         GlobalVariableSet(gv + "k", key);
      }
   }
   if(g_dayStartEq <= 0) return false;
   double lossPct = (g_dayStartEq - eq) / g_dayStartEq * 100.0;
   return lossPct >= g_dailyLossPct;
}

// Lots that risk at most riskPct of equity between price and stop.
double RiskLots(const double price, const double sl, string &why)
{
   double tickSize  = SymbolInfoDouble(g_symbol, SYMBOL_TRADE_TICK_SIZE);
   double tickValue = SymbolInfoDouble(g_symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tickValue <= 0) tickValue = SymbolInfoDouble(g_symbol, SYMBOL_TRADE_TICK_VALUE);
   double step  = SymbolInfoDouble(g_symbol, SYMBOL_VOLUME_STEP);
   double vmin  = SymbolInfoDouble(g_symbol, SYMBOL_VOLUME_MIN);
   double vmax  = SymbolInfoDouble(g_symbol, SYMBOL_VOLUME_MAX);
   double dist  = MathAbs(price - sl);
   if(tickSize <= 0 || tickValue <= 0 || step <= 0 || dist <= 0)
   {
      why = "symbol data unavailable";
      return 0;
   }
   double riskMoney  = AccountInfoDouble(ACCOUNT_EQUITY) * g_riskPct / 100.0;
   double lossPerLot = dist / tickSize * tickValue;
   double lots = MathFloor((riskMoney / lossPerLot) / step) * step;
   lots = MathMin(lots, MathMin(g_maxLot, vmax));
   lots = MathFloor(lots / step + 1e-9) * step;
   if(lots < vmin)
   {
      why = "risk budget is below the broker's minimum lot";
      return 0;
   }
   double margin = 0;
   ENUM_ORDER_TYPE type = (price > sl ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
   if(OrderCalcMargin(type, g_symbol, lots, price, margin) &&
      margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE))
   {
      why = "not enough free margin";
      return 0;
   }
   return NormalizeDouble(lots, 2);
}

//+------------------------------------------------------------------+
void OpenCopy(const string id, const string side, const double entry,
              const double sl, const double tp, const int ageS)
{
   if(IsDone(id)) return;
   if(ageS > g_maxAgeS)
   {
      MarkDone(id);
      Report("skip", id, "stale", 0, 0, 0, "signal older than the entry window");
      return;
   }
   if(!g_tradeAllowed) return; // waits; may still enter if allowed within the window
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED))
   {
      g_status = "Turn on Algo Trading in MT5 to copy trades";
      return;
   }
   if(DailyLossHit())
   {
      g_status = "Daily loss limit reached: no new trades today";
      return;
   }
   MqlTick tick;
   if(!SymbolInfoTick(g_symbol, tick)) return;
   if(InpMaxSpreadPts > 0)
   {
      double spreadPts = (tick.ask - tick.bid) / SymbolInfoDouble(g_symbol, SYMBOL_POINT);
      if(spreadPts > InpMaxSpreadPts)
      {
         g_status = "Spread too wide, waiting";
         return;
      }
   }
   bool buy = (side == "BUY");
   double price = buy ? tick.ask : tick.bid;
   double risk = MathAbs(entry - sl);
   double tolerance = risk * 0.25;
   // Never chase: enter only near the signal price, between stop and target.
   bool ok = buy ? (price <= entry + tolerance && price > sl && price < tp)
                 : (price >= entry - tolerance && price < sl && price > tp);
   if(!ok)
   {
      g_status = "Price moved away from the signal, waiting";
      return;
   }
   string why = "";
   double lots = RiskLots(price, sl, why);
   if(lots <= 0)
   {
      MarkDone(id);
      Report("skip", id, "risk", 0, 0, price, why);
      return;
   }
   int digits = (int)SymbolInfoInteger(g_symbol, SYMBOL_DIGITS);
   double nsl = NormalizeDouble(sl, digits);
   double ntp = NormalizeDouble(tp, digits);
   string comment = "QFCP:" + id;
   bool sent = buy ? trade.Buy(lots, g_symbol, 0, nsl, ntp, comment)
                   : trade.Sell(lots, g_symbol, 0, nsl, ntp, comment);
   uint rc = trade.ResultRetcode();
   if(sent && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_PLACED || rc == TRADE_RETCODE_DONE_PARTIAL))
   {
      MarkDone(id);
      ulong ticket = FindPosition(id);
      if(ticket == 0) ticket = trade.ResultOrder();
      if(ticket > 0) GlobalVariableSet(DoneName(id) + "_t", (double)ticket);
      Report("open", id, "ok", ticket, lots, trade.ResultPrice(), side + " copied");
      g_status = "Copied " + side + " " + DoubleToString(lots, 2) + " lots";
   }
   else
   {
      Report("error", id, "rejected", 0, lots, price,
             "retcode " + IntegerToString((int)rc) + " " + trade.ResultRetcodeDescription());
      g_status = "Broker rejected the order: " + trade.ResultRetcodeDescription();
      if(rc == TRADE_RETCODE_INVALID_STOPS || rc == TRADE_RETCODE_NO_MONEY ||
         rc == TRADE_RETCODE_INVALID_VOLUME || rc == TRADE_RETCODE_MARKET_CLOSED ||
         rc == TRADE_RETCODE_TRADE_DISABLED)
         MarkDone(id); // retrying would not help
   }
}

bool ModifyRecentlyFailed(const ulong ticket)
{
   for(int i = 0; i < 50; i++)
      if(g_modTicket[i] == ticket)
         return (TimeCurrent() - g_modFailAt[i] < 60);
   return false;
}

void NoteModifyFail(const ulong ticket)
{
   for(int i = 0; i < 50; i++)
      if(g_modTicket[i] == ticket)
      {
         g_modFailAt[i] = TimeCurrent();
         return;
      }
   g_modTicket[g_modNext] = ticket;
   g_modFailAt[g_modNext] = TimeCurrent();
   g_modNext = (g_modNext + 1) % 50;
}

void SyncCopy(const string id, const double sl, const double tp)
{
   ulong ticket = FindPosition(id);
   if(ticket == 0 || !PositionSelectByTicket(ticket)) return;
   double point = SymbolInfoDouble(g_symbol, SYMBOL_POINT);
   double curSl = PositionGetDouble(POSITION_SL);
   double curTp = PositionGetDouble(POSITION_TP);
   if(MathAbs(curSl - sl) <= point * 2 && MathAbs(curTp - tp) <= point * 2) return;
   if(ModifyRecentlyFailed(ticket)) return;
   int digits = (int)SymbolInfoInteger(g_symbol, SYMBOL_DIGITS);
   if(trade.PositionModify(ticket, NormalizeDouble(sl, digits), NormalizeDouble(tp, digits)))
      Report("modify", id, "ok", ticket, 0, 0, "stop/target updated");
   else
   {
      NoteModifyFail(ticket);
      Report("error", id, "modify_failed", ticket, 0, 0, trade.ResultRetcodeDescription());
   }
}

void CloseCopy(const string id)
{
   ulong ticket = FindPosition(id);
   if(ticket == 0) return;
   double lots = 0;
   if(PositionSelectByTicket(ticket)) lots = PositionGetDouble(POSITION_VOLUME);
   if(trade.PositionClose(ticket))
      Report("close", id, "ok", ticket, lots, trade.ResultPrice(), "closed with the robot");
   else
      Report("error", id, "close_failed", ticket, lots, 0, trade.ResultRetcodeDescription());
}

//+------------------------------------------------------------------+
void Poll()
{
   string body = "{";
   body += "\"login\":\"" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "\",";
   body += "\"server\":\"" + JsonEscape(AccountInfoString(ACCOUNT_SERVER)) + "\",";
   body += "\"company\":\"" + JsonEscape(AccountInfoString(ACCOUNT_COMPANY)) + "\",";
   body += "\"currency\":\"" + JsonEscape(AccountInfoString(ACCOUNT_CURRENCY)) + "\",";
   body += "\"trade_mode\":\"" + TradeModeText() + "\",";
   body += "\"balance\":" + DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2) + ",";
   body += "\"equity\":" + DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY), 2) + ",";
   body += "\"symbol\":\"" + JsonEscape(g_symbol) + "\",";
   body += "\"ea_version\":\"" + EA_VERSION + "\"}";

   string resp;
   int code = Http("/poll?format=lines", body, "application/json", resp);
   if(code == 401)
   {
      g_tradeAllowed = false;
      g_message = "key not recognised";
      g_status = "Unknown key: paste the current Copy key from quantforg.com";
      return;
   }
   if(code == 429) return;
   if(code != 200)
   {
      g_failures++;
      if(code > 0) g_status = "Server error " + IntegerToString(code) + ", retrying";
      // Safety: after a minute without the server, stop opening new trades.
      // Open copies keep their own stop and target.
      if(g_failures * MathMax(3, InpIntervalSec) >= 60) g_tradeAllowed = false;
      return;
   }
   g_failures = 0;

   string lines[];
   int n = StringSplit(resp, '\n', lines);
   if(n < 1) return;
   string head[];
   if(StringSplit(lines[0], '|', head) < 8 || head[0] != "OK") return;
   g_tradeAllowed = (head[1] == "1");
   g_reason       = head[2];
   g_riskPct      = StringToDouble(head[3]);
   g_maxLot       = StringToDouble(head[4]);
   g_dailyLossPct = StringToDouble(head[5]);
   g_maxAgeS      = (int)StringToInteger(head[6]);
   g_message      = head[7];
   if(g_riskPct <= 0 || g_riskPct > 2.0) g_riskPct = 1.0;  // server caps at 2%
   if(g_maxLot <= 0) g_maxLot = 0.01;
   if(g_dailyLossPct <= 0) g_dailyLossPct = 5.0;
   g_status = (g_tradeAllowed ? "Connected, waiting for the robot's next trade" : "Connected");

   for(int i = 1; i < n; i++)
   {
      string f[];
      if(StringSplit(lines[i], '|', f) < 9 || f[0] != "S") continue;
      string id     = f[1];
      string side   = f[3];
      double entry  = StringToDouble(f[4]);
      double sl     = StringToDouble(f[5]);
      double tp     = StringToDouble(f[6]);
      string status = f[7];
      int    ageS   = (int)StringToInteger(f[8]);
      if(status == "open")
      {
         if(FindPosition(id) > 0) SyncCopy(id, sl, tp);
         else OpenCopy(id, side, entry, sl, tp, ageS);
      }
      else if(status == "closed")
      {
         CloseCopy(id);
         MarkDone(id);
      }
   }
   FlushReport();
}
//+------------------------------------------------------------------+
