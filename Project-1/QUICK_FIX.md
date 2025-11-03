# Quick Fix Instructions

## The Problem
Neo4j is running inside the container but not accessible from outside because it's binding to `localhost` instead of `0.0.0.0`.

## Solution

### Step 1: Stop and Remove Current Container
```powershell
docker stop project1-container
docker rm project1-container
```

### Step 2: Rebuild with Fixed Configuration
```powershell
docker build -t project1-neo4j .
```

### Step 3: Run the New Container
```powershell
docker run -d -p 7474:7474 -p 7687:7687 --name project1-container project1-neo4j
```

### Step 4: Wait for Neo4j to Fully Start (30-60 seconds)
Check logs to confirm it's ready:
```powershell
docker logs project1-container
```
Look for "Started neo4j" and wait a bit longer.

### Step 5: Test Connection
```powershell
# Test HTTP endpoint (PowerShell)
Invoke-WebRequest -Uri http://localhost:7474 -UseBasicParsing

# Or just run the tester (it will wait and retry)
python tester.py
```

## Alternative: Quick Test Without Rebuild

If you want to test if the current container works, try waiting longer:

```powershell
# Wait 60 seconds then test
Start-Sleep -Seconds 60
python tester.py
```

The tester script tries 10 times with 5-second intervals, so it should eventually connect if Neo4j is ready.

