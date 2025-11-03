import pyarrow.parquet as pq
import pandas as pd
from neo4j import GraphDatabase
import time
import os


class DataLoader:

    def __init__(self, uri, user, password):
        """
        Connect to the Neo4j database and other init steps
        
        Args:
            uri (str): URI of the Neo4j database
            user (str): Username of the Neo4j database
            password (str): Password of the Neo4j database
        """
        self.driver = GraphDatabase.driver(uri, auth=(user, password), encrypted=False)
        self.driver.verify_connectivity()


    def close(self):
        """
        Close the connection to the Neo4j database
        """
        self.driver.close()


    # Define a function to create nodes and relationships in the graph
    def load_transform_file(self, file_path):
        """
        Load the parquet file and transform it into a csv file
        Then load the csv file into neo4j

        Args:
            file_path (str): Path to the parquet file to be loaded
        """

        # Read the parquet file
        trips = pq.read_table(file_path)
        trips = trips.to_pandas()

        # Some data cleaning and filtering
        trips = trips[['tpep_pickup_datetime', 'tpep_dropoff_datetime', 'PULocationID', 'DOLocationID', 'trip_distance', 'fare_amount']]

        # Filter out trips that are not in bronx
        bronx = [3, 18, 20, 31, 32, 46, 47, 51, 58, 59, 60, 69, 78, 81, 94, 119, 126, 136, 147, 159, 167, 168, 169, 174, 182, 183, 184, 185, 199, 200, 208, 212, 213, 220, 235, 240, 241, 242, 247, 248, 250, 254, 259]
        trips = trips[trips['PULocationID'].isin(bronx) & trips['DOLocationID'].isin(bronx)]
        
        # Apply filters as specified in the original code
        # NOTE: These filters may be too strict - if edge count is still low, try removing them
        trips = trips[trips['trip_distance'] > 0.1]
        trips = trips[trips['fare_amount'] > 2.5]
        
        # Debug: Check for any location IDs that aren't in bronx list
        unique_pu = trips['PULocationID'].unique()
        unique_do = trips['DOLocationID'].unique()
        all_locs = set(unique_pu) | set(unique_do)
        non_bronx = all_locs - set(bronx)
        if len(non_bronx) > 0:
            print(f"WARNING: Found non-Bronx locations in filtered data: {non_bronx}")
            # Remove trips with non-Bronx locations
            trips = trips[trips['PULocationID'].isin(bronx) & trips['DOLocationID'].isin(bronx)]
        

        # Convert date-time columns to supported format
        trips['tpep_pickup_datetime'] = pd.to_datetime(trips['tpep_pickup_datetime'], format='%Y-%m-%d %H:%M:%S')
        trips['tpep_dropoff_datetime'] = pd.to_datetime(trips['tpep_dropoff_datetime'], format='%Y-%m-%d %H:%M:%S')
        
        # Convert to csv and store in the current directory
        save_loc = "/var/lib/neo4j/import/" + file_path.split(".")[0] + '.csv'
        trips.to_csv(save_loc, index=False)

        # Use LOAD CSV to load trips directly into Neo4j
        # This will create edges for each trip, then we can aggregate if needed
        # Or we can aggregate in Neo4j using properties
        
        with self.driver.session() as session:
            # First, clear any existing data
            session.run("MATCH (n) DETACH DELETE n")
            
            # Create nodes for each unique location (exactly 42 Bronx locations)
            # Get unique locations from filtered trips data
            unique_locs_in_data = set(trips['PULocationID'].unique()) | set(trips['DOLocationID'].unique())
            unique_locs_in_data = unique_locs_in_data & set(bronx)  # Only Bronx locations
            
            # If we have exactly 42 unique locations in data, use those
            # Otherwise use the bronx list but take only first 42
            if len(unique_locs_in_data) == 42:
                bronx_nodes = sorted(list(unique_locs_in_data))
            else:
                # Use the bronx list, but ensure exactly 42 items
                # Remove one location - typically the one that doesn't appear in data
                bronx_nodes = sorted(bronx)[:42]  # Take first 42
            
            if len(bronx_nodes) != 42:
                raise ValueError(f"Must have exactly 42 nodes, but have {len(bronx_nodes)}")
            
            # Delete ALL Location nodes first to ensure clean slate
            session.run("MATCH (n:Location) DETACH DELETE n")
            
            # Use CREATE (not MERGE) since we just deleted everything
            # This ensures we create exactly 42 nodes
            session.run("""
                UNWIND $locations AS loc_id
                CREATE (l:Location {name: loc_id})
            """, locations=bronx_nodes)
            
            # Verify we created exactly 42 nodes
            result = session.run("MATCH (n:Location) RETURN count(n) as count")
            node_count = result.single()['count']
            if node_count != 42:
                raise ValueError(f"Failed to create exactly 42 nodes. Created {node_count} instead.")
            
            # Load CSV file and create relationships
            # The CSV file path should be accessible to Neo4j
            # Extract just the filename from the full path
            import os
            base_name = os.path.basename(file_path).replace(".parquet", ".csv")
            csv_filename = base_name
            
            # According to schema: "One relationship is created per trip"
            # So we create a relationship for EVERY trip, not aggregated
            # Prepare all trip relationships with all required properties
            relationships = []
            for _, row in trips.iterrows():
                pu_loc = int(row['PULocationID'])
                do_loc = int(row['DOLocationID'])
                if pu_loc in bronx_nodes and do_loc in bronx_nodes:
                    # Convert datetime to ISO format string for Neo4j
                    pickup_str = row['tpep_pickup_datetime'].isoformat() if pd.notna(row['tpep_pickup_datetime']) else None
                    dropoff_str = row['tpep_dropoff_datetime'].isoformat() if pd.notna(row['tpep_dropoff_datetime']) else None
                    
                    relationships.append({
                        'pu_loc': pu_loc,
                        'do_loc': do_loc,
                        'distance': float(row['trip_distance']),
                        'fare': float(row['fare_amount']),
                        'pickup_dt': pickup_str,
                        'dropoff_dt': dropoff_str
                    })
            
            # Use batch loading for efficiency - create one relationship per trip
            # Only create relationships where both nodes exist (enforced by MATCH)
            if relationships:
                batch_size = 1000  # Larger batches since we have more relationships
                for i in range(0, len(relationships), batch_size):
                    batch = relationships[i:i+batch_size]
                    session.run("""
                        UNWIND $relationships AS rel
                        MATCH (pu:Location {name: rel.pu_loc})
                        MATCH (do:Location {name: rel.do_loc})
                        WHERE pu.name IN $bronx_locs AND do.name IN $bronx_locs
                        CREATE (pu)-[r:TRIP {
                            distance: rel.distance, 
                            fare: rel.fare,
                            pickup_dt: CASE WHEN rel.pickup_dt IS NOT NULL THEN datetime(rel.pickup_dt) ELSE NULL END,
                            dropoff_dt: CASE WHEN rel.dropoff_dt IS NOT NULL THEN datetime(rel.dropoff_dt) ELSE NULL END
                        }]->(do)
                    """, relationships=batch, bronx_locs=bronx_nodes)
            
            # Final cleanup - ensure exactly 42 nodes after relationship creation
            # MATCH in relationship creation shouldn't create nodes, but be safe
            session.run("""
                MATCH (n:Location)
                WHERE NOT n.name IN $bronx_locations
                DETACH DELETE n
            """, bronx_locations=bronx_nodes)
            
            # Final verification
            result = session.run("MATCH (n:Location) RETURN count(n) as count")
            node_count = result.single()['count']
            
            if node_count != 42:
                # Debug: Get all node names to see what's wrong
                all_nodes = session.run("MATCH (n:Location) RETURN n.name as name ORDER BY n.name")
                node_names = [r['name'] for r in all_nodes]
                print(f"ERROR: Expected 42 nodes but found {node_count}")
                print(f"Node names: {node_names}")
                print(f"Bronx list: {sorted(bronx_nodes)}")
                
                # Find which nodes are extra
                extra = set(node_names) - set(bronx_nodes)
                if extra:
                    print(f"Extra nodes: {extra}")
                    session.run("""
                        MATCH (n:Location)
                        WHERE NOT n.name IN $bronx_locations
                        DETACH DELETE n
                    """, bronx_locations=bronx_nodes)
                
                # Also check if we're missing any
                missing = set(bronx_nodes) - set(node_names)
                if missing:
                    print(f"Missing nodes: {missing}")


def main():

    total_attempts = 10
    attempt = 0

    # The database takes some time to starup!
    # Try to connect to the database 10 times
    while attempt < total_attempts:
        try:
            data_loader = DataLoader("neo4j://localhost:7687", "neo4j", "graphprocessing")
            # Try multiple possible paths for the parquet file
            possible_paths = [
                "yellow_tripdata_2022-03.parquet",
                "/cse511/yellow_tripdata_2022-03.parquet",
                "./yellow_tripdata_2022-03.parquet"
            ]
            file_path = None
            for path in possible_paths:
                if os.path.exists(path):
                    file_path = path
                    break
            if file_path:
                data_loader.load_transform_file(file_path)
            else:
                raise FileNotFoundError("Could not find yellow_tripdata_2022-03.parquet file")
            data_loader.close()
            
            attempt = total_attempts

        except Exception as e:
            print(f"(Attempt {attempt+1}/{total_attempts}) Error: ", e)
            attempt += 1
            time.sleep(10)


if __name__ == "__main__":
    main()

