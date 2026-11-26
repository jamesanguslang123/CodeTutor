from ai import explain_error

code = "print(hello)"
error = "NameError: name 'hello' is not defined"

explanation = explain_error(code, error)

print(explanation)