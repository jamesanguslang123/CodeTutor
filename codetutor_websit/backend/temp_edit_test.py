import requests, json
run_url='http://127.0.0.1:5000/edit'
payload={
    "instruction": "Add a comment explaining the function.",
    "code": "def hello():\n    return 'hi'"
}
resp=requests.post(run_url,json=payload)
print('status', resp.status_code)
print('response', resp.json())
