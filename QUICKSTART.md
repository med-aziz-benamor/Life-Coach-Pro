# 🚀 Quick Start Guide - Phase 3 Updates
# AI Fitness Coach Platform

This guide helps you get started with the new Phase 3 features and production deployment options.

---

## 🎯 What's New in Phase 3?

### ✨ Chat Page Enhancements
- **Chat History**: View all your past conversations
- **Auto-Save**: Chats automatically saved when logged in
- **Auth Banner**: Prompts guests to sign up for history feature

### 🐳 Docker Deployment
- **One-Command Setup**: `docker-compose up -d`
- **Full Stack**: PostgreSQL + Redis + Backend + Nginx
- **Production Ready**: All services configured

### 📊 Database Migration
- **Automated Tool**: Migrate SQLite → PostgreSQL
- **Verification**: Built-in data integrity checks
- **Easy Usage**: Just set env vars and run

### 📖 Production Guide
- **800+ Line Guide**: Complete deployment documentation
- **Security Hardening**: Best practices included
- **Monitoring Setup**: Multiple tools covered

---

## 🏃 Quick Start (Development)

### Option 1: Traditional Setup (Existing)

```bash
# 1. Activate virtual environment
cd backend/api
source ../../venv/bin/activate  # On Windows: ..\..\venv\Scripts\activate

# 2. Run the application
python app.py
```

**Access**: http://localhost:5001

### Option 2: Docker (New!)

```bash
# 1. Copy environment file
cp .env.example .env

# 2. Edit .env with your settings (minimal required)
nano .env
# Set: SECRET_KEY, JWT_SECRET_KEY, DB_PASSWORD

# 3. Start all services
docker-compose up -d

# 4. Check status
docker-compose ps

# 5. View logs
docker-compose logs -f backend
```

**Access**: http://localhost:5001

**Services Running**:
- Backend API: http://localhost:5001
- PostgreSQL: localhost:5432
- Redis: localhost:6379

---

## 🧪 Testing New Chat Features

### 1. As a Guest (Not Logged In)

1. Visit http://localhost:5001/chat
2. **You should see**: Blue auth banner at the top
   - Message: "Sign in to save your chat history..."
   - Buttons: "Sign In" and "Sign Up"
3. **Chat works**: You can still chat, but history won't be saved
4. **No history button**: History toggle button is hidden for guests

### 2. As a Logged-In User

1. Visit http://localhost:5001/login
2. Login or register a new account
3. Navigate to http://localhost:5001/chat
4. **You should see**:
   - ✅ No auth banner (it's hidden)
   - ✅ History button (floating, right side)
   - ✅ Chat works normally
5. **Send a message**: Ask the AI anything
6. **You should see**: "Chat saved to history" toast notification
7. **Click history button**: Sidebar opens from right
8. **You should see**: Your past conversations with timestamps

### 3. Testing History Display

**History shows**:
- 📅 Timestamp (e.g., "Dec 17, 2:30 PM")
- ❓ Your question
- 💬 AI response (truncated if long)

**Features**:
- Scroll through past conversations
- Click outside or "X" to close
- Responsive on mobile

---

## 🔧 Configuration Guide

### Minimal Required Configuration

Edit `.env` file:

```bash
# Essential settings
SECRET_KEY=your-secret-key-here-change-this
JWT_SECRET_KEY=your-jwt-secret-key-here
DB_PASSWORD=your_secure_password

# For Docker PostgreSQL
DB_USER=fitness_user
DB_NAME=fitness_coach
DB_HOST=postgres  # or localhost for manual setup
DB_PORT=5432

# AI Chat (at least one required)
OPENAI_API_KEY=your-key-here  # OR
HUGGINGFACE_API_KEY=your-key-here
```

### Generate Secure Keys

```bash
# Generate SECRET_KEY
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Generate JWT_SECRET_KEY
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Full Configuration

See `.env.example` for all 50+ configuration options including:
- Rate limiting
- File uploads
- Email notifications
- Redis caching
- Logging
- Feature flags
- Monitoring

---

## 🗃️ Database Migration (SQLite → PostgreSQL)

### When to Use

- **Moving to production**: PostgreSQL required
- **Better performance**: PostgreSQL handles concurrent users better
- **Preserving data**: Keep all existing user data

### Migration Steps

```bash
# 1. Ensure PostgreSQL is running
docker-compose up -d postgres
# OR
sudo systemctl start postgresql

# 2. Create database (if not exists)
psql -U postgres
CREATE DATABASE fitness_coach;
CREATE USER fitness_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE fitness_coach TO fitness_user;
\q

# 3. Set environment variables
export SQLITE_DB=backend/database/fitness_coach.db
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=fitness_coach
export DB_USER=fitness_user
export DB_PASSWORD=your_password

# 4. Run migration
python scripts/migrate_to_postgres.py

# 5. Verify
# Script will show row counts for each table
# All should match between SQLite and PostgreSQL
```

### Migration Output

```
============================================================
SQLite to PostgreSQL Migration Tool
============================================================
✓ Connected to SQLite: backend/database/fitness_coach.db
✓ Connected to PostgreSQL: fitness_coach

Found 6 tables to migrate:
  • users
  • nutrition_entries
  • chat_history
  • food_scans
  • health_assessments
  • workout_plans

Proceed with migration? (yes/no): yes

→ Migrating table: users
  ✓ Migrated 25 rows
...
→ Verifying migration...
  ✓ users: 25 rows (match)
  ✓ nutrition_entries: 150 rows (match)
  ...

✓ Migration completed successfully!
✓ Total rows migrated: 1,234
```

---

## 🐳 Docker Commands Cheat Sheet

### Starting Services

```bash
# Start all services (background)
docker-compose up -d

# Start with logs (foreground)
docker-compose up

# Start specific service
docker-compose up -d backend

# Start with production profile (includes Nginx)
docker-compose --profile production up -d
```

### Viewing Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f postgres

# Last 100 lines
docker-compose logs --tail=100 backend
```

### Stopping Services

```bash
# Stop all services
docker-compose stop

# Stop and remove containers
docker-compose down

# Stop, remove containers, volumes, networks
docker-compose down -v
```

### Managing Services

```bash
# Restart service
docker-compose restart backend

# Rebuild and restart
docker-compose up -d --build backend

# Check status
docker-compose ps

# Execute command in container
docker-compose exec backend python -c "print('Hello')"

# Access bash shell
docker-compose exec backend bash
```

### Troubleshooting

```bash
# View all containers
docker ps -a

# View images
docker images

# Clean up unused resources
docker system prune -a

# Remove all stopped containers
docker container prune

# Remove all unused volumes
docker volume prune
```

---

## 📊 Monitoring Application Health

### Health Check Endpoints

```bash
# Application health
curl http://localhost:5001/api/health

# Expected response:
# {"status": "healthy", "timestamp": "2025-12-17T..."}
```

### Docker Health Checks

```bash
# Check container health
docker-compose ps

# Services should show:
# - backend: healthy
# - postgres: healthy
# - redis: healthy
```

### Log Monitoring

```bash
# Application logs
tail -f logs/app.log

# Gunicorn logs (if using manual deployment)
tail -f logs/gunicorn_access.log
tail -f logs/gunicorn_error.log

# Nginx logs (if using Nginx)
tail -f /var/log/nginx/fitness-coach-access.log
tail -f /var/log/nginx/fitness-coach-error.log
```

---

## 🚀 Production Deployment

### Quick Deploy with Docker

```bash
# 1. On your server
git clone <your-repo>
cd fitness-coach

# 2. Configure production .env
cp .env.example .env
nano .env
# Set all production values (see DEPLOYMENT.md)

# 3. Deploy
docker-compose --profile production up -d

# 4. Check everything is running
docker-compose ps
docker-compose logs -f backend
```

**That's it!** Your application is now running with:
- Backend API
- PostgreSQL database
- Redis cache
- Nginx reverse proxy
- Auto-restart on failure
- Health monitoring

### Manual Production Deployment

For detailed manual deployment instructions, see: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)

Covers:
- System setup
- Gunicorn configuration
- Supervisor (process management)
- Nginx reverse proxy
- SSL certificates
- Security hardening
- Monitoring setup
- Backup strategy

---

## 🧪 Testing Checklist

### Before Going Live

- [ ] **Environment configured**: All secrets changed
- [ ] **Database migrated**: Data transferred to PostgreSQL
- [ ] **Services running**: All Docker containers healthy
- [ ] **Health check passing**: `/api/health` returns 200
- [ ] **Authentication works**: Can login/register
- [ ] **Chat history works**: Logged-in users can see history
- [ ] **Auth banner works**: Guests see sign-up prompt
- [ ] **Static files loading**: CSS, JS, images load correctly
- [ ] **API endpoints working**: Test critical endpoints
- [ ] **Logs accessible**: Can view application logs
- [ ] **Backups configured**: Database backup script running
- [ ] **SSL enabled**: HTTPS working (production)
- [ ] **Monitoring setup**: Health checks, error tracking
- [ ] **Documentation updated**: Any custom changes documented

---

## 📚 Additional Resources

### Documentation
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) - Full production deployment guide
- [`docs/PHASE3_PROGRESS.md`](docs/PHASE3_PROGRESS.md) - Phase 3 completion status
- [`docs/PHASE2_FINAL.md`](docs/PHASE2_FINAL.md) - Phase 2 features
- [`docs/TECHNICAL_OVERVIEW.md`](docs/TECHNICAL_OVERVIEW.md) - Architecture details
- [`.env.example`](.env.example) - Configuration template

### Configuration Files
- [`docker-compose.yml`](docker-compose.yml) - Service orchestration
- [`Dockerfile`](Dockerfile) - Container build
- [`backend/config/config.py`](backend/config/config.py) - Config classes

### Scripts
- [`scripts/migrate_to_postgres.py`](scripts/migrate_to_postgres.py) - Database migration
- [`scripts/backup_db.sh`](scripts/backup_db.sh) - Backup script (see DEPLOYMENT.md)

---

## 🆘 Getting Help

### Common Issues

**Issue**: Docker containers won't start
```bash
# Check logs
docker-compose logs

# Rebuild
docker-compose down -v
docker-compose up -d --build
```

**Issue**: Can't connect to database
```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Check connection
docker-compose exec postgres psql -U fitness_user -d fitness_coach
```

**Issue**: Auth banner not showing/hiding correctly
```bash
# Clear browser cache and localStorage
# Open DevTools Console:
localStorage.clear();
location.reload();
```

**Issue**: Chat history not loading
```bash
# Check authentication token
console.log(localStorage.getItem('token'));

# Check API endpoint
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:5001/api/data/chat
```

### Support Channels

- Check [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) troubleshooting section
- Review application logs: `docker-compose logs -f backend`
- Check database logs: `docker-compose logs -f postgres`
- Test health endpoint: `curl http://localhost:5001/api/health`

---

## 🎉 Next Steps

1. **Test the new chat features**
   - Try as guest and logged-in user
   - Verify history saves and loads

2. **Explore Docker deployment**
   - Run `docker-compose up -d`
   - Check all services are healthy

3. **Plan production deployment**
   - Read `docs/DEPLOYMENT.md`
   - Obtain SSL certificate
   - Configure domain

4. **Complete remaining features** (Optional)
   - Scanner history display
   - Health check history
   - Workout log display

5. **Go to production!** 🚀

---

**Happy Deploying! 🎉**

*For questions or issues, refer to the comprehensive deployment guide in `docs/DEPLOYMENT.md`*

---

**Last Updated**: December 17, 2025  
**Version**: 1.0.0
