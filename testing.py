import nfc
import requests

def on_connect(tag):
    tag_id = str(tag).replace(":", "")
    print(f"Tag detected: {tag_id}")
    
    # Send to Google Sheet webhook
    data = {"tag_id": tag_id, "timestamp": ""}
    requests.post("https://script.google.com/macros/s/AKfycbzma3sW-KvM8P9SMPvZT8f9pxL4BsIG4RRu1wbQE5I_XGBrgRMwFdVGhWqtBGe6d6BO8Q/exec_URL", json=data)
    return True

clf = nfc.ContactlessFrontend('usb')
while True:
    clf.connect(rdwr={'on-connect': on_connect})

#data = {"tag_id": "123456", "timestamp": ""}
#requests.post("https://script.google.com/macros/s/AKfycbzma3sW-KvM8P9SMPvZT8f9pxL4BsIG4RRu1wbQE5I_XGBrgRMwFdVGhWqtBGe6d6BO8Q/exec", json=data)