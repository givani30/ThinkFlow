# ThinkFlow Daemon Systemd Service Setup

This document provides instructions for setting up the ThinkFlow daemon as a systemd service for production use.

## Why Use systemd?

1. **Auto-start on boot** - Daemon starts automatically when system boots
2. **Auto-restart on crashes** - Systemd restarts the daemon if it fails
3. **Resource management** - Control CPU, memory, and other resource limits
4. **Logging integration** - Logs go to journald (`journalctl`)
5. **User-level services** - Run as your user, not root
6. **Dependency management** - Start after network, database, etc.

## Service File

Create the following file at `~/.config/systemd/user/thinkflow-daemon.service`:

```ini
[Unit]
Description=ThinkFlow JIT Caching Daemon
After=network.target
Wants=network.target

[Service]
Type=simple
User=%i
WorkingDirectory=%h/Code/ThinkFlow
ExecStart=/usr/bin/uv run thinkflow daemon
Environment=PATH=/usr/bin:/bin:/usr/local/bin
Environment=PYTHONPATH=%h/Code/ThinkFlow/src
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Resource limits
MemoryMax=2G
CPUQuota=200%

# Security
NoNewPrivileges=yes
PrivateTmp=yes

[Install]
WantedBy=default.target
```

## Installation Commands

```bash
# Enable user lingering (allows user services to run without login)
sudo loginctl enable-linger $USER

# Create systemd user directory
mkdir -p ~/.config/systemd/user

# Copy service file to systemd directory
cp thinkflow-daemon.service ~/.config/systemd/user/

# Install and enable the service
systemctl --user daemon-reload
systemctl --user enable thinkflow-daemon.service
systemctl --user start thinkflow-daemon.service
```

## Management Commands

```bash
# Check status
systemctl --user status thinkflow-daemon.service

# View logs
journalctl --user -u thinkflow-daemon.service -f

# Stop/restart
systemctl --user stop thinkflow-daemon.service
systemctl --user restart thinkflow-daemon.service

# Disable service
systemctl --user disable thinkflow-daemon.service
```

## Recommended Configuration for systemd

Before setting up the service, configure the daemon for server use:

```bash
# Set daemon to bind to all interfaces for network access
thinkflow config set daemon.host "0.0.0.0"

# Set a specific port
thinkflow config set daemon.port 8000

# Increase timeout for server use
thinkflow config set daemon.warm_timeout 3600  # 1 hour

# Set logging level
thinkflow config set daemon.log_level "info"
```

## Installation Script

Create an automated installation script (`install-daemon.sh`):

```bash
#!/bin/bash
# install-daemon.sh

echo "Installing ThinkFlow daemon as systemd service..."

# Create systemd user directory
mkdir -p ~/.config/systemd/user

# Create service file
cat > ~/.config/systemd/user/thinkflow-daemon.service << 'EOF'
[Unit]
Description=ThinkFlow JIT Caching Daemon
After=network.target
Wants=network.target

[Service]
Type=simple
User=%i
WorkingDirectory=%h/Code/ThinkFlow
ExecStart=/usr/bin/uv run thinkflow daemon
Environment=PATH=/usr/bin:/bin:/usr/local/bin
Environment=PYTHONPATH=%h/Code/ThinkFlow/src
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Resource limits
MemoryMax=2G
CPUQuota=200%

# Security
NoNewPrivileges=yes
PrivateTmp=yes

[Install]
WantedBy=default.target
EOF

# Enable lingering
sudo loginctl enable-linger $USER

# Enable and start service
systemctl --user daemon-reload
systemctl --user enable thinkflow-daemon.service
systemctl --user start thinkflow-daemon.service

echo "✅ ThinkFlow daemon installed and started!"
echo "Check status with: systemctl --user status thinkflow-daemon.service"
echo "View logs with: journalctl --user -u thinkflow-daemon.service -f"
```

Make it executable:
```bash
chmod +x install-daemon.sh
```

## Health Checks

You can add health checks to the service file:

```ini
# Add to [Service] section
ExecStartPre=/usr/bin/curl -f http://127.0.0.1:8000/health || exit 1
```

## Monitoring

### Check Service Status
```bash
systemctl --user status thinkflow-daemon.service
```

### View Live Logs
```bash
journalctl --user -u thinkflow-daemon.service -f
```

### Check Resource Usage
```bash
systemctl --user show thinkflow-daemon.service --property=MemoryCurrent,CPUUsageNSec
```

## Troubleshooting

### Service Won't Start
1. Check logs: `journalctl --user -u thinkflow-daemon.service`
2. Verify paths in service file
3. Check permissions on ThinkFlow directory
4. Ensure `uv` is in PATH

### Permission Issues
```bash
# Fix ownership
sudo chown -R $USER:$USER ~/.config/systemd/user/

# Reload systemd
systemctl --user daemon-reload
```

### Resource Limits
If the daemon uses too much memory/CPU, adjust limits in service file:
```ini
MemoryMax=1G
CPUQuota=100%
```

## Security Considerations

The service file includes basic security settings:
- `NoNewPrivileges=yes` - Prevents privilege escalation
- `PrivateTmp=yes` - Isolates /tmp directory
- Runs as user, not root

For additional security, consider:
- Network isolation with `PrivateNetwork=yes`
- File system restrictions with `ReadOnlyPaths=` and `ReadWritePaths=`
- Capability restrictions with `CapabilityBoundingSet=`

## When to Set Up

**Recommended timing**: Set up systemd service after Task 17 is complete, when the daemon has full API functionality. This allows you to:

1. Test the complete daemon functionality
2. Add health check endpoints to the service
3. Configure proper resource limits based on actual usage
4. Set up monitoring and alerting

## Benefits for Production Use

1. **Always available** - Daemon starts automatically, no need to remember to start it
2. **Reliable** - Auto-restarts if it crashes during heavy model loading
3. **Resource controlled** - Prevent daemon from using too much memory/CPU
4. **Easy management** - Standard systemd commands for all operations
5. **Log integration** - All logs in one place with journald
6. **Dependency management** - Can wait for network, database, etc.

The ThinkFlow daemon architecture is already systemd-ready - it handles signals properly and has good logging, which makes it perfect for systemd management!