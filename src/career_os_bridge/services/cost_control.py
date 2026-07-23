from dataclasses import dataclass


class BudgetExceededError(RuntimeError):
    pass


@dataclass
class CostTracker:
    monthly_budget: float
    spent: float = 0

    def __post_init__(self) -> None:
        if self.monthly_budget <= 0:
            raise ValueError("monthly budget must be positive")

    def record(self, amount: float) -> None:
        if amount < 0:
            raise ValueError("cost cannot be negative")
        self.spent += amount

    @property
    def should_warn(self) -> bool:
        return self.spent >= self.monthly_budget * 0.8

    def ensure_allowed(self, essential: bool = False) -> None:
        if self.spent >= self.monthly_budget and not essential:
            raise BudgetExceededError("monthly budget reached")

