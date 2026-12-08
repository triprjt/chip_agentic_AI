def get_leave_balance(employee_id: str):
    return {
        "annual_leaves": 24,
        "used_leaves": 8,
        "remaining_leaves": 16,
    }


def get_carry_forward_policy():
    return {
        "maximum_carry_forward": 10,
        "excess_leaves": "expire",
    }


TOOL_REGISTRY = {
    "get_leave_balance": get_leave_balance,
    "get_carry_forward_policy": get_carry_forward_policy,
}
