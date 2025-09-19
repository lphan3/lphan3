from smartcard.System import readers
from smartcard.util import toHexString

r = readers()
if not r:
    print("No readers found")
    exit()

reader = r[0].createConnection()
reader.connect()

# ACR122U reset command (Escape command)
# Format: [CLA, INS, P1, P2, Lc, Data...]
# For ACR122U, you can use 0xFF 0x00 0x52 0x00 0x00
reset_command = [0xFF, 0x00, 0x52, 0x00, 0x00]

response, sw1, sw2 = reader.transmit(reset_command)
print("Reset response:", toHexString(response), hex(sw1), hex(sw2))
