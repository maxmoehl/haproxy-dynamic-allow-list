FROM haproxy:3.2-alpine

USER root

# Install Python and required tools
RUN apk add --no-cache python3 socat

# Copy the management script
COPY manage-allowlist.py /usr/local/bin/manage-allowlist
RUN chmod 755 /usr/local/bin/manage-allowlist

# Keep running as root for easier socket access
# USER haproxy
