# Project 1: Graph Processing with Neo4j

This project implements graph algorithms (PageRank and BFS) on NYC taxi trip data using Neo4j.

## Prerequisites

- Docker installed and running
- Python 3.x (for running the tester locally)

## Step-by-Step Instructions

### 1. Build the Docker Image

First, build the Docker container which will:
- Set up Neo4j
- Download the taxi data
- Load the data into Neo4j

```bash
docker build -t project1-neo4j .
```

**Note:** This may take 10-15 minutes as it downloads:
- Neo4j (~200MB)
- The parquet file (~180MB)
- Processes and loads the data

### 2. Run the Docker Container

Start the container and keep it running:

```bash
docker run -d -p 7474:7474 -p 7687:7687 --name project1-container project1-neo4j
```

This will:
- Start Neo4j on ports 7474 (HTTP) and 7687 (Bolt)
- Keep the container running in the background

### 3. Verify Neo4j is Running

Check that Neo4j is accessible:

**Option A:** Open browser and visit: http://localhost:7474

**Option B:** Check container status:
```bash
docker ps
```

You should see the `project1-container` running.

**Option C:** Check logs:
```bash
docker logs project1-container
```

### 4. Install Python Dependencies (for tester)

Install required Python packages for running the tester:

```bash
pip install requests neo4j
```

Or use a virtual environment (recommended):

```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

pip install requests neo4j
```

### 5. Run the Tester

Execute the test script to verify all functionality:

```bash
python tester.py
```

This will test:
- **Part 1:** Data Loading (42 nodes, 1530 edges) - 10 points
- **Part 2:** PageRank algorithm (5 test cases) - 25 points  
- **Part 3:** BFS algorithm (5 test cases) - 25 points

**Expected output:** You should see test results with scores for each part.

### 6. Stop and Clean Up (when done)

Stop the container:
```bash
docker stop project1-container
```

Remove the container:
```bash
docker rm project1-container
```

Remove the image (optional):
```bash
docker rmi project1-neo4j
```

## Troubleshooting

### Container won't start
- Make sure Docker is running: `docker info`
- Check if ports 7474 or 7687 are already in use
- Check container logs: `docker logs project1-container`

### Data not loading
- Check if the parquet file downloaded correctly during build
- Verify Neo4j is fully started (wait 30-60 seconds after container start)
- Check logs: `docker logs project1-container | grep -i error`

### Tester can't connect
- Ensure container is running: `docker ps`
- Wait a bit longer for Neo4j to fully start (may take 30-60 seconds)
- Check if Neo4j is accessible: `curl http://localhost:7474`

### PageRank/BFS tests failing
- Verify data was loaded correctly (Part 1 should pass first)
- Check Neo4j browser at http://localhost:7474 to inspect the graph
- Run individual test cases to debug

## Quick Test Commands

```bash
# Build and run in one go (Windows PowerShell)
docker build -t project1-neo4j . ; docker run -d -p 7474:7474 -p 7687:7687 --name project1-container project1-neo4j

# Wait for Neo4j to start, then test
timeout /t 60 /nobreak >nul 2>&1 ; python tester.py

# Clean everything
docker stop project1-container ; docker rm project1-container ; docker rmi project1-neo4j
```

```bash
# Build and run in one go (Linux/Mac)
docker build -t project1-neo4j . && docker run -d -p 7474:7474 -p 7687:7687 --name project1-container project1-neo4j

# Wait for Neo4j to start, then test
sleep 60 && python tester.py

# Clean everything
docker stop project1-container && docker rm project1-container && docker rmi project1-neo4j
```

## Project Structure

- `data_loader.py` - Loads taxi trip data into Neo4j graph
- `interface.py` - Implements PageRank and BFS algorithms
- `tester.py` - Comprehensive test suite for grading
- `Dockerfile` - Container configuration
- `README.md` - This file

## Neo4j Browser Access

Once the container is running, you can access the Neo4j browser at:
- **URL:** http://localhost:7474
- **Username:** neo4j
- **Password:** graphprocessing

Try running queries like:
```cypher
MATCH (n) RETURN count(n)
MATCH ()-[r]->() RETURN count(r)
MATCH (n:Location)-[r:TRIP]->(m:Location) RETURN n.name, m.name, r.distance LIMIT 10
```

