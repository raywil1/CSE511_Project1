# Base image: ubuntu:22.04
FROM ubuntu:22.04

# ARGs
# https://docs.docker.com/engine/reference/builder/#understand-how-arg-and-from-interact
ARG TARGETPLATFORM=linux/amd64,linux/arm64
ARG DEBIAN_FRONTEND=noninteractive

# neo4j 2025.08.0 installation (match GDS v2.21.0) and some cleanup
RUN apt-get update && \
    apt-get install -y wget gnupg software-properties-common && \
    wget -O - https://debian.neo4j.com/neotechnology.gpg.key | apt-key add - && \
    echo 'deb https://debian.neo4j.com stable latest' > /etc/apt/sources.list.d/neo4j.list && \
    add-apt-repository universe && \
    apt-get update && \
    apt-get install -y nano unzip neo4j=1:2025.08.0 python3-pip && \
    apt-get autoremove -y && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*


# Install Python dependencies
RUN pip3 install --no-cache-dir pyarrow pandas neo4j

# Create working directory
RUN mkdir -p /cse511

# Copy project files
COPY data_loader.py /cse511/
COPY interface.py /cse511/

# Set working directory
WORKDIR /cse511

# Download and install Neo4j Graph Data Science plugin
# Use GDS version compatible with Neo4j 2025.08.0
# Try multiple download sources in case one fails
RUN mkdir -p /var/lib/neo4j/plugins && \
    cd /var/lib/neo4j/plugins && \
    (wget -L --no-check-certificate -O neo4j-graph-data-science.jar \
    https://github.com/neo4j/graph-data-science/releases/download/2.21.0/neo4j-graph-data-science-2.21.0.jar || \
    wget -L --no-check-certificate -O neo4j-graph-data-science.jar \
    https://repo1.maven.org/maven2/org/neo4j/gds/graph-data-science-algo/2.21.0/graph-data-science-algo-2.21.0.jar || \
    (echo "Error: Failed to download GDS plugin" && exit 1)) && \
    ls -lh neo4j-graph-data-science.jar && \
    chown -R neo4j:neo4j /var/lib/neo4j/plugins

# Configure Neo4j
RUN mkdir -p /var/lib/neo4j/import && \
    chown -R neo4j:neo4j /var/lib/neo4j && \
    echo "server.config.strict_validation.enabled=false" >> /etc/neo4j/neo4j.conf && \
    echo "server.directories.import=/var/lib/neo4j/import" >> /etc/neo4j/neo4j.conf && \
    echo "server.bolt.listen_address=0.0.0.0" >> /etc/neo4j/neo4j.conf && \
    echo "server.http.listen_address=0.0.0.0:7474" >> /etc/neo4j/neo4j.conf && \
    echo "dbms.security.procedures.unrestricted=gds.*" >> /etc/neo4j/neo4j.conf && \
    echo "dbms.security.procedures.allowlist=gds.*" >> /etc/neo4j/neo4j.conf

# Initialize Neo4j database and set password (must be done before first start)
# Change ownership and set password as neo4j user
RUN chown -R neo4j:neo4j /var/lib/neo4j /etc/neo4j && \
    su - neo4j -c "neo4j-admin dbms set-initial-password graphprocessing" || echo "Password already set or not needed"

# Download the parquet file (you may need to adjust the URL)
RUN wget -q -O /cse511/yellow_tripdata_2022-03.parquet \
    https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2022-03.parquet || \
    echo "Warning: Could not download parquet file. You may need to provide it manually."

# Run the data loader script
# Start Neo4j as neo4j user and wait, then run data loader
RUN chmod +x /cse511/data_loader.py && \
    chown -R neo4j:neo4j /var/lib/neo4j /etc/neo4j && \
    su - neo4j -c "neo4j start" && \
    sleep 45 && \
    python3 /cse511/data_loader.py && \
    su - neo4j -c "neo4j stop"

# Expose neo4j ports
EXPOSE 7474 7687

# Start neo4j service and show the logs on container run
# Use a startup script that handles user switching properly
RUN echo '#!/bin/bash' > /start-neo4j.sh && \
    echo 'chown -R neo4j:neo4j /var/lib/neo4j /etc/neo4j' >> /start-neo4j.sh && \
    echo 'gosu neo4j neo4j start' >> /start-neo4j.sh && \
    echo 'tail -f /dev/null' >> /start-neo4j.sh && \
    chmod +x /start-neo4j.sh

# Install gosu for better user switching
RUN apt-get update && \
    apt-get install -y gosu && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

CMD ["/bin/bash", "/start-neo4j.sh"]
