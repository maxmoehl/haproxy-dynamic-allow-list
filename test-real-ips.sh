#!/bin/bash

echo "=== Testing HAProxy Dynamic Allow List with Real Source IPs ==="
echo

echo "Test 1: api.example.com from allowed IP 172.16.0.50"
docker exec client-api-allowed curl -s -H "Host: api.example.com" http://172.30.0.2:8080/
echo

echo "Test 2: api.example.com from allowed IP 172.17.0.100"
docker exec client-api-allowed2 curl -s -H "Host: api.example.com" http://172.30.0.2:8080/
echo

echo "Test 3: api.example.com from denied IP 172.25.99.99"
docker exec client-denied curl -s -H "Host: api.example.com" http://172.30.0.2:8080/
echo

echo "Test 4: web.example.com from allowed IP 172.19.0.50"
docker exec client-web-allowed curl -s -H "Host: web.example.com" http://172.30.0.2:8080/
echo

echo "Test 5: web.example.com from denied IP 172.16.0.50 (allowed for api, not web)"
docker exec client-api-allowed curl -s -H "Host: web.example.com" http://172.30.0.2:8080/
echo

echo "Test 6: admin.example.com from allowed IP 172.21.0.50"
docker exec client-admin-allowed curl -s -H "Host: admin.example.com" http://172.30.0.2:8080/
echo

echo "Test 7: admin.example.com from denied IP 172.25.99.99"
docker exec client-denied curl -s -H "Host: admin.example.com" http://172.30.0.2:8080/
echo

echo "Test 8: Verbose request showing headers from allowed client"
docker exec client-api-allowed curl -v -H "Host: api.example.com" http://172.30.0.2:8080/ 2>&1 | grep -E "^(<|>|X-)"
echo

echo "=== Tests complete ==="
