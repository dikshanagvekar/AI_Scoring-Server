from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator

# ---------- Input ----------

class TokenAmount(BaseModel):
    amount: int | float
    amountUSD: float
    address: str
    symbol: str

class SwapTxn(BaseModel):
    document_id: str
    action: Literal["swap"]
    timestamp: int
    caller: str
    protocol: str
    poolId: str
    poolName: str
    tokenIn: TokenAmount
    tokenOut: TokenAmount

class DepositTxn(BaseModel):
    document_id: str
    action: Literal["deposit","withdraw"]
    timestamp: int
    caller: str
    protocol: str
    poolId: str
    poolName: str
    token0: TokenAmount
    token1: TokenAmount

Txn = SwapTxn | DepositTxn

class CategoryBlock(BaseModel):
    protocolType: Literal["dexes"]
    transactions: List[Txn] = Field(default_factory=list)

class WalletMessage(BaseModel):
    wallet_address: str
    data: List[CategoryBlock]

    @field_validator("wallet_address")
    @classmethod
    def lower_addr(cls, v: str) -> str:
        return v.lower()

# ---------- Output ----------

class CategorySuccess(BaseModel):
    category: str
    score: float
    transaction_count: int
    features: Dict[str, float | int | str]

class SuccessMessage(BaseModel):
    wallet_address: str
    zscore: str
    timestamp: int
    processing_time_ms: int
    categories: List[CategorySuccess]

class CategoryFailure(BaseModel):
    category: str
    error: str
    transaction_count: int

class FailureMessage(BaseModel):
    wallet_address: str
    error: str
    timestamp: int
    processing_time_ms: Optional[int]
    categories: List[CategoryFailure]
