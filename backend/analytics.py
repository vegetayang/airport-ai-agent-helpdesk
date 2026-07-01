from collections import Counter
from typing import Dict

class InMemoryAnalytics:
    def __init__(self) -> None:
        self.total_enquiries = 0
        self.category_counts = Counter()
        self.escalation_count = 0

    def record(self, category: str, escalate: bool) -> None:
        self.total_enquiries += 1
        self.category_counts[category] += 1
        if escalate:
            self.escalation_count += 1

    def snapshot(self) -> Dict:
        return {
            "total_enquiries": self.total_enquiries,
            "category_counts": dict(self.category_counts),
            "escalation_count": self.escalation_count,
        }

analytics_store = InMemoryAnalytics()
