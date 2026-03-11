from typing import Dict, Any 

def calculate_similarity(entity1: Dict[str, Any], entity2: Dict[str, Any], decorator_comp: Dict[str, Any], dep_comp: Dict[str, Any], logger: Any) -> float:

    """Calculate a simple similarity score between two entities."""
    logger.info("calculate_similarity called with entity1: %s, entity2: %s", entity1, entity2)
    score = 0.0
    
    if entity1["type"] == entity2["type"]:
        score += 0.3
    
    if decorator_comp["common_decorators"]:
        total_decorators = len(decorator_comp["common_decorators"]) + \
                          len(decorator_comp["unique_to_entity1"]) + \
                          len(decorator_comp["unique_to_entity2"])
        if total_decorators > 0:
            score += 0.2 * (len(decorator_comp["common_decorators"]) / total_decorators)
    
    if dep_comp["common_dependencies_count"] > 0:
        total_deps = dep_comp["common_dependencies_count"] + \
                    dep_comp["unique_to_entity1_count"] + \
                    dep_comp["unique_to_entity2_count"]
        if total_deps > 0:
            score += 0.3 * (dep_comp["common_dependencies_count"] / total_deps)
    
    if entity1.get("is_async") == entity2.get("is_async"):
        score += 0.1
    
    if entity1.get("file_path") == entity2.get("file_path"):
        score += 0.1
    
    final_res = round(score, 2)

    logger.info("calculate_similarity: %s", final_res)
    return final_res