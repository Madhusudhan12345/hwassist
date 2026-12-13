"""Creates the sample Linux command outputs used for testing on Windows."""
import os

os.makedirs("fixtures", exist_ok=True)

files = {
    "lscpu_json.txt": '''{
   "lscpu": [
      {"field": "Architecture:", "data": "x86_64"},
      {"field": "CPU(s):", "data": "12"},
      {"field": "Model name:", "data": "12th Gen Intel(R) Core(TM) i5-12500H"},
      {"field": "Thread(s) per core:", "data": "2"},
      {"field": "Core(s) per socket:", "data": "6"},
      {"field": "Socket(s):", "data": "1"},
      {"field": "CPU max MHz:", "data": "4500.0000"}
   ]
}
''',
    "free.txt": '''               total        used        free      shared  buff/cache   available
Mem:     16616378368  6123456789  4000000000   400000000  6492921579 10000000000
Swap:     2147479552           0  2147479552
''',
    "lsblk_json.txt": '''{
   "blockdevices": [
      {"name": "nvme0n1", "type": "disk", "size": 512110190592, "rota": false, "tran": "nvme", "model": "Samsung SSD 970 EVO Plus 500GB",
         "children": [{"name": "nvme0n1p1", "type": "part", "size": 536870912, "rota": false, "tran": null, "model": null}]},
      {"name": "sda", "type": "disk", "size": 1000204886016, "rota": true, "tran": "sata", "model": "ST1000LM035-1RK172"}
   ]
}
''',
    "lspci.txt": '''00:02.0 "VGA compatible controller" "Intel Corporation" "Alder Lake-P GT2 [Iris Xe Graphics]" -r0c "Lenovo" "Device 3a58"
00:1f.3 "Audio device" "Intel Corporation" "Alder Lake PCH-P High Definition Audio Controller" -r01 "Lenovo" "Device 3a58"
01:00.0 "3D controller" "NVIDIA Corporation" "GA107M [GeForce RTX 3050 Mobile]" -ra1 "Lenovo" "Device 3a58"
''',
}

for name, content in files.items():
    with open("fixtures/" + name, "w", newline="\n", encoding="utf-8") as f:
        f.write(content)

dmi = "# dmidecode 3.3\nGetting SMBIOS data from sysfs.\nSMBIOS 3.4.0 present.\n\n"
dmi += "Handle 0x0031, DMI type 16, 23 bytes\nPhysical Memory Array\n\tLocation: System Board Or Motherboard\n\tUse: System Memory\n\tMaximum Capacity: 64 GB\n\tNumber Of Devices: 2\n\n"
dmi += "Handle 0x0032, DMI type 17, 92 bytes\nMemory Device\n\tLocator: Controller0-ChannelA-DIMM0\n\tSize: 16 GB\n\tType: DDR4\n\tSpeed: 3200 MT/s\n\n"
dmi += "Handle 0x0033, DMI type 17, 92 bytes\nMemory Device\n\tLocator: Controller1-ChannelA-DIMM0\n\tSize: No Module Installed\n\tType: Unknown\n\tSpeed: Unknown\n\n"
with open("fixtures/dmidecode_memory.txt", "w", newline="\n", encoding="utf-8") as f:
    f.write(dmi)

print("Fixtures created in the fixtures folder.")