
import uuid

ALLOWED_TASKS = frozenset({
    "DOCUMENT_SUMMARY",
    "DOCUMENT_ANALYSIS",
    "REPORT_DRAFT",
    "EMAIL_DRAFT",
    "TEXT_CLASSIFICATION",
    "DATA_ANALYSIS",
    "TASK_PLANNING"
})

MAX_INPUT_LENGTH = 200000


def prepare_task(task_type, content):

    if type(task_type) is not str:

        return {
            "status": "REJECTED_TASK_TYPE"
        }

    if task_type not in ALLOWED_TASKS:

        return {
            "status": "BLOCKED_TASK"
        }

    if (
        type(content) is not str
        or not content.strip()
        or len(content) > MAX_INPUT_LENGTH
    ):

        return {
            "status": "INVALID_INPUT"
        }

    return {
        "status": "READY_FOR_DRAFT",
        "task_id": uuid.uuid4().hex,
        "task_type": task_type,
        "content": content.strip(),
        "user_review_required": True,
        "external_execution_allowed": False,
        "external_mutation_allowed": False,
        "production_ready": False
    }


def prepare_result(task, output):

    if type(task) is not dict:

        return {
            "status": "INVALID_TASK"
        }

    if (
        task.get("status") != "READY_FOR_DRAFT"
        or task.get("task_type") not in ALLOWED_TASKS
        or task.get("external_execution_allowed")
            is not False
        or task.get("external_mutation_allowed")
            is not False
    ):

        return {
            "status": "BLOCKED_TASK"
        }

    if (
        type(output) is not str
        or not output.strip()
    ):

        return {
            "status": "INVALID_OUTPUT"
        }

    return {
        "status": "DRAFT_READY",
        "task_id": task["task_id"],
        "task_type": task["task_type"],
        "output": output,
        "user_review_required": True,
        "external_execution_allowed": False,
        "external_mutation_allowed": False,
        "production_ready": False
    }
