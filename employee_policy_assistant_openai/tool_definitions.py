TOOLS = [
    {
        "type": "function",
        "name": "get_leave_balance",
        "description": "Get the employee's current leave balance.",
        "parameters": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string"},
            },
            "required": ["employee_id"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "get_carry_forward_policy",
        "description": "Retrieve the company leave carry-forward policy.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
        "strict": True,
    },
]
