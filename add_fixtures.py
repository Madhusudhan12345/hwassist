"""Adds the motherboard/system/BIOS sample output used for testing on Windows."""
import os

os.makedirs("fixtures", exist_ok=True)

text = (
    "# dmidecode 3.3\nGetting SMBIOS data from sysfs.\nSMBIOS 3.4.0 present.\n\n"
    "Handle 0x0000, DMI type 0, 26 bytes\nBIOS Information\n"
    "\tVendor: LENOVO\n\tVersion: K5CN35WW\n\tRelease Date: 03/14/2022\n\n"
    "Handle 0x0001, DMI type 1, 27 bytes\nSystem Information\n"
    "\tManufacturer: LENOVO\n\tProduct Name: 82RB\n\tVersion: IdeaPad Gaming 3 15IAH7\n"
    "\tSerial Number: SN-FAKE-0001\n\n"
    "Handle 0x0002, DMI type 2, 15 bytes\nBase Board Information\n"
    "\tManufacturer: LENOVO\n\tProduct Name: LNVNB161216\n\tVersion: SDK0R32862 WIN\n"
    "\tSerial Number: SN-FAKE-0002\n\n"
)
with open("fixtures/dmidecode_system.txt", "w", newline="\n", encoding="utf-8") as f:
    f.write(text)
print("Added fixtures/dmidecode_system.txt")