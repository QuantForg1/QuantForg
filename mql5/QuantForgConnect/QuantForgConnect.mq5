//+------------------------------------------------------------------+
//| QuantForg Connect (MQL5)                                         |
//| READ-ONLY bridge: sends this account's balance, equity, open     |
//| positions and closed trades to your QuantForg journal and prop   |
//| firm companion. It never opens, changes or closes a trade.       |
//|                                                                  |
//| Setup:                                                           |
//| 1. Tools > Options > Expert Advisors > tick "Allow WebRequest    |
//|    for listed URL" and add the server below (InpServer).         |
//| 2. Attach this EA to any one chart, paste your Connect key       |
//|    (quantforg.com > Journal > Link an account).                  |
//| 3. Keep the terminal running (a VPS works best).                 |
//+------------------------------------------------------------------+
#property copyright "QuantForg"
#property link      "https://www.quantforg.com"
#property version   "1.00"
#property description "Read-only: syncs balance, equity, positions and closed trades to QuantForg. Places no orders."
#property strict

input string InpKey          = "";   // Connect key (starts with qfc_)
input string InpServer       = "https://quantforg-production-a5773849.up.railway.app"; // QuantForg API server
input int    InpIntervalSec  = 60;   // Seconds between syncs (30-600)
input int    InpHistoryDays  = 90;   // Days of closed trades sent on the first sync (1-365)

string   g_status      = "Starting";
datetime g_lastClosed  = 0;     // close time of the newest trade already accepted
string   g_gvName      = "";
int      g_failures    = 0;
const int MAX_TRADES_PER_SYNC = 400;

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
      else if(c == '\n') out += "\\n";
      else if(c == '\r') out += "\\r";
      else if(c == '\t') out += "\\t";
      else if(c < 32)    continue;
      else               out += ShortToString(c);
   }
   return out;
}

string Num(const double v, const int digits)
{
   if(!MathIsValidNumber(v)) return "null";
   return DoubleToString(v, digits);
}

string TimeStr(const datetime t)
{
   return TimeToString(t, TIME_DATE | TIME_SECONDS);
}

string TradeModeStr()
{
   ENUM_ACCOUNT_TRADE_MODE m = (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE);
   if(m == ACCOUNT_TRADE_MODE_DEMO)    return "demo";
   if(m == ACCOUNT_TRADE_MODE_CONTEST) return "contest";
   return "real";
}

//+------------------------------------------------------------------+
//| Balance at the start of the broker's day (today's closed trading  |
//| results removed; deposits and withdrawals are left in).          |
//+------------------------------------------------------------------+
double DayStartBalance()
{
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   dt.hour = 0; dt.min = 0; dt.sec = 0;
   datetime dayStart = StructToTime(dt);
   double today = 0.0;
   if(HistorySelect(dayStart, TimeCurrent() + 60))
   {
      int total = HistoryDealsTotal();
      for(int i = 0; i < total; i++)
      {
         ulong t = HistoryDealGetTicket(i);
         if(t == 0) continue;
         long type = HistoryDealGetInteger(t, DEAL_TYPE);
         if(type != DEAL_TYPE_BUY && type != DEAL_TYPE_SELL) continue;
         today += HistoryDealGetDouble(t, DEAL_PROFIT)
                + HistoryDealGetDouble(t, DEAL_COMMISSION)
                + HistoryDealGetDouble(t, DEAL_SWAP);
      }
   }
   return AccountInfoDouble(ACCOUNT_BALANCE) - today;
}

string PositionsJson()
{
   string out = "[";
   int total = PositionsTotal();
   int added = 0;
   for(int i = 0; i < total && added < 200; i++)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      string sym = PositionGetString(POSITION_SYMBOL);
      int digits = (int)SymbolInfoInteger(sym, SYMBOL_DIGITS);
      long type = PositionGetInteger(POSITION_TYPE);
      if(added > 0) out += ",";
      out += "{\"ticket\":\"" + IntegerToString((long)ticket) + "\"," +
             "\"symbol\":\"" + JsonEscape(sym) + "\"," +
             "\"side\":\"" + (type == POSITION_TYPE_BUY ? "buy" : "sell") + "\"," +
             "\"volume\":" + Num(PositionGetDouble(POSITION_VOLUME), 2) + "," +
             "\"open_price\":" + Num(PositionGetDouble(POSITION_PRICE_OPEN), digits) + "," +
             "\"sl\":" + Num(PositionGetDouble(POSITION_SL), digits) + "," +
             "\"tp\":" + Num(PositionGetDouble(POSITION_TP), digits) + "," +
             "\"profit\":" + Num(PositionGetDouble(POSITION_PROFIT), 2) + "," +
             "\"open_time\":\"" + TimeStr((datetime)PositionGetInteger(POSITION_TIME)) + "\"}";
      added++;
   }
   return out + "]";
}

//+------------------------------------------------------------------+
//| Closed positions whose last exit is newer than `since`.          |
//| Returns the JSON array; `newest` gets the newest close time.     |
//+------------------------------------------------------------------+
string ClosedTradesJson(const datetime since, datetime &newest, int &count)
{
   newest = since;
   count = 0;
   ulong ids[];
   int nIds = 0;
   if(!HistorySelect(since + 1, TimeCurrent() + 60))
      return "[]";
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
   {
      ulong t = HistoryDealGetTicket(i);
      if(t == 0) continue;
      long entry = HistoryDealGetInteger(t, DEAL_ENTRY);
      long type  = HistoryDealGetInteger(t, DEAL_TYPE);
      if(type != DEAL_TYPE_BUY && type != DEAL_TYPE_SELL) continue;
      if(entry != DEAL_ENTRY_OUT && entry != DEAL_ENTRY_OUT_BY && entry != DEAL_ENTRY_INOUT) continue;
      ulong pos = (ulong)HistoryDealGetInteger(t, DEAL_POSITION_ID);
      bool seen = false;
      for(int k = 0; k < nIds; k++) if(ids[k] == pos) { seen = true; break; }
      if(seen) continue;
      ArrayResize(ids, nIds + 1);
      ids[nIds++] = pos;
   }

   string out = "[";
   for(int k = 0; k < nIds && count < MAX_TRADES_PER_SYNC; k++)
   {
      ulong pos = ids[k];
      if(PositionSelectByTicket(pos)) continue;   // partly closed, still open
      if(!HistorySelectByPosition(pos)) continue;
      int n = HistoryDealsTotal();
      datetime openTime = 0, closeTime = 0;
      double openPrice = 0, closePrice = 0, volume = 0, profit = 0, commission = 0, swap = 0, sl = 0, tp = 0;
      string sym = "";
      string side = "";
      for(int i = 0; i < n; i++)
      {
         ulong t = HistoryDealGetTicket(i);
         if(t == 0) continue;
         long type = HistoryDealGetInteger(t, DEAL_TYPE);
         if(type != DEAL_TYPE_BUY && type != DEAL_TYPE_SELL) continue;
         long entry = HistoryDealGetInteger(t, DEAL_ENTRY);
         datetime when = (datetime)HistoryDealGetInteger(t, DEAL_TIME);
         profit     += HistoryDealGetDouble(t, DEAL_PROFIT);
         commission += HistoryDealGetDouble(t, DEAL_COMMISSION);
         swap       += HistoryDealGetDouble(t, DEAL_SWAP);
         if(entry == DEAL_ENTRY_IN && openTime == 0)
         {
            openTime  = when;
            openPrice = HistoryDealGetDouble(t, DEAL_PRICE);
            volume    = HistoryDealGetDouble(t, DEAL_VOLUME);
            sym       = HistoryDealGetString(t, DEAL_SYMBOL);
            side      = (type == DEAL_TYPE_BUY ? "buy" : "sell");
         }
         else if(entry == DEAL_ENTRY_OUT || entry == DEAL_ENTRY_OUT_BY || entry == DEAL_ENTRY_INOUT)
         {
            if(when >= closeTime)
            {
               closeTime  = when;
               closePrice = HistoryDealGetDouble(t, DEAL_PRICE);
               sl = HistoryDealGetDouble(t, DEAL_SL);
               tp = HistoryDealGetDouble(t, DEAL_TP);
            }
         }
      }
      if(openTime == 0 || closeTime == 0 || closeTime <= since || sym == "") continue;
      int digits = (int)SymbolInfoInteger(sym, SYMBOL_DIGITS);
      if(digits <= 0) digits = 5;
      if(count > 0) out += ",";
      out += "{\"ticket\":\"" + IntegerToString((long)pos) + "\"," +
             "\"symbol\":\"" + JsonEscape(sym) + "\"," +
             "\"side\":\"" + side + "\"," +
             "\"volume\":" + Num(volume, 2) + "," +
             "\"open_time\":\"" + TimeStr(openTime) + "\"," +
             "\"open_price\":" + Num(openPrice, digits) + "," +
             "\"close_time\":\"" + TimeStr(closeTime) + "\"," +
             "\"close_price\":" + Num(closePrice, digits) + "," +
             "\"sl\":" + Num(sl, digits) + "," +
             "\"tp\":" + Num(tp, digits) + "," +
             "\"commission\":" + Num(commission, 2) + "," +
             "\"swap\":" + Num(swap, 2) + "," +
             "\"profit\":" + Num(profit, 2) + "}";
      count++;
      if(closeTime > newest) newest = closeTime;
   }
   return out + "]";
}

//+------------------------------------------------------------------+
bool Sync()
{
   string key = InpKey;
   StringTrimLeft(key);
   StringTrimRight(key);
   if(StringLen(key) < 10 || StringFind(key, "qfc_") != 0)
   {
      g_status = "Paste your Connect key (starts with qfc_) in the EA inputs.";
      return false;
   }
   datetime since = g_lastClosed;
   if(since == 0)
      since = TimeCurrent() - (datetime)(MathMax(1, MathMin(365, InpHistoryDays)) * 86400);
   datetime newest;
   int count;
   string trades = ClosedTradesJson(since, newest, count);

   string json = "{\"ea_version\":\"1.00\",\"server_time\":\"" + TimeStr(TimeCurrent()) + "\"," +
      "\"account\":{" +
         "\"login\":\"" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "\"," +
         "\"server\":\"" + JsonEscape(AccountInfoString(ACCOUNT_SERVER)) + "\"," +
         "\"company\":\"" + JsonEscape(AccountInfoString(ACCOUNT_COMPANY)) + "\"," +
         "\"currency\":\"" + JsonEscape(AccountInfoString(ACCOUNT_CURRENCY)) + "\"," +
         "\"trade_mode\":\"" + TradeModeStr() + "\"," +
         "\"balance\":" + Num(AccountInfoDouble(ACCOUNT_BALANCE), 2) + "," +
         "\"equity\":" + Num(AccountInfoDouble(ACCOUNT_EQUITY), 2) + "," +
         "\"margin\":" + Num(AccountInfoDouble(ACCOUNT_MARGIN), 2) + "," +
         "\"profit\":" + Num(AccountInfoDouble(ACCOUNT_PROFIT), 2) + "," +
         "\"day_start_balance\":" + Num(DayStartBalance(), 2) +
      "}," +
      "\"positions\":" + PositionsJson() + "," +
      "\"trades\":" + trades + "}";

   char body[];
   char reply[];
   string replyHeaders;
   int len = StringToCharArray(json, body, 0, WHOLE_ARRAY, CP_UTF8);
   if(len > 0) ArrayResize(body, len - 1);   // drop the trailing zero
   string headers = "Content-Type: application/json\r\nX-QF-Key: " + key + "\r\n";
   string url = InpServer + "/api/v1/connect/sync";
   ResetLastError();
   int code = WebRequest("POST", url, headers, 15000, body, reply, replyHeaders);
   if(code == -1)
   {
      int err = GetLastError();
      if(err == 4014)
         g_status = "Allow WebRequest for " + InpServer + " in Tools > Options > Expert Advisors.";
      else
         g_status = "Network error " + IntegerToString(err) + ". Retrying.";
      g_failures++;
      return false;
   }
   if(code == 401)
   {
      g_status = "This Connect key is not valid. Create a new one on quantforg.com.";
      g_failures++;
      return false;
   }
   if(code != 200)
   {
      g_status = "Server replied " + IntegerToString(code) + ". Retrying.";
      g_failures++;
      return false;
   }
   g_failures = 0;
   if(count > 0 && newest > g_lastClosed)
   {
      g_lastClosed = newest;
      GlobalVariableSet(g_gvName, (double)g_lastClosed);
   }
   else if(g_lastClosed == 0)
   {
      g_lastClosed = since;   // first sync done even with no closed trades
      GlobalVariableSet(g_gvName, (double)g_lastClosed);
   }
   g_status = "Synced " + TimeToString(TimeLocal(), TIME_MINUTES) +
              (count > 0 ? " (" + IntegerToString(count) + " closed trades sent)" : "");
   return true;
}

void ShowStatus()
{
   Comment("QuantForg Connect (read-only)\n", g_status);
}

//+------------------------------------------------------------------+
int OnInit()
{
   g_gvName = "QFC_last_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN));
   if(GlobalVariableCheck(g_gvName))
      g_lastClosed = (datetime)GlobalVariableGet(g_gvName);
   int every = (int)MathMax(30, MathMin(600, InpIntervalSec));
   EventSetTimer(every);
   Sync();
   ShowStatus();
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   EventKillTimer();
   Comment("");
}

void OnTimer()
{
   Sync();
   ShowStatus();
}

void OnTick()
{
   // Nothing to do on ticks: syncing runs on the timer. No orders are ever sent.
}
//+------------------------------------------------------------------+
