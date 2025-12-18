# Production Deployment Guide
# AI Fitness Coach Platform

This guide covers everything you need to deploy the AI Fitness Coach Platform to production.

---

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Environment Setup](#environment-setup)
3. [Database Migration](#database-migration)
4. [Docker Deployment](#docker-deployment)
5. [Manual Deployment](#manual-deployment)
6. [Security Hardening](#security-hardening)
7. [Monitoring & Logging](#monitoring--logging)
8. [Backup & Recovery](#backup--recovery)
9. [Scaling & Performance](#scaling--performance)
10. [Troubleshooting](#troubleshooting)

---

## Pre-Deployment Checklist

Before deploying to production, ensure you have completed:

### ✅ Configuration
- [ ] Created `.env` file from `.env.example`
- [ ] Changed all default secrets (SECRET_KEY, JWT_SECRET_KEY)
- [ ] Configured PostgreSQL database connection
- [ ] Set up API keys (OpenAI/HuggingFace)
- [ ] Configured CORS origins for your domain
- [ ] Set FLASK_ENV=production
- [ ] Disabled DEBUG mode

### ✅ Security
- [ ] Generated strong random secrets (min 32 characters)
- [ ] Configured HTTPS/SSL certificates
- [ ] Enabled secure session cookies
- [ ] Configured rate limiting
- [ ] Reviewed and restricted CORS origins
- [ ] Set up firewall rules
- [ ] Configured secure database passwords

### ✅ Database
- [ ] PostgreSQL database created
- [ ] Database user with appropriate permissions
- [ ] Backup strategy implemented
- [ ] Migration scripts tested

### ✅ Infrastructure
- [ ] Server/VPS provisioned (minimum 2GB RAM, 2 CPU cores)
- [ ] Domain name configured
- [ ] SSL certificates obtained (Let's Encrypt recommended)
- [ ] Reverse proxy configured (Nginx/Apache)
- [ ] Log rotation set up

### ✅ Testing
- [ ] All API endpoints tested
- [ ] Authentication flow verified
- [ ] File uploads tested
- [ ] ML models loaded and working
- [ ] Database operations tested
- [ ] Error handling verified

---

## Environment Setup

### 1. System Requirements

**Minimum Requirements:**
- OS: Ubuntu 20.04+ / Debian 11+ / CentOS 8+
- RAM: 2GB (4GB recommended)
- CPU: 2 cores (4 cores recommended)
- Storage: 20GB (50GB+ for ML models)
- Python: 3.10+
- PostgreSQL: 13+
- Node.js: 16+ (optional, for frontend build)

**Recommended Production Setup:**
- RAM: 8GB
- CPU: 4 cores
- Storage: 100GB SSD
- Load Balancer
- CDN for static assets
- Redis for caching

### 2. Install System Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install -y python3.10 python3.10-venv python3-pip

# Install PostgreSQL
sudo apt install -y postgresql postgresql-contrib

# Install Nginx
sudo apt install -y nginx

# Install Redis (optional)
sudo apt install -y redis-server

# Install supervisor for process management
sudo apt install -y supervisor

# Install certbot for SSL
sudo apt install -y certbot python3-certbot-nginx
```

### 3. Create Application User

```bash
sudo useradd -m -s /bin/bash fitnessapp
sudo usermod -aG sudo fitnessapp
```

### 4. Clone Repository

```bash
sudo su - fitnessapp
cd /home/fitnessapp
git clone <your-repo-url> fitness-coach
cd fitness-coach
```

### 5. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit with your production values
nano .env
```

**Important: Set these values in `.env`:**

```bash
# Generate secrets with:
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

SECRET_KEY=<generated-secret>
JWT_SECRET_KEY=<generated-secret>
FLASK_ENV=production
DEBUG=False
DATABASE_URL=postgresql://username:password@localhost:5432/fitness_coach
```

### 6. Install Python Dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r backend/requirements.txt
pip install gunicorn psycopg2-binary python-dotenv
```

---

## Database Migration

### 1. Create PostgreSQL Database

```bash
# Login as postgres user
sudo -u postgres psql

# Create database and user
CREATE DATABASE fitness_coach;
CREATE USER fitness_user WITH ENCRYPTED PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE fitness_coach TO fitness_user;
\q
```

### 2. Initialize Database Schema

```bash
# Activate virtual environment
source venv/bin/activate

# Run database initialization
python backend/database/models.py
```

### 3. Migrate Data from SQLite (if applicable)

```bash
# Set environment variables
export SQLITE_DB=backend/database/fitness_coach.db
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=fitness_coach
export DB_USER=fitness_user
export DB_PASSWORD=your_secure_password

# Run migration script
python scripts/migrate_to_postgres.py
```

---

## Docker Deployment

### Option 1: Docker Compose (Recommended)

```bash
# Install Docker and Docker Compose
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
newgrp docker

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Configure environment
cp .env.example .env
nano .env  # Edit with production values

# Build and start services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down
```

### Option 2: Docker with Production Profile

```bash
# Start with Nginx reverse proxy
docker-compose --profile production up -d

# This starts: PostgreSQL, Redis, Backend, and Nginx
```

---

## Manual Deployment

### 1. Configure Gunicorn

Create `/home/fitnessapp/fitness-coach/gunicorn_config.py`:

```python
import multiprocessing

bind = "0.0.0.0:5001"
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
worker_connections = 1000
timeout = 120
keepalive = 5
max_requests = 1000
max_requests_jitter = 100
preload_app = True
accesslog = "logs/gunicorn_access.log"
errorlog = "logs/gunicorn_error.log"
loglevel = "info"
```

### 2. Configure Supervisor

Create `/etc/supervisor/conf.d/fitness-coach.conf`:

```ini
[program:fitness-coach]
directory=/home/fitnessapp/fitness-coach
command=/home/fitnessapp/fitness-coach/venv/bin/gunicorn -c gunicorn_config.py backend.api.app:app
user=fitnessapp
autostart=true
autorestart=true
stopasgroup=true
killasgroup=true
stderr_logfile=/var/log/fitness-coach/err.log
stdout_logfile=/var/log/fitness-coach/out.log
environment=PATH="/home/fitnessapp/fitness-coach/venv/bin"
```

```bash
# Create log directory
sudo mkdir -p /var/log/fitness-coach
sudo chown fitnessapp:fitnessapp /var/log/fitness-coach

# Reload supervisor
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start fitness-coach

# Check status
sudo supervisorctl status fitness-coach
```

### 3. Configure Nginx

Create `/etc/nginx/sites-available/fitness-coach`:

```nginx
# Rate limiting
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
limit_req_zone $binary_remote_addr zone=general:10m rate=30r/s;

# Upstream backend
upstream fitness_backend {
    least_conn;
    server 127.0.0.1:5001 max_fails=3 fail_timeout=30s;
}

# HTTP to HTTPS redirect
server {
    listen 80;
    listen [::]:80;
    server_name yourdomain.com www.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

# HTTPS server
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;

    # Logging
    access_log /var/log/nginx/fitness-coach-access.log;
    error_log /var/log/nginx/fitness-coach-error.log;

    # Max upload size
    client_max_body_size 10M;

    # Static files
    location /static {
        alias /home/fitnessapp/fitness-coach/frontend/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # API endpoints with rate limiting
    location /api/ {
        limit_req zone=api burst=20 nodelay;
        
        proxy_pass http://fitness_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        # Buffering
        proxy_buffering on;
        proxy_buffer_size 4k;
        proxy_buffers 8 4k;
    }

    # All other requests
    location / {
        limit_req zone=general burst=50 nodelay;
        
        proxy_pass http://fitness_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Health check endpoint (no rate limit)
    location /api/health {
        proxy_pass http://fitness_backend;
        access_log off;
    }
}
```

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/fitness-coach /etc/nginx/sites-enabled/

# Test configuration
sudo nginx -t

# Restart Nginx
sudo systemctl restart nginx
```

### 4. Obtain SSL Certificate

```bash
# Get Let's Encrypt certificate
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Auto-renewal (certbot sets this up automatically)
sudo certbot renew --dry-run
```

---

## Security Hardening

### 1. Firewall Configuration

```bash
# Install UFW
sudo apt install -y ufw

# Configure rules
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS

# Enable firewall
sudo ufw enable
sudo ufw status
```

### 2. Fail2Ban (Prevent brute force)

```bash
# Install Fail2Ban
sudo apt install -y fail2ban

# Configure
sudo cp /etc/fail2ban/jail.conf /etc/fail2ban/jail.local
sudo nano /etc/fail2ban/jail.local

# Add custom jail for your app
sudo nano /etc/fail2ban/jail.d/fitness-coach.conf
```

Add:
```ini
[fitness-coach]
enabled = true
port = http,https
filter = fitness-coach
logpath = /var/log/nginx/fitness-coach-error.log
maxretry = 5
bantime = 3600
```

```bash
# Restart Fail2Ban
sudo systemctl restart fail2ban
```

### 3. Secure PostgreSQL

```bash
# Edit PostgreSQL config
sudo nano /etc/postgresql/13/main/postgresql.conf

# Set: listen_addresses = 'localhost'

# Edit access control
sudo nano /etc/postgresql/13/main/pg_hba.conf

# Use md5 authentication, restrict to localhost

# Restart PostgreSQL
sudo systemctl restart postgresql
```

### 4. Regular Updates

```bash
# Enable automatic security updates
sudo apt install -y unattended-upgrades
sudo dpkg-reconfigure --priority=low unattended-upgrades
```

---

## Monitoring & Logging

### 1. Application Logs

Logs are written to:
- `/var/log/fitness-coach/` (supervisor logs)
- `logs/app.log` (application logs)
- `logs/gunicorn_*.log` (Gunicorn logs)
- `/var/log/nginx/` (Nginx logs)

### 2. Log Rotation

Create `/etc/logrotate.d/fitness-coach`:

```
/var/log/fitness-coach/*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 fitnessapp fitnessapp
    sharedscripts
    postrotate
        supervisorctl restart fitness-coach > /dev/null 2>&1 || true
    endscript
}
```

### 3. Monitoring Tools

**Recommended Tools:**
- **Sentry**: Error tracking and monitoring
- **Prometheus + Grafana**: Metrics and visualization
- **New Relic / DataDog**: APM (Application Performance Monitoring)
- **UptimeRobot**: Uptime monitoring

**Setup Sentry:**
```bash
pip install sentry-sdk[flask]
```

Add to app.py:
```python
import sentry_sdk
from sentry_sdk.integrations.flask import FlaskIntegration

sentry_sdk.init(
    dsn=os.getenv('SENTRY_DSN'),
    integrations=[FlaskIntegration()],
    traces_sample_rate=1.0
)
```

---

## Backup & Recovery

### 1. Database Backup Script

Create `scripts/backup_db.sh`:

```bash
#!/bin/bash
# PostgreSQL Database Backup Script

BACKUP_DIR="/home/fitnessapp/backups/db"
DB_NAME="fitness_coach"
DB_USER="fitness_user"
DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="$BACKUP_DIR/fitness_coach_$DATE.sql.gz"

# Create backup directory
mkdir -p $BACKUP_DIR

# Perform backup
pg_dump -U $DB_USER -d $DB_NAME | gzip > $BACKUP_FILE

# Keep only last 7 days of backups
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete

echo "Backup completed: $BACKUP_FILE"
```

```bash
chmod +x scripts/backup_db.sh

# Add to crontab (daily at 2 AM)
crontab -e
# Add: 0 2 * * * /home/fitnessapp/fitness-coach/scripts/backup_db.sh
```

### 2. Restore from Backup

```bash
# Restore database
gunzip -c backup_file.sql.gz | psql -U fitness_user -d fitness_coach
```

### 3. Full System Backup

```bash
# Backup application files
tar -czf /backups/fitness_coach_$(date +%Y%m%d).tar.gz \
    /home/fitnessapp/fitness-coach \
    --exclude='venv' \
    --exclude='*.pyc' \
    --exclude='__pycache__'
```

---

## Scaling & Performance

### 1. Horizontal Scaling

**Load Balancer Configuration (Nginx):**

```nginx
upstream fitness_backend {
    least_conn;
    server backend1.yourdomain.com:5001 weight=3;
    server backend2.yourdomain.com:5001 weight=2;
    server backend3.yourdomain.com:5001 backup;
}
```

### 2. Redis Caching

```python
# Add to app.py
from flask_caching import Cache

cache = Cache(app, config={
    'CACHE_TYPE': 'redis',
    'CACHE_REDIS_URL': os.getenv('REDIS_URL')
})

@app.route('/api/data/expensive')
@cache.cached(timeout=300)
def expensive_operation():
    # Cached for 5 minutes
    return jsonify(result)
```

### 3. Database Optimization

```sql
-- Add indexes for frequently queried columns
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_nutrition_user_date ON nutrition_entries(user_id, date);
CREATE INDEX idx_chats_user_timestamp ON chat_history(user_id, timestamp);

-- Analyze tables
ANALYZE users;
ANALYZE nutrition_entries;
ANALYZE chat_history;
```

### 4. CDN for Static Assets

Use Cloudflare or AWS CloudFront to serve static files (CSS, JS, images).

---

## Troubleshooting

### Common Issues

#### 1. Application Won't Start

```bash
# Check logs
sudo tail -f /var/log/fitness-coach/err.log
sudo tail -f logs/app.log

# Check supervisor status
sudo supervisorctl status fitness-coach

# Restart application
sudo supervisorctl restart fitness-coach
```

#### 2. Database Connection Issues

```bash
# Test PostgreSQL connection
psql -U fitness_user -d fitness_coach -h localhost

# Check PostgreSQL is running
sudo systemctl status postgresql

# Restart PostgreSQL
sudo systemctl restart postgresql
```

#### 3. 502 Bad Gateway (Nginx)

```bash
# Check if backend is running
curl http://localhost:5001/api/health

# Check Nginx error logs
sudo tail -f /var/log/nginx/fitness-coach-error.log

# Test Nginx config
sudo nginx -t

# Restart Nginx
sudo systemctl restart nginx
```

#### 4. Out of Memory

```bash
# Check memory usage
free -h
htop

# Reduce Gunicorn workers in gunicorn_config.py
workers = 2  # Reduce from auto-calculated value

# Add swap space (temporary solution)
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

#### 5. High CPU Usage

```bash
# Check process CPU usage
top
htop

# Profile the application
pip install py-spy
py-spy top --pid <gunicorn_worker_pid>
```

---

## Post-Deployment Tasks

1. **Test all features** in production environment
2. **Set up monitoring alerts** (Sentry, UptimeRobot)
3. **Configure automated backups**
4. **Document any customizations**
5. **Set up SSL certificate auto-renewal**
6. **Configure log rotation**
7. **Test disaster recovery procedure**
8. **Update DNS records** if necessary
9. **Enable CDN** for static assets
10. **Run security audit**

---

## Support & Maintenance

### Regular Maintenance Tasks

**Daily:**
- Monitor application logs for errors
- Check system resources (CPU, RAM, disk)

**Weekly:**
- Review security logs
- Check backup integrity
- Update dependencies (security patches)

**Monthly:**
- Full security audit
- Performance optimization review
- Database maintenance (vacuum, analyze)
- Review and optimize slow queries

**Quarterly:**
- Major dependency updates
- Infrastructure review
- Disaster recovery drill

---

## Additional Resources

- [Flask Production Deployment](https://flask.palletsprojects.com/en/2.3.x/deploying/)
- [Gunicorn Documentation](https://docs.gunicorn.org/)
- [Nginx Documentation](https://nginx.org/en/docs/)
- [PostgreSQL Performance Tuning](https://wiki.postgresql.org/wiki/Performance_Optimization)
- [Let's Encrypt Documentation](https://letsencrypt.org/docs/)

---

## Emergency Contacts

- **System Administrator**: your-email@domain.com
- **Database Administrator**: dba@domain.com
- **Security Team**: security@domain.com

---

**Last Updated**: December 2025  
**Version**: 1.0.0
