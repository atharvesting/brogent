from brogent.tools.tool_core import Tool, ToolResult, ToolError


def calculate_gcf(a, b):
    while b:
        a, b = b, a % b
    return a

calculate_gcf = Tool(
    name="calculate_gcf",
    description="Calculates the Greatest Common Factor (GCF) of two positive integers using the Euclidean algorithm.",
    func=calculate_gcf,
    arguments=[['a', 'int'], ['b', 'int']]
)


def validate_email(email): return email.count('@') == 1 and '.' in email.split('@')[1]

validate_email = Tool(
    name='validate_email',
    description='Validates email addresses',
    func=validate_email,
    arguments=[['email', 'str']],
)
