from typing import Optional

from app.agents.base_executive import BaseExecutive
from app.agents.executives.ceo import CEO
from app.agents.executives.cto import CTO
from app.agents.executives.finance_operations import FinanceOperations
from app.agents.executives.growth_marketing import GrowthMarketing
from app.agents.executives.investor_risk import InvestorRiskAdvisor
from app.agents.executives.product_designer import ProductDesigner
from app.agents.executives.product_manager import ProductManager
from app.agents.executives.red_team import RedTeam

EXECUTIVE_REGISTRY: dict[str, BaseExecutive] = {
    executive.role: executive
    for executive in (
        CEO(),
        CTO(),
        ProductManager(),
        ProductDesigner(),
        GrowthMarketing(),
        FinanceOperations(),
        InvestorRiskAdvisor(),
        RedTeam(),
    )
}


def get_executive(role: str) -> Optional[BaseExecutive]:
    return EXECUTIVE_REGISTRY.get(role)


def get_executives(roles: list[str]) -> dict[str, BaseExecutive]:
    return {role: EXECUTIVE_REGISTRY[role] for role in roles if role in EXECUTIVE_REGISTRY}
