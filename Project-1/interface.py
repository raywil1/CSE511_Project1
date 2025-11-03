from neo4j import GraphDatabase

class Interface:
    def __init__(self, uri, user, password):
        self._driver = GraphDatabase.driver(uri, auth=(user, password), encrypted=False)
        self._driver.verify_connectivity()

    def close(self):
        self._driver.close()

    def bfs(self, start_node, last_node):
        """
        Implement Breadth-First Search to find shortest path from start_node to last_node.
        
        Args:
            start_node: Starting location ID
            last_node: Target location ID
            
        Returns:
            List with dict containing 'path' key, where path is list of nodes with 'name' property
        """
        with self._driver.session() as session:
            # Use Neo4j's shortestPath function
            query = """
                MATCH (start:Location {name: $start}), (end:Location {name: $end})
                MATCH path = shortestPath((start)-[:TRIP*]-(end))
                RETURN [node in nodes(path) | {name: node.name}] as path
                LIMIT 1
            """
            result = session.run(query, start=start_node, end=last_node)
            record = result.single()
            
            if record and record['path']:
                return [{'path': record['path']}]
            else:
                return []

    def pagerank(self, max_iterations, weight_property):
        """
        Implement weighted PageRank algorithm using Neo4j GDS.
        
        Args:
            max_iterations: Maximum number of iterations
            weight_property: Property name to use as edge weight (e.g., "distance")
            
        Returns:
            List with two dictionaries: [max_node, min_node], each with 'name' and 'score'
        """
        with self._driver.session() as s:
            # Drop graph if it exists (ignore errors)
            try:
                s.run("CALL gds.graph.drop('pgr_graph', false)")
            except:
                pass  # Graph doesn't exist, which is fine
            
            # Project the graph with weighted relationships
            s.run("""
                CALL gds.graph.project(
                  'pgr_graph',
                  'Location',
                  {TRIP: {type:'TRIP', properties: [$wprop]}}
                )
            """, wprop=weight_property)

            # Run weighted PageRank
            rows = list(s.run("""
                CALL gds.pageRank.stream('pgr_graph', {
                  maxIterations: $it,
                  dampingFactor: 0.85,
                  relationshipWeightProperty: $wprop
                })
                YIELD nodeId, score
                RETURN gds.util.asNode(nodeId).name AS name, score
                ORDER BY score DESC
            """, it=max_iterations, wprop=weight_property))

            # Clean up graph
            try:
                s.run("CALL gds.graph.drop('pgr_graph', false)")
            except:
                pass  # Ignore errors during cleanup

        # Return max and min nodes
        if not rows:
            return []
        max_node = {'name': rows[0]['name'], 'score': rows[0]['score']}
        min_row = min(rows, key=lambda r: r['score'])
        min_node = {'name': min_row['name'], 'score': min_row['score']}
        return [max_node, min_node]


