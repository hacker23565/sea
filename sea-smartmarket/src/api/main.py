"""
SEA SmartMarket — Port 8086
Trading P2P énergie solaire · CEET 0.21 €/kWh · Matching BID/ASK
Anti-fraude · Portfolio · Statistiques · Historique transactions
"""
from __future__ import annotations
import uuid, time
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import structlog

log = structlog.get_logger(service="sea-smartmarket")
app = FastAPI(title="SEA SmartMarket", version="2.0.0",
              description="Marché P2P énergie · CEET 0.21 €/kWh · IEC 62257 · ECOWAS REAP 2030")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Paramètres marché ────────────────────────────────────────────────
PRIX_CEET         = 0.21    # €/kWh — Tarif CEET 2025 Togo (référence)
PRIX_MIN_EUR_KWH  = 0.05    # €/kWh — prix plancher
PRIX_MAX_EUR_KWH  = 0.50    # €/kWh — prix plafond
ALPHA_PERTE       = 0.03    # 3% — pertes réseau (IWA)
SEUIL_FRAUDE      = 0.05    # 5% — écart déclaré/mesuré → contrôle
COMMISSION        = 0.02    # 2% — commission plateforme SEA
MIN_QTY_KWH       = 0.1     # kWh minimum par ordre
MAX_QTY_KWH       = 10_000  # kWh maximum par ordre

# ── State ─────────────────────────────────────────────────────────────
_bids:             list[dict] = []     # Ordres d'achat
_asks:             list[dict] = []     # Ordres de vente
_transactions:     list[dict] = []     # Transactions réalisées
_fraud_flags:      list[dict] = []     # Signaux fraude
_price_history:    list[dict] = []     # Historique prix
_user_balances:    dict[str, float] = {}  # Soldes utilisateurs (€)
_stats_cumulative: dict = {
    "total_volume_kwh": 0.0,
    "total_volume_eur": 0.0,
    "total_commission": 0.0,
    "total_matches":    0,
}


# ── Schémas ───────────────────────────────────────────────────────────
class Order(BaseModel):
    user_id:      str
    site_id:      str
    order_type:   str   # BID | ASK
    qty_kwh:      float = Field(..., gt=0, le=MAX_QTY_KWH, description="Quantité en kWh")
    price_eur:    Optional[float] = Field(None, ge=PRIX_MIN_EUR_KWH, le=PRIX_MAX_EUR_KWH,
                                          description="Prix €/kWh. None = prix marché CEET")
    module:       str = "SolarWatch"
    valid_hours:  int = Field(default=24, ge=1, le=168, description="Validité en heures")
    metadata:     dict = {}

class FraudCheck(BaseModel):
    user_id:        str
    declared_kwh:   float = Field(..., gt=0)
    measured_kwh:   float = Field(..., gt=0)
    period_start:   Optional[str] = None
    period_end:     Optional[str] = None

class BalanceUpdate(BaseModel):
    user_id:  str
    amount:   float  # positif = crédit, négatif = débit
    reason:   str = ""

class OrderCancel(BaseModel):
    user_id:  str  # pour validation propriété
    reason:   str = ""


# ── Moteur de matching ─────────────────────────────────────────────────

def _match_orders() -> list[dict]:
    """
    Algorithme matching prix médian : BID[prix_max] ↔ ASK[prix_min]
    Remplissage partiel possible (partial fill)
    """
    matched = []
    bids_open = sorted([b for b in _bids if b["status"] == "OPEN"],
                       key=lambda x: (-x["price"], x["created_at"]))   # prix desc, FIFO
    asks_open = sorted([a for a in _asks if a["status"] == "OPEN"],
                       key=lambda x: (x["price"], x["created_at"]))    # prix asc, FIFO

    for bid in bids_open:
        if bid["remaining_qty"] <= 0:
            bid["status"] = "FILLED"
            continue
        for ask in asks_open:
            if ask["status"] != "OPEN" or ask["remaining_qty"] <= 0:
                continue
            if bid["price"] < ask["price"]:
                break  # Plus de matching possible (ordres triés)

            # Prix d'exécution = moyenne BID et ASK
            exec_price = round((bid["price"] + ask["price"]) / 2, 6)
            qty = min(bid["remaining_qty"], ask["remaining_qty"])
            qty = round(qty, 4)
            total_eur = round(qty * exec_price, 6)
            commission = round(total_eur * COMMISSION, 6)
            net_seller = round(total_eur * (1 - COMMISSION - ALPHA_PERTE), 6)
            net_buyer  = round(total_eur * (1 + COMMISSION), 6)

            tx = {
                "tx_id":      uuid.uuid4().hex,
                "bid_id":     bid["order_id"],
                "ask_id":     ask["order_id"],
                "buyer_id":   bid["user_id"],
                "seller_id":  ask["user_id"],
                "buyer_site": bid["site_id"],
                "seller_site":ask["site_id"],
                "qty_kwh":    qty,
                "price_eur":  exec_price,
                "total_eur":  total_eur,
                "commission": commission,
                "loss_adj_kwh": round(qty * ALPHA_PERTE, 4),
                "net_seller": net_seller,
                "net_buyer":  net_buyer,
                "status":     "SETTLED",
                "settled_at": datetime.utcnow().isoformat(),
                "timestamp":  datetime.utcnow().isoformat(),
            }

            # Mise à jour ordres
            bid["remaining_qty"] = round(bid["remaining_qty"] - qty, 4)
            ask["remaining_qty"] = round(ask["remaining_qty"] - qty, 4)
            bid["filled_qty"]   = round(bid.get("filled_qty", 0) + qty, 4)
            ask["filled_qty"]   = round(ask.get("filled_qty", 0) + qty, 4)
            bid["trades"].append(tx["tx_id"])
            ask["trades"].append(tx["tx_id"])

            if bid["remaining_qty"] <= 0.001:
                bid["status"] = "FILLED"
                bid["filled_at"] = datetime.utcnow().isoformat()
            if ask["remaining_qty"] <= 0.001:
                ask["status"] = "FILLED"
                ask["filled_at"] = datetime.utcnow().isoformat()

            # Mise à jour soldes
            _user_balances[bid["user_id"]]  = _user_balances.get(bid["user_id"], 0) - net_buyer
            _user_balances[ask["user_id"]]  = _user_balances.get(ask["user_id"], 0) + net_seller

            # Enregistrement
            _transactions.append(tx)
            matched.append(tx)

            # Historique prix
            _price_history.append({"ts": datetime.utcnow().isoformat(), "price": exec_price, "qty": qty})
            if len(_price_history) > 500: _price_history.pop(0)

            # Stats cumulatives
            _stats_cumulative["total_volume_kwh"] += qty
            _stats_cumulative["total_volume_eur"]  += total_eur
            _stats_cumulative["total_commission"]  += commission
            _stats_cumulative["total_matches"]     += 1

            log.info("match_executed", tx_id=tx["tx_id"], qty=qty, price=exec_price,
                     buyer=bid["user_id"], seller=ask["user_id"])

    return matched


# ── Endpoints ──────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status":       "ok",
        "service":      "sea-smartmarket",
        "version":      "2.0.0",
        "prix_ceet":    PRIX_CEET,
        "commission":   f"{COMMISSION*100:.0f}%",
        "alpha_perte":  f"{ALPHA_PERTE*100:.0f}%",
        "open_bids":    sum(1 for o in _bids if o["status"] == "OPEN"),
        "open_asks":    sum(1 for o in _asks if o["status"] == "OPEN"),
        "transactions": len(_transactions),
        "volume_kwh":   round(_stats_cumulative["total_volume_kwh"], 2),
        "norm":         "IEC 62257 · ECOWAS REAP 2030",
    }


@app.post("/api/v1/trade/order", tags=["Trading"])
async def place_order(order: Order):
    """Dépose un ordre BID ou ASK et exécute le matching immédiatement"""
    if order.order_type not in ("BID", "ASK"):
        raise HTTPException(400, "order_type doit être BID ou ASK")
    if order.qty_kwh < MIN_QTY_KWH:
        raise HTTPException(400, f"Quantité minimum: {MIN_QTY_KWH} kWh")

    price = order.price_eur if order.price_eur is not None else PRIX_CEET
    expires = (datetime.utcnow() + timedelta(hours=order.valid_hours)).isoformat()

    record = {
        "order_id":     uuid.uuid4().hex,
        "user_id":      order.user_id,
        "site_id":      order.site_id,
        "order_type":   order.order_type,
        "qty_kwh":      order.qty_kwh,
        "remaining_qty":order.qty_kwh,
        "filled_qty":   0.0,
        "price":        price,
        "module":       order.module,
        "status":       "OPEN",
        "trades":       [],
        "created_at":   datetime.utcnow().isoformat(),
        "expires_at":   expires,
        "metadata":     order.metadata,
    }

    if order.order_type == "BID":
        _bids.append(record)
    else:
        _asks.append(record)

    matched = _match_orders()

    log.info("order_placed", order_id=record["order_id"], type=order.order_type,
             qty=order.qty_kwh, price=price, matched=len(matched))

    return {
        "order_id":            record["order_id"],
        "status":              record["status"],
        "order_type":          order.order_type,
        "qty_kwh":             order.qty_kwh,
        "price_eur":           price,
        "ceet_reference":      PRIX_CEET,
        "expires_at":          expires,
        "matched_transactions":len(matched),
        "transactions":        matched,
        "message": f"Ordre {'accepté' if not matched else 'exécuté partiellement/totalement'}",
    }


@app.get("/api/v1/trade/order/{order_id}", tags=["Trading"])
async def get_order(order_id: str):
    order = next((o for o in _bids + _asks if o["order_id"] == order_id), None)
    if not order:
        raise HTTPException(404, f"Ordre {order_id} non trouvé")
    return order


@app.delete("/api/v1/trade/order/{order_id}", tags=["Trading"])
async def cancel_order(order_id: str, cancel: Optional[OrderCancel] = None):
    for lst in (_bids, _asks):
        order = next((o for o in lst if o["order_id"] == order_id), None)
        if order:
            if order["status"] != "OPEN":
                raise HTTPException(400, f"Ordre non annulable — statut: {order['status']}")
            order["status"]      = "CANCELLED"
            order["cancelled_at"]= datetime.utcnow().isoformat()
            order["cancel_reason"]= cancel.reason if cancel else "Annulation manuelle"
            return {"status": "cancelled", "order_id": order_id,
                    "filled_qty": order.get("filled_qty", 0),
                    "remaining_refunded": order["remaining_qty"]}
    raise HTTPException(404, f"Ordre {order_id} non trouvé")


@app.get("/api/v1/trade/orderbook", tags=["Trading"])
async def orderbook(module: Optional[str] = None):
    """Carnet d'ordres actuel (BID/ASK triés par prix)"""
    open_bids = [b for b in _bids if b["status"] == "OPEN"]
    open_asks = [a for a in _asks if a["status"] == "OPEN"]
    if module:
        open_bids = [b for b in open_bids if b.get("module") == module]
        open_asks = [a for a in open_asks if a.get("module") == module]

    bids_sorted = sorted(open_bids, key=lambda x: (-x["price"], x["created_at"]))
    asks_sorted = sorted(open_asks, key=lambda x: (x["price"],  x["created_at"]))

    spread = round(asks_sorted[0]["price"] - bids_sorted[0]["price"], 6) if bids_sorted and asks_sorted else None
    mid    = round((bids_sorted[0]["price"] + asks_sorted[0]["price"]) / 2, 6) if bids_sorted and asks_sorted else PRIX_CEET

    last_price = _price_history[-1]["price"] if _price_history else PRIX_CEET
    last_vol   = sum(p["qty"] for p in _price_history[-10:]) if _price_history else 0.0

    return {
        "bids":             bids_sorted[:20],
        "asks":             asks_sorted[:20],
        "spread_eur":       spread,
        "mid_price":        mid,
        "last_price":       last_price,
        "last_volume_10_kwh": round(last_vol, 2),
        "ceet_reference":   PRIX_CEET,
        "stats": {
            "total_bids":   len(open_bids),
            "total_asks":   len(open_asks),
            "total_bid_qty":round(sum(b["remaining_qty"] for b in open_bids), 2),
            "total_ask_qty":round(sum(a["remaining_qty"] for a in open_asks), 2),
        },
    }


@app.get("/api/v1/trade/transactions", tags=["Trading"])
async def list_transactions(user_id: Optional[str] = None,
                             site_id: Optional[str] = None,
                             limit: int = 100):
    txs = list(reversed(_transactions))
    if user_id: txs = [t for t in txs if t["buyer_id"]==user_id or t["seller_id"]==user_id]
    if site_id: txs = [t for t in txs if t.get("buyer_site")==site_id or t.get("seller_site")==site_id]
    return {
        "transactions":   txs[:limit],
        "total":          len(txs),
        "volume_kwh":     round(sum(t["qty_kwh"] for t in txs), 2),
        "volume_eur":     round(sum(t["total_eur"] for t in txs), 4),
        "commission_eur": round(sum(t["commission"] for t in txs), 4),
    }


@app.get("/api/v1/trade/portfolio/{user_id}", tags=["Portfolio"])
async def portfolio(user_id: str):
    """Portfolio complet utilisateur — achats, ventes, balance"""
    user_txs = [t for t in _transactions if t["buyer_id"] == user_id or t["seller_id"] == user_id]
    user_bids = [b for b in _bids if b["user_id"] == user_id]
    user_asks = [a for a in _asks if a["user_id"] == user_id]

    bought_kwh = sum(t["qty_kwh"]   for t in user_txs if t["buyer_id"]  == user_id)
    sold_kwh   = sum(t["qty_kwh"]   for t in user_txs if t["seller_id"] == user_id)
    spent_eur  = sum(t["net_buyer"] for t in user_txs if t["buyer_id"]  == user_id)
    earned_eur = sum(t["net_seller"]for t in user_txs if t["seller_id"] == user_id)

    return {
        "user_id":   user_id,
        "balance_eur": round(_user_balances.get(user_id, 0.0), 4),
        "bought_kwh":  round(bought_kwh, 4),
        "sold_kwh":    round(sold_kwh, 4),
        "spent_eur":   round(spent_eur, 4),
        "earned_eur":  round(earned_eur, 4),
        "net_eur":     round(earned_eur - spent_eur, 4),
        "saving_vs_ceet": round((PRIX_CEET - (spent_eur / max(0.001, bought_kwh))) * bought_kwh, 4) if bought_kwh > 0 else 0,
        "open_orders": {
            "bids":      sum(1 for b in user_bids if b["status"] == "OPEN"),
            "asks":      sum(1 for a in user_asks if a["status"] == "OPEN"),
            "bid_qty":   round(sum(b["remaining_qty"] for b in user_bids if b["status"] == "OPEN"), 2),
            "ask_qty":   round(sum(a["remaining_qty"] for a in user_asks if a["status"] == "OPEN"), 2),
        },
        "transactions_count": len(user_txs),
        "history": list(reversed(user_txs))[:10],
    }


@app.post("/api/v1/fraud/check", tags=["Anti-fraude"])
async def fraud_check(req: FraudCheck):
    """
    Détection fraude : écart déclaré vs mesuré
    Seuil: > 5% → contrôle · > 10% → blocage
    """
    if req.measured_kwh <= 0:
        raise HTTPException(400, "measured_kwh doit être > 0")

    delta_kwh = req.declared_kwh - req.measured_kwh
    delta_pct = abs(delta_kwh) / req.measured_kwh

    is_fraud  = delta_pct > SEUIL_FRAUDE
    is_severe = delta_pct > 0.10

    result = {
        "user_id":          req.user_id,
        "declared_kwh":     req.declared_kwh,
        "measured_kwh":     req.measured_kwh,
        "delta_kwh":        round(delta_kwh, 4),
        "delta_pct":        round(delta_pct * 100, 3),
        "threshold_pct":    SEUIL_FRAUDE * 100,
        "fraud_detected":   is_fraud,
        "severity":         "CRITICAL" if is_severe else "WARNING" if is_fraud else "OK",
        "action":           "Blocage compte + audit terrain" if is_severe else
                            "Vérification manuelle requise" if is_fraud else "Conforme",
        "period_start":     req.period_start,
        "period_end":       req.period_end,
        "timestamp":        datetime.utcnow().isoformat(),
    }

    if is_fraud:
        _fraud_flags.append(result)
        log.warning("fraud_detected", user=req.user_id, delta_pct=result["delta_pct"],
                    severity=result["severity"])

    return result


@app.get("/api/v1/fraud/flags", tags=["Anti-fraude"])
async def list_fraud_flags(limit: int = 50):
    return {
        "flags":   list(reversed(_fraud_flags))[:limit],
        "total":   len(_fraud_flags),
        "severe":  sum(1 for f in _fraud_flags if f["severity"] == "CRITICAL"),
    }


@app.get("/api/v1/market/price-history", tags=["Statistiques"])
async def price_history(limit: int = 100):
    hist = list(reversed(_price_history))[:limit]
    if not hist:
        return {"history": [], "avg_price": PRIX_CEET, "ceet_reference": PRIX_CEET}
    avg  = sum(h["price"] for h in hist) / len(hist)
    vwap = sum(h["price"] * h["qty"] for h in hist) / max(sum(h["qty"] for h in hist), 0.001)
    return {
        "history":        hist,
        "avg_price":      round(avg, 6),
        "vwap":           round(vwap, 6),
        "last_price":     hist[0]["price"] if hist else PRIX_CEET,
        "min_price":      round(min(h["price"] for h in hist), 6),
        "max_price":      round(max(h["price"] for h in hist), 6),
        "ceet_reference": PRIX_CEET,
    }


@app.get("/api/v1/market/stats", tags=["Statistiques"])
async def market_stats():
    all_orders = _bids + _asks
    return {
        "orders": {
            "total":     len(all_orders),
            "open":      sum(1 for o in all_orders if o["status"] == "OPEN"),
            "filled":    sum(1 for o in all_orders if o["status"] == "FILLED"),
            "cancelled": sum(1 for o in all_orders if o["status"] == "CANCELLED"),
            "open_bids": sum(1 for o in _bids if o["status"] == "OPEN"),
            "open_asks": sum(1 for o in _asks if o["status"] == "OPEN"),
        },
        "transactions": {
            "count":        len(_transactions),
            "volume_kwh":   round(_stats_cumulative["total_volume_kwh"], 2),
            "volume_eur":   round(_stats_cumulative["total_volume_eur"], 4),
            "commission":   round(_stats_cumulative["total_commission"], 4),
            "matches":      _stats_cumulative["total_matches"],
            "avg_price":    round(
                _stats_cumulative["total_volume_eur"] / max(0.001, _stats_cumulative["total_volume_kwh"]),
                6) if _stats_cumulative["total_volume_kwh"] > 0 else PRIX_CEET,
        },
        "fraud": {
            "total_flags": len(_fraud_flags),
            "severe":      sum(1 for f in _fraud_flags if f["severity"] == "CRITICAL"),
        },
        "market_params": {
            "prix_ceet_reference":   PRIX_CEET,
            "alpha_perte_pct":       ALPHA_PERTE * 100,
            "commission_pct":        COMMISSION * 100,
            "seuil_fraude_pct":      SEUIL_FRAUDE * 100,
            "prix_min_eur_kwh":      PRIX_MIN_EUR_KWH,
            "prix_max_eur_kwh":      PRIX_MAX_EUR_KWH,
        },
        "compliance": {
            "norm":   "IEC 62257 — Systèmes hybrides hors réseau",
            "reap":   "ECOWAS REAP 2030 — Marché énergie renouvelable",
            "ceet":   "Tarif CEET 2025 Togo — référence marché",
        }
    }


@app.post("/api/v1/users/{user_id}/balance", tags=["Utilisateurs"])
async def update_balance(user_id: str, upd: BalanceUpdate):
    """Mise à jour solde utilisateur (dépôt/retrait)"""
    current = _user_balances.get(user_id, 0.0)
    new_balance = current + upd.amount
    if new_balance < 0:
        raise HTTPException(400, f"Solde insuffisant: {current:.4f}€. Demandé: {upd.amount:.4f}€")
    _user_balances[user_id] = round(new_balance, 6)
    return {"user_id": user_id, "previous": round(current, 4),
            "new_balance": round(new_balance, 4), "change": upd.amount, "reason": upd.reason}


@app.get("/api/v1/users/{user_id}/balance", tags=["Utilisateurs"])
async def get_balance(user_id: str):
    return {"user_id": user_id, "balance_eur": round(_user_balances.get(user_id, 0.0), 4)}


@app.get("/api/v1/users/{user_id}/orders", tags=["Utilisateurs"])
async def get_user_orders(user_id: str, status: Optional[str] = None):
    orders = [o for o in _bids + _asks if o["user_id"] == user_id]
    if status: orders = [o for o in orders if o["status"] == status]
    return {"user_id": user_id, "orders": list(reversed(orders)), "total": len(orders)}
