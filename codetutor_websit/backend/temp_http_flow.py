import requests, json
run_url='http://127.0.0.1:5000/run'
code='print(1)'
run_resp=requests.post(run_url, json={'code': code})
print('run status', run_resp.status_code)
print('run body', run_resp.json())
if run_resp.status_code==200:
    sid=run_resp.json()['session_id']
    status_url='http://127.0.0.1:5000/status'
    status_resp=requests.post(status_url, json={'session_id': sid})
    print('status status', status_resp.status_code)
    print('status body', status_resp.json())
