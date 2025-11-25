# HAProxy Dynamic Allow-List System

> ⚠️ **DISCLAIMER**: This is a vibe-coded proof-of-concept built in a single session with Claude (Anthropic's Sonnet 4.5). It demonstrates the technical feasibility of dynamic host-based IP allow-listing with HAProxy, but should NOT be used in production without thorough security review, testing, and hardening. You have been warned! 🚨
>
> _Vibe-coded with ❤️ by [Claude](https://claude.ai) and a human with too much coffee ☕_

---

This project implements a host-based IP allow-listing system using HAProxy with **unified allowlist** support. Using binary IP prefix matching, you can manage dynamic hosts and their allowlists through a single map file without restarting HAProxy.

## Architecture

- **Host Identification**: Extracted from the `Host` header
- **Client IP**: Real source IP from `src` fetch (automatically captured by HAProxy)
- **Binary Prefix Matching**: IPs are converted to binary strings for longest prefix matching
- **Unified Allowlist**: Single map file with `host|binary_ip_prefix` format
- **Dynamic Management**: Python CLI tool for easy allowlist management
- **Admin Socket**: Available at `/tmp/haproxy.sock` for runtime configuration

## Key Features

### Binary IP Prefix Matching

The system uses HAProxy's `base2` converter and `map_beg_int` for longest prefix matching:

1. Client IP is converted to binary string using `src,base2`
2. Combined key is created: `host|binary_ip`
3. Map lookup performs longest prefix match
4. Returns `1` if allowed, `0` if denied

This allows:
- **Dynamic host addition** without config changes
- **Efficient prefix matching** for CIDR ranges
- **Single unified allowlist** for all hosts

## Project Structure

```
.
├── haproxy.cfg                  # HAProxy configuration with binary prefix matching
├── unified-allowlist.map        # Unified allowlist (host|binary_ip format)
├── docker-compose.yml           # Docker Compose setup
├── Dockerfile                   # Custom HAProxy image with Python
├── manage-allowlist.py          # Python CLI for allowlist management
├── generate-allowlist.py        # Helper script to generate binary entries
└── test-real-ips.sh            # Test script with real client IPs
```

## Running the System

### Start HAProxy

```bash
docker-compose up -d
```

### View Logs

```bash
docker logs -f haproxy-allowlist
```

### Stop HAProxy

```bash
docker-compose down
```

## Managing the Allowlist

### Python CLI Tool

The `manage-allowlist` command provides a user-friendly interface to manage the allowlist without dealing with binary strings.

#### List All Entries

```bash
docker exec haproxy-allowlist manage-allowlist list
```

Output:
```
ID                   Host                           CIDR
======================================================================
0xffffb9473ad0       api.example.com                172.16.0.0/24
0xffffb9473b70       api.example.com                172.17.0.0/24
0xffffb9473c10       api.example.com                172.18.0.100/32
0xffffb9473cb0       web.example.com                172.19.0.0/24
```

#### Add New Entry

```bash
# Add a /24 network
docker exec haproxy-allowlist manage-allowlist add api.example.com 172.16.0.0/24

# Add a single IP
docker exec haproxy-allowlist manage-allowlist add admin.example.com 172.21.0.50/32

# Add a new host dynamically
docker exec haproxy-allowlist manage-allowlist add newhost.example.com 172.23.0.0/24
```

Output:
```
✓ Added: api.example.com 172.16.0.0/24
  Binary key: api.example.com|101011000001000000000000
```

#### Delete Entry by ID

```bash
# Get the ID from the list command
docker exec haproxy-allowlist manage-allowlist delete 0xffffb9473ad0

# Or without the 0x prefix
docker exec haproxy-allowlist manage-allowlist delete ffffb9473ad0
```

Output:
```
✓ Deleted entry: #0xffffb9473ad0
```

#### Clear All Entries

```bash
docker exec haproxy-allowlist manage-allowlist clear
```

### Raw Admin Socket Commands

For direct HAProxy socket access (useful for debugging or integration):

#### Show Map Contents

```bash
docker exec haproxy-allowlist sh -c "echo 'show map /etc/haproxy/unified-allowlist.map' | socat stdio /tmp/haproxy.sock"
```

#### Add Entry Manually

```bash
# Note: You need to provide the binary prefix yourself
docker exec haproxy-allowlist sh -c "echo 'add map /etc/haproxy/unified-allowlist.map host|101011000001000000000000 1' | socat stdio /tmp/haproxy.sock"
```

#### Delete Entry

```bash
docker exec haproxy-allowlist sh -c "echo 'del map /etc/haproxy/unified-allowlist.map #0xffffb9473ad0' | socat stdio /tmp/haproxy.sock"
```

## Testing

### Run Automated Tests

```bash
./test-real-ips.sh
```

Output:
```
=== Testing HAProxy Dynamic Allow List with Real Source IPs ===

Test 1: api.example.com from allowed IP 172.16.0.50
API Backend: Request allowed for 172.16.0.50 from api.example.com

Test 2: api.example.com from allowed IP 172.17.0.100
API Backend: Request allowed for 172.17.0.100 from api.example.com

Test 3: api.example.com from denied IP 172.25.99.99
Access denied: IP 172.25.99.99 not allowed for host api.example.com
```

### Manual Testing

From host machine:
```bash
curl -H "Host: api.example.com" http://localhost:8080/
```

From specific client containers:
```bash
# From allowed client
docker exec client-api-allowed curl -H "Host: api.example.com" http://172.30.0.2:8080/

# From denied client
docker exec client-denied curl -H "Host: api.example.com" http://172.30.0.2:8080/
```

## How It Works

### Request Flow

1. **Client connects** to HAProxy
2. **Source IP extracted**: `src` fetch gets real client IP
3. **IP converted to binary**: `src,base2` produces binary string (e.g., `10101100000100000000000000110010`)
4. **Combined key created**: `host|binary_ip` (e.g., `api.example.com|10101100000100000000000000110010`)
5. **Prefix match performed**: `map_beg_int` does longest prefix match against allowlist
6. **Decision made**:
   - Match found → Returns `1` → Request allowed
   - No match → Returns `0` → Request denied with HTTP 403

### Binary Prefix Matching Example

```
Client IP: 172.16.0.50
Binary:    10101100000100000000000000110010

Allowlist entry: 172.16.0.0/24
Binary prefix:   101011000001000000000000  (24 bits)

Match: ✓ (first 24 bits match)
Result: Request allowed
```

### Map File Format

The unified allowlist uses this format:
```
host|binary_ip_prefix value
```

Example:
```
api.example.com|101011000001000000000000 1
api.example.com|101011000001000100000000 1
web.example.com|101011000001001100000000 1
```

## Next Steps: Go Program Integration

The Go program will:

1. **Connect to admin socket** at `/tmp/haproxy.sock`
2. **Provide REST API** for allowlist management
3. **Handle CIDR conversion** to binary format
4. **Monitor and log** access patterns
5. **Persist changes** to map file on disk
6. **Reload HAProxy** gracefully when needed

### Example Go Code

```go
package main

import (
    "bufio"
    "fmt"
    "net"
)

func sendHAProxyCommand(socketPath, command string) (string, error) {
    conn, err := net.Dial("unix", socketPath)
    if err != nil {
        return "", err
    }
    defer conn.Close()

    fmt.Fprintf(conn, "%s\n", command)

    scanner := bufio.NewScanner(conn)
    var response string
    for scanner.Scan() {
        response += scanner.Text() + "\n"
    }

    return response, scanner.Err()
}

func main() {
    // Show current allowlist
    result, _ := sendHAProxyCommand(
        "/tmp/haproxy.sock",
        "show map /etc/haproxy/unified-allowlist.map",
    )
    fmt.Println(result)
}
```

## Advantages Over Traditional Approach

### Traditional (Per-Host Map Files)

- ❌ Requires config change to add new host
- ❌ Requires HAProxy reload
- ❌ Multiple map files to manage
- ❌ Cannot add hosts dynamically

### Unified Binary Prefix Matching

- ✅ Add new hosts without config changes
- ✅ No HAProxy reload needed
- ✅ Single map file for all hosts
- ✅ Fully dynamic host and IP management
- ✅ Efficient longest prefix matching

## Troubleshooting

### Check HAProxy is running

```bash
docker ps | grep haproxy
```

### Check allowlist is loaded

```bash
docker exec haproxy-allowlist manage-allowlist list
```

### Check socket is accessible

```bash
docker exec haproxy-allowlist ls -la /tmp/haproxy.sock
```

### View recent logs

```bash
docker logs haproxy-allowlist --tail 50
```

### Test connectivity from client

```bash
docker exec client-api-allowed curl -v http://172.30.0.2:8080/
```

## Security Considerations

- Admin socket should be protected with appropriate file permissions
- In production, run HAProxy as non-root user with socket access
- Consider rate limiting on the admin socket
- Validate all CIDR inputs before adding to allowlist
- Monitor allowlist size for DoS prevention
- Consider using TLS between clients and HAProxy
