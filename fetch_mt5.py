import MetaTrader5 as mt5
import json
import time
import os
from datetime import datetime, timedelta

# ─────────────────────────────────────
#  MAHA DEV Investment — MT5 Data Fetcher
#  Connects to running MT5 terminal
#  Writes data.json every 2 seconds
# ─────────────────────────────────────

OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")

def connect():
    print("="*50)
    print("  MAHA DEV Investment — MT5 Live Feed")
    print("="*50)
    if not mt5.initialize():
        print(f"\n❌ Failed to connect to MT5: {mt5.last_error()}")
        print("   Make sure MT5 is open and logged in.")
        input("\nPress Enter to exit...")
        quit()
    info = mt5.account_info()
    print(f"\n✅ Connected Successfully!")
    print(f"   Account : {info.login}")
    print(f"   Name    : {info.name}")
    print(f"   Server  : {info.server}")
    print(f"   Balance : {info.balance} {info.currency}")
    print(f"\n📡 Writing live data to data.json every 2s...")
    print("   Press Ctrl+C to stop\n")

def get_account():
    a = mt5.account_info()
    if not a:
        return {}
    return {
        "login":        a.login,
        "name":         a.name,
        "server":       a.server,
        "broker":       a.company,
        "currency":     a.currency,
        "balance":      round(a.balance, 2),
        "equity":       round(a.equity, 2),
        "margin":       round(a.margin, 2),
        "free_margin":  round(a.margin_free, 2),
        "profit":       round(a.profit, 2),
        "margin_level": round(a.margin_level, 2) if a.margin_level else 0,
        "leverage":     a.leverage,
    }

def get_positions():
    positions = mt5.positions_get()
    result = []
    if positions:
        for p in positions:
            result.append({
                "ticket":        p.ticket,
                "symbol":        p.symbol,
                "type":          "BUY"  if p.type == 0 else "SELL",
                "volume":        p.volume,
                "open_price":    p.price_open,
                "current_price": p.price_current,
                "sl":            p.sl,
                "tp":            p.tp,
                "profit":        round(p.profit, 2),
                "swap":          round(p.swap, 2),
                "open_time":     datetime.fromtimestamp(p.time).strftime("%Y-%m-%d %H:%M:%S"),
                "comment":       p.comment,
            })
    return result

def get_history():
    from_date = datetime.now() - timedelta(days=30)
    to_date   = datetime.now() + timedelta(seconds=1)
    deals = mt5.history_deals_get(from_date, to_date)
    result = []
    if deals:
        # entry==1 → DEAL_ENTRY_OUT (closing deals with realized profit)
        # entry==2 → DEAL_ENTRY_INOUT (reverse trades)
        # type 0=BUY, 1=SELL only (skip balance/credit/bonus)
        filtered = [
            d for d in deals
            if d.type in [0, 1]
            and d.entry in [1, 2]
            and d.symbol != ""
        ]
        filtered = sorted(filtered, key=lambda x: x.time, reverse=True)[:60]
        for d in filtered:
            result.append({
                "ticket":     d.ticket,
                "order":      d.order,
                "symbol":     d.symbol,
                "type":       "BUY"  if d.type == 0 else "SELL",
                "volume":     d.volume,
                "price":      d.price,
                "profit":     round(d.profit, 2),
                "commission": round(d.commission, 2),
                "swap":       round(d.swap, 2),
                "total":      round(d.profit + d.commission + d.swap, 2),
                "time":       datetime.fromtimestamp(d.time).strftime("%Y-%m-%d %H:%M:%S"),
                "comment":    d.comment,
            })
    return result

def get_stats(history):
    # history already contains only closing deals
    wins   = [t for t in history if t["profit"] > 0]
    losses = [t for t in history if t["profit"] < 0]
    total  = len(history)
    win_pct = round((len(wins) / total * 100), 1) if total > 0 else 0
    gross_p = round(sum(t["profit"] for t in wins), 2)
    gross_l = round(sum(t["profit"] for t in losses), 2)
    net     = round(gross_p + gross_l, 2)
    pf      = round(gross_p / abs(gross_l), 2) if gross_l != 0 else 0
    avg_win  = round(gross_p / len(wins),   2) if wins   else 0
    avg_loss = round(gross_l / len(losses), 2) if losses else 0
    return {
        "total_trades": total,
        "wins":         len(wins),
        "losses":       len(losses),
        "win_rate":     win_pct,
        "gross_profit": gross_p,
        "gross_loss":   gross_l,
        "net_profit":   net,
        "profit_factor":pf,
        "avg_win":      avg_win,
        "avg_loss":     avg_loss,
    }

def write_json(data):
    tmp = OUTPUT_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, OUTPUT_FILE)

# ── MAIN LOOP ──
connect()

while True:
    try:
        history  = get_history()
        positions = get_positions()
        data = {
            "status":    "LIVE",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "account":   get_account(),
            "positions": positions,
            "history":   history,
            "stats":     get_stats(history),
        }
        write_json(data)
        acc = data["account"]
        pos_count = len(positions)
        profit_color = "+" if acc.get("profit", 0) >= 0 else ""
        print(f"  [{data['timestamp']}]  Balance: {acc.get('balance')}  |  Equity: {acc.get('equity')}  |  P/L: {profit_color}{acc.get('profit')}  |  Open: {pos_count}     ", end='\r')
        time.sleep(2)

    except KeyboardInterrupt:
        print("\n\n🛑 Stopped by user. MT5 connection closed.\n")
        mt5.shutdown()
        break
    except Exception as e:
        err = {"status": "ERROR", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "error": str(e)}
        write_json(err)
        print(f"\n⚠️  Error: {e}")
        time.sleep(2)
