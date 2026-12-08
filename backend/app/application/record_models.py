"""
Record models for the entity names that name-addressed endpoints accept.

Workflow transitions (`/api/workflow/{entity}/transitions`) and email notify take an entity
name from the URL or body. Only the names listed here resolve to a record. Add a name here
when a new workflow-enabled or notifiable record model is introduced.
"""
from app.modules.inventory.models import PurchaseReceipt, PurchaseRequest
from app.modules.project_tasks.models import Task

RECORD_MODELS: dict[str, type] = {
    "task": Task,
    "purchase_request": PurchaseRequest,
    "purchase_receipt": PurchaseReceipt,
}
