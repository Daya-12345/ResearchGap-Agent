import urllib.request
import json
req1 = urllib.request.Request('http://127.0.0.1:8000/auth/signup', data=b'{"username":"test1234","password":"password"}', headers={'Content-Type': 'application/json'})
try:
    urllib.request.urlopen(req1)
except Exception as e:
    pass

req = urllib.request.Request('http://127.0.0.1:8000/auth/login', data=b'username=test1234&password=password')
req.add_header('Content-Type', 'application/x-www-form-urlencoded')
try:
    response = urllib.request.urlopen(req)
    token = json.loads(response.read())['access_token']
    
    req2 = urllib.request.Request('http://127.0.0.1:8000/projects')
    req2.add_header('Authorization', 'Bearer ' + token)
    response2 = urllib.request.urlopen(req2)
    print('SUCCESS! Code:', response2.getcode())
    print(response2.read().decode())
except Exception as e:
    print('Error:', e)
    if hasattr(e, 'read'):
        print(e.read().decode())
