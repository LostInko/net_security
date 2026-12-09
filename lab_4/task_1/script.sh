#!/bin/bash

PCAP="capture-6.pcap"

tshark -r - -Y "btle.access_address == 0xe8d59fc2 && btatt.opcode == 0x1b && btatt.handle == 0x002e" \
       -T "fields" -e frame.number -e btatt.value < "$PCAP" > log.tsv
       
wc -l log.tsv

echo "capture finished"