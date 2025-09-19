import requests

r = requests.get("https://script.google.com/macros/s/AKfycbxilwaLP6vhlblFZ6Dn2H24lJND3kklGxZIKAWGsSVbx_t2yFZjMXKHKxtY4zkpHVaz/exec")
print(r.status_code)
