log_pieces = {}

with open("log.tsv") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        frame_num, hexval = line.split("\t")
        raw = bytes.fromhex(hexval)
        seq = int.from_bytes(raw[0:2], "little")
        text = raw[2:]
        log_pieces[seq] = text   

full_log = b"".join(log_pieces[seq] for seq in sorted(log_pieces))
print(full_log.decode(errors="replace"))