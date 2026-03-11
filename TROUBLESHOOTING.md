# 🔧 Troubleshooting Guide

## Common Issues & Solutions

### 1. Docker Build Error: `ModuleNotFoundError: No module named 'pkg_resources'`

**Cause**: Missing setuptools during build

**Solution**:
```bash
# Run the fix script
chmod +x fix_docker_build.sh
./fix_docker_build.sh

# Or manually:
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d
```

**Files Updated**:
- ✅ Dockerfile - Added setuptools upgrade
- ✅ requirements.txt - Added setuptools, wheel, pip
- ✅ fix_docker_build.sh - Automated fix script

---

### 2. Services Not Starting

**Check logs**:
```bash
docker-compose logs -f
```

**Restart services**:
```bash
docker-compose restart
```

**Full rebuild**:
```bash
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d
```

---

### 3. Dashboard Not Loading (http://localhost:8501)

**Check if service is running**:
```bash
docker-compose ps dashboard
```

**Check logs**:
```bash
docker-compose logs dashboard
```

**Restart dashboard**:
```bash
docker-compose restart dashboard
```

---

### 4. Database Connection Error

**Check database status**:
```bash
docker-compose ps db
```

**Check database logs**:
```bash
docker-compose logs db
```

**Restart database**:
```bash
docker-compose restart db
```

**Wait for database to be healthy**:
```bash
# Check health status
docker-compose ps db

# Should show: Up (healthy)
```

---

### 5. API Key Issues

**Edit environment file**:
```bash
nano .env
```

**Verify API keys are set**:
```bash
grep BINANCE_API_KEY .env
grep BINANCE_API_SECRET .env
```

**Restart services after editing**:
```bash
docker-compose restart
```

---

### 6. Port Already in Use

**Check which process is using the port**:
```bash
# For port 8501 (dashboard)
lsof -i :8501

# For port 5432 (database)
lsof -i :5432

# For port 6379 (redis)
lsof -i :6379
```

**Stop the conflicting process**:
```bash
# Kill process on port 8501
kill -9 <PID>

# Or change port in docker-compose.yml
```

---

### 7. Out of Disk Space

**Check disk usage**:
```bash
df -h
```

**Clean up Docker**:
```bash
docker system prune -af
docker volume prune -f
```

**Remove old images**:
```bash
docker image prune -a
```

---

### 8. Memory Issues

**Check memory usage**:
```bash
docker stats
```

**Reduce memory usage**:
```bash
# Stop unnecessary services
docker-compose stop model_service

# Or increase system memory
```

---

### 9. Network Issues

**Check network connectivity**:
```bash
docker network ls
docker network inspect trading_network
```

**Restart network**:
```bash
docker-compose down
docker-compose up -d
```

---

### 10. Model Service Errors

**Check model service logs**:
```bash
docker-compose logs model_service
```

**Verify data is being collected**:
```bash
docker-compose logs data_service
```

**Check database for data**:
```bash
docker exec -it crypto_trading_db psql -U user -d crypto_trading_db
SELECT COUNT(*) FROM market_data;
```

---

## Quick Diagnostic Commands

### System Status
```bash
# Check all services
docker-compose ps

# Check resource usage
docker stats

# Check logs
docker-compose logs -f

# Check network
docker network inspect trading_network
```

### Database Status
```bash
# Connect to database
docker exec -it crypto_trading_db psql -U user -d crypto_trading_db

# Check tables
\dt

# Check data
SELECT COUNT(*) FROM market_data;
SELECT COUNT(*) FROM trades;
SELECT COUNT(*) FROM predictions;

# Exit
\q
```

### Service Logs
```bash
# All logs
docker-compose logs

# Specific service
docker-compose logs data_service
docker-compose logs model_service
docker-compose logs trading_service
docker-compose logs dashboard

# Follow logs
docker-compose logs -f

# Last 100 lines
docker-compose logs --tail=100
```

---

## Reset & Rebuild

### Soft Reset (Keep data)
```bash
docker-compose restart
```

### Hard Reset (Remove containers)
```bash
docker-compose down
docker-compose up -d
```

### Full Reset (Remove everything)
```bash
docker-compose down -v
docker system prune -af
docker-compose build --no-cache
docker-compose up -d
```

---

## Performance Issues

### Slow Dashboard
```bash
# Check resource usage
docker stats dashboard

# Restart dashboard
docker-compose restart dashboard

# Check logs
docker-compose logs dashboard
```

### Slow Model Predictions
```bash
# Check model service
docker stats model_service

# Check logs
docker-compose logs model_service

# Verify data availability
docker-compose logs data_service
```

### Slow Database
```bash
# Check database
docker stats db

# Check logs
docker-compose logs db

# Restart database
docker-compose restart db
```

---

## Security Issues

### API Key Exposure
```bash
# Check if .env is in git
git status .env

# Add to .gitignore
echo ".env" >> .gitignore

# Remove from git history
git rm --cached .env
git commit -m "Remove .env from git"
```

### Database Password
```bash
# Change password in .env
nano .env

# Update POSTGRES_PASSWORD

# Restart database
docker-compose restart db
```

---

## Getting Help

### 1. Check Documentation
- [FIX_BUILD_ERROR.md](FIX_BUILD_ERROR.md) - Build errors
- [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md) - Deployment issues
- [UPGRADE_GUIDE.md](UPGRADE_GUIDE.md) - General troubleshooting

### 2. Check Logs
```bash
docker-compose logs -f
```

### 3. Verify System
```bash
./verify_system.sh
```

### 4. Reset & Rebuild
```bash
./fix_docker_build.sh
```

---

## Common Error Messages

### "Connection refused"
- Database not running: `docker-compose restart db`
- Redis not running: `docker-compose restart redis`
- Dashboard not running: `docker-compose restart dashboard`

### "Out of memory"
- Reduce services: `docker-compose stop model_service`
- Increase system memory
- Clean up: `docker system prune -af`

### "Port already in use"
- Find process: `lsof -i :PORT`
- Kill process: `kill -9 PID`
- Change port in docker-compose.yml

### "Permission denied"
- Run with sudo: `sudo docker-compose up -d`
- Add user to docker group: `sudo usermod -aG docker $USER`

### "Image not found"
- Rebuild images: `docker-compose build --no-cache`
- Pull images: `docker-compose pull`

---

## Prevention Tips

1. **Regular Backups**
   ```bash
   docker exec crypto_trading_db pg_dump -U user crypto_trading_db > backup.sql
   ```

2. **Monitor Logs**
   ```bash
   docker-compose logs -f
   ```

3. **Check Resources**
   ```bash
   docker stats
   ```

4. **Update Regularly**
   ```bash
   docker-compose pull
   docker-compose build --no-cache
   ```

5. **Test Changes**
   ```bash
   docker-compose up -d
   docker-compose ps
   docker-compose logs
   ```

---

**Version**: 2.0.0  
**Last Updated**: 2024  
**Status**: ✅ Complete
