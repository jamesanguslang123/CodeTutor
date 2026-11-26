import sys, os, json, requests, time
sys.path.append('c:/James code/codetutor_websit/backend')
from executor import execute_code, get_status
code='print(1)'
res=execute_code(code)
print('exec result:', res)
time.sleep(0.5)
url='http://127.0.0.1:5000/status'
resp=requests.post(url, json={'session_id': res['session_id']})
print('HTTP status:', resp.status_code)
print('JSON:', resp.json())
