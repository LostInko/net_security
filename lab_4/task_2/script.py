import zlib

# Part 1: Raw bytes extracted from Wireshark
counter   = bytes.fromhex("3403")
challenge = bytes.fromhex("26017af0")
ct_cmd    = bytes.fromhex("05418440242c4a1f228c29")
ct_status = bytes.fromhex("07418440242c4a363313be")

# status 0x00 + counter + challenge)
header = b"\x00" + counter + challenge

# Compute the 32-bit CRC checksum over those 7 bytes
crc_int = zlib.crc32(header) & 0xffffffff

# Pack the CRC integer into 4 bytes (both little-endian and big-endian)
crc_little = crc_int.to_bytes(4, "little")
crc_big    = crc_int.to_bytes(4, "big")

# Assemble the two 11-byte plaintext Status candidates
pt_status_little = header + crc_little
pt_status_big    = header + crc_big

# XOR each plaintext candidate with the captured Status ciphertext to get candidate keys
key_little = bytes(a ^ b for a, b in zip(pt_status_little, ct_status))
key_big    = bytes(a ^ b for a, b in zip(pt_status_big, ct_status))

print("Header (7 bytes):      ", header.hex())
print("CRC-32 integer:        ", hex(crc_int))
print("Candidate Key (Little):", key_little.hex())
print("Candidate Key (Big):   ", key_big.hex())




for label, key in [("Little-endian", key_little), ("Big-endian", key_big)]:
    # Perform xor decrytpion byte by byte
    pt_cmd = bytes(a ^ b for a, b in zip(ct_cmd, key))
    
    # Split the unlocked 11-byte command into its parts
    opcode_byte   = pt_cmd[0]      # Byte 0: the secret command code
    first_7_bytes = pt_cmd[:7]     # Bytes 0..6: opcode + counter + challenge
    cmd_crc_bytes = pt_cmd[7:]     # Bytes 7..10: the 4-byte checksum inside the command
    
    # Calculate what the CRC-32 of the first 7 bytes SHOULD be
    expected_crc_int = zlib.crc32(first_7_bytes) & 0xffffffff
    endian_mode      = "little" if label == "Little-endian" else "big"
    expected_crc     = expected_crc_int.to_bytes(4, endian_mode)
    
    print(f"=== {label} ===")
    print("Key:              ", key.hex())
    print("Unlocked Command: ", pt_cmd.hex())
    print("Opcode byte:      ", hex(opcode_byte))
    print("Is CRC valid?:    ", cmd_crc_bytes == expected_crc)
    
    
    import zlib

KEY = bytes.fromhex("077587662556ba962ac217")

# All 7 connections extracted from your tshark output:
# (counter_hex, challenge_hex, encrypted_cmd_hex, encrypted_status_hex)
connections = [
    ("3403", "26017af0", "05418440242c4a1f228c29", "07418440242c4a363313be"),
    ("3503", "916399d6", "064284f746cf6c930658f2", "074284f746cf6c270d2f54"),
    ("3603", "c8edfd93", "054384aec8ab29b5a26552", "074384aec8ab299cb3fac5"),
    ("3703", "50ac606e", "064c84368936d4b75e949c", "074c84368936d40355e33a"),
    ("3803", "9cc3868a", "054d84fae6d030273873b6", "074d84fae6d0300e29ec21"),
    ("3903", "9e94ef6c", "064e84f8b1b9d60937a33f", "074e84f8b1b9d6bd3cd499"),
    ("3a03", "adba8d48", "054f84cb9fdbf2602f927e", "074f84cb9fdbf2493e0de9"),
]

max_counter = 0

for i, (cnt_hex, chal_hex, cmd_hex, stat_hex) in enumerate(connections, start=1):
    # 1. Convert the 2-byte little-endian counter into a normal decimal number
    cnt_num = int.from_bytes(bytes.fromhex(cnt_hex), "little")
    max_counter = max(max_counter, cnt_num)

    # 2. Decrypt both 11-byte frames by XORing with KEY
    pt_cmd  = bytes(a ^ b for a, b in zip(bytes.fromhex(cmd_hex), KEY))
    pt_stat = bytes(a ^ b for a, b in zip(bytes.fromhex(stat_hex), KEY))

    # 3. Verify the CRC-32 checksum of the decrypted command
    expected_crc = (zlib.crc32(pt_cmd[:7]) & 0xFFFFFFFF).to_bytes(4, "little")
    crc_ok = (pt_cmd[7:] == expected_crc)

    print(
        f"Conn {i} | Counter: {cnt_num} ({cnt_hex}) | "
        f"Opcode: {hex(pt_cmd[0])} | Status: {hex(pt_stat[0])} | CRC OK: {crc_ok}"
    )

print(f"\nHighest counter: {max_counter} -> Next valid counter: {max_counter + 1}")