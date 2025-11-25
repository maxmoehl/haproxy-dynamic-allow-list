#!/usr/bin/env python3

import ipaddress
import sys

def ip_to_binary_string(ip_str):
    """Convert an IP address to a binary string representation"""
    ip = ipaddress.ip_address(ip_str)
    if ip.version == 4:
        return ''.join(format(byte, '08b') for byte in ip.packed)
    else:
        return ''.join(format(byte, '08b') for byte in ip.packed)

def cidr_to_binary_prefix(cidr_str):
    """Convert a CIDR notation to a binary prefix"""
    network = ipaddress.ip_network(cidr_str, strict=False)
    ip_binary = ip_to_binary_string(str(network.network_address))
    prefix_len = network.prefixlen
    return ip_binary[:prefix_len]

def generate_allowlist_entry(host, cidr):
    """Generate an allowlist entry in the format: host|binary_ip_prefix"""
    binary_prefix = cidr_to_binary_prefix(cidr)
    return f"{host}|{binary_prefix}"

if __name__ == "__main__":
    # Test with IPs in 172.16.0.0/12 range
    entries = [
        ("api.example.com", "172.16.0.0/24"),
        ("api.example.com", "172.17.0.0/24"),
        ("api.example.com", "172.18.0.100/32"),
        ("web.example.com", "172.19.0.0/24"),
        ("web.example.com", "172.20.0.0/24"),
        ("admin.example.com", "172.21.0.50/32"),
        ("admin.example.com", "172.22.0.0/24"),
    ]

    print("# Unified allowlist with host|binary_ip_prefix format")
    print("# Format: host|binary_ip_prefix 1")
    print()

    for host, cidr in entries:
        entry = generate_allowlist_entry(host, cidr)
        print(f"{entry} 1")

    print("\n# Test conversions:")
    print(f"# 172.16.0.50 (in 172.16.0.0/24) -> {ip_to_binary_string('172.16.0.50')}")
    print(f"# 172.16.0.0/24 prefix -> {cidr_to_binary_prefix('172.16.0.0/24')}")
