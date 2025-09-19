import requests
import json
from datetime import datetime

url = "https://script.google.com/macros/s/AKfycbxMGsLS_06d_oLGuxy4PeI8fuZ6rknUr4qXvM-Je8Dsz9sTH8lZdbQLDVqRC0M_BX3fhw/exec"
data = {
    "tag_id": "2bb3c104",
    "timestamp": "9/15/2025 8:27:06"#datetime.now().strftime("%m-%d-%Y %H:%M:%S")
}

response = requests.post(url, data=json.dumps(data))
print(response.text)
