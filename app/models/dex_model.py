from __future__ import annotations
from typing import Dict, Any, List
from dataclasses import dataclass
import math
from .utils import safe_div

@dataclass
class DexFeatures:
    total_deposit_usd: float = 0.0
    total_swap_volume: float = 0.0
    num_deposits: int = 0
    num_withdraws: int = 0
    num_swaps: int = 0
    unique_pools: int = 0
    avg_hold_time_days: float = 0.0

def _days(secs: int) -> float:
    return secs / 86400.0

def compute_features(category_block: Dict[str, Any]) -> DexFeatures:
    txns: List[Dict[str, Any]] = category_block.get("transactions", [])
    pools = set()
    deposits: List[int] = []
    withdraws: List[int] = []
    total_deposit_usd = 0.0
    total_swap_usd = 0.0
    swaps = 0
    deps = 0
    wds = 0

    for t in txns:
        pools.add(t["poolId"])
        if t["action"] == "swap":
            total_swap_usd += float(t["tokenIn"]["amountUSD"])
            swaps += 1
        elif t["action"] in ("deposit", "withdraw"):
            usd = float(t["token0"]["amountUSD"]) + float(t["token1"]["amountUSD"])
            if t["action"] == "deposit":
                total_deposit_usd += usd
                deps += 1
                deposits.append(int(t["timestamp"]))
            else:
                wds += 1
                withdraws.append(int(t["timestamp"]))

    # crude hold time: mean(closest withdraw - deposit) if present, else 15.5 default
    deposits.sort(); withdraws.sort()
    i=j=0; spans=[]
    while i < len(deposits) and j < len(withdraws):
        if withdraws[j] >= deposits[i]:
            spans.append(withdraws[j]-deposits[i]); i+=1; j+=1
        else:
            j+=1
    avg_hold_days = _days(sum(spans)/len(spans)) if spans else 15.5

    return DexFeatures(
        total_deposit_usd=round(total_deposit_usd,2),
        total_swap_volume=round(total_swap_usd,2),
        num_deposits=deps,
        num_withdraws=wds,
        num_swaps=swaps,
        unique_pools=len(pools),
        avg_hold_time_days=round(avg_hold_days,2)
    )

def score_lp(f: DexFeatures) -> float:
    # Example: more deposits, longer holding, more pools → higher
    base = (
        min(f.total_deposit_usd/1000, 5) * 120 +
        min(f.num_deposits, 10) * 30 +
        min(f.unique_pools, 10) * 25 +
        min(f.avg_hold_time_days/30, 3) * 80
    )
    return min(base, 1000.0)

def score_swap(f: DexFeatures) -> float:
    base = (
        min(f.total_swap_volume/2000, 5) * 120 +
        min(f.num_swaps, 50) * 12 +
        min(f.unique_pools, 10) * 20
    )
    return min(base, 1000.0)

def combine_scores(lp: float, swap: float) -> float:
    # Weighted average (hint suggests combine)
    return 0.6 * lp + 0.4 * swap

def normalize_to_0_1000(x: float) -> float:
    # Already roughly bounded; still clamp
    return max(0.0, min(1000.0, float(x)))

def tags_for_user(f: DexFeatures, lp: float, swap: float) -> List[str]:
    t = []
    if f.total_deposit_usd > 50000: t.append("Whale LP")
    if f.num_swaps > 100: t.append("Active Trader")
    if f.avg_hold_time_days > 60: t.append("HODLer")
    if not t: t.append("Regular User")
    return t

def score_category(category_block: Dict[str, Any]) -> tuple[float, Dict[str, Any]]:
    f = compute_features(category_block)
    lp = score_lp(f)
    sw = score_swap(f)
    combined = normalize_to_0_1000(combine_scores(lp, sw))
    features_dict = {
        "total_deposit_usd": f.total_deposit_usd,
        "total_swap_volume": f.total_swap_volume,
        "num_deposits": f.num_deposits,
        "num_swaps": f.num_swaps,
        "avg_hold_time_days": f.avg_hold_time_days,
        "unique_pools": f.unique_pools
    }
    return combined, features_dict
