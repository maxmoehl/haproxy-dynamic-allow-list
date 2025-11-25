#!/usr/bin/env python3

import socket
import ipaddress
import argparse
import sys
import re

SOCKET_PATH = "/tmp/haproxy.sock"
MAP_FILE = "/etc/haproxy/unified-allowlist.map"

def send_command(command):
    """Send a command to HAProxy admin socket and return the response"""
    try:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.connect(SOCKET_PATH)
        sock.sendall((command + "\n").encode())

        response = b""
        while True:
            data = sock.recv(4096)
            if not data:
                break
            response += data

        sock.close()
        return response.decode().strip()
    except Exception as e:
        print(f"Error communicating with HAProxy: {e}", file=sys.stderr)
        sys.exit(1)

def ip_to_binary_string(ip_str):
    """Convert an IP address to a binary string representation"""
    ip = ipaddress.ip_address(ip_str)
    return ''.join(format(byte, '08b') for byte in ip.packed)

def cidr_to_binary_prefix(cidr_str):
    """Convert a CIDR notation to a binary prefix"""
    network = ipaddress.ip_network(cidr_str, strict=False)
    ip_binary = ip_to_binary_string(str(network.network_address))
    prefix_len = network.prefixlen
    return ip_binary[:prefix_len]

def binary_prefix_to_cidr(binary_prefix):
    """Convert a binary prefix back to CIDR notation"""
    prefix_len = len(binary_prefix)

    # Pad to full byte boundary
    padded = binary_prefix.ljust(32, '0')

    # Convert to IP address
    octets = []
    for i in range(0, 32, 8):
        octet = int(padded[i:i+8], 2)
        octets.append(str(octet))

    ip_str = '.'.join(octets)
    return f"{ip_str}/{prefix_len}"

def add_entry(host, cidr):
    """Add a new entry to the allowlist"""
    try:
        binary_prefix = cidr_to_binary_prefix(cidr)
        key = f"{host}|{binary_prefix}"
        command = f"add map {MAP_FILE} {key} 1"
        response = send_command(command)

        if response:
            print(f"Error: {response}", file=sys.stderr)
            sys.exit(1)
        else:
            print(f"✓ Added: {host} {cidr}")
            print(f"  Binary key: {key}")
    except ValueError as e:
        print(f"Error: Invalid CIDR notation: {e}", file=sys.stderr)
        sys.exit(1)

def list_entries():
    """List all entries in human-readable format"""
    command = f"show map {MAP_FILE}"
    response = send_command(command)

    if not response:
        print("Allowlist is empty")
        return

    print(f"{'ID':<20} {'Host':<30} {'CIDR':<20}")
    print("=" * 70)

    for line in response.split('\n'):
        if not line.strip():
            continue

        # Parse format: 0xffffa7adfad0 api.example.com|101011000001000000000000 1
        parts = line.split(maxsplit=2)
        if len(parts) < 2:
            continue

        entry_id = parts[0]
        key_value = parts[1]

        # Split host|binary_prefix
        if '|' in key_value:
            host, binary_prefix = key_value.split('|', 1)
            try:
                cidr = binary_prefix_to_cidr(binary_prefix)
                print(f"{entry_id:<20} {host:<30} {cidr:<20}")
            except Exception as e:
                print(f"{entry_id:<20} {host:<30} [parse error: {binary_prefix}]")
        else:
            print(f"{entry_id:<20} {key_value:<30} [invalid format]")

def delete_entry(entry_id):
    """Delete an entry by its ID"""
    if not entry_id.startswith('0x'):
        if entry_id.startswith('#'):
            entry_id = entry_id[1:]
        else:
            entry_id = f"0x{entry_id}"

    # HAProxy requires # prefix for deletion by ID
    if not entry_id.startswith('#0x'):
        entry_id = f"#{entry_id}"

    command = f"del map {MAP_FILE} {entry_id}"
    response = send_command(command)

    if response:
        print(f"Error: {response}", file=sys.stderr)
        sys.exit(1)
    else:
        print(f"✓ Deleted entry: {entry_id}")

def clear_all():
    """Clear all entries from the allowlist"""
    command = f"clear map {MAP_FILE}"
    response = send_command(command)

    if response:
        print(f"Error: {response}", file=sys.stderr)
        sys.exit(1)
    else:
        print("✓ Cleared all entries")

def main():
    parser = argparse.ArgumentParser(
        description='Manage HAProxy dynamic allowlist',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  # Add an entry
  %(prog)s add api.example.com 172.16.0.0/24
  %(prog)s add admin.example.com 172.21.0.50/32

  # List all entries
  %(prog)s list

  # Delete an entry by ID
  %(prog)s delete 0xffffa7adfad0
  %(prog)s delete ffffa7adfad0

  # Clear all entries
  %(prog)s clear
        '''
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    subparsers.required = True

    # Add command
    add_parser = subparsers.add_parser('add', help='Add a new entry')
    add_parser.add_argument('host', help='Hostname (e.g., api.example.com)')
    add_parser.add_argument('cidr', help='IP address in CIDR notation (e.g., 172.16.0.0/24)')

    # List command
    list_parser = subparsers.add_parser('list', help='List all entries')

    # Delete command
    delete_parser = subparsers.add_parser('delete', help='Delete an entry by ID')
    delete_parser.add_argument('id', help='Entry ID (with or without 0x prefix)')

    # Clear command
    clear_parser = subparsers.add_parser('clear', help='Clear all entries')

    args = parser.parse_args()

    if args.command == 'add':
        add_entry(args.host, args.cidr)
    elif args.command == 'list':
        list_entries()
    elif args.command == 'delete':
        delete_entry(args.id)
    elif args.command == 'clear':
        clear_all()

if __name__ == '__main__':
    main()
