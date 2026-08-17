import re
from typing import Dict, List, Any, Set


INTENT_KEYWORDS = {
    "code_analysis": [
        "how does", "how is", "explain", "implementation", "logic",
        "analyze", "analysis", "understand", "work", "works",
        "detail", "details", "deep dive", "examine"
    ],
    "graph_traversal": [
        "depends on", "dependency", "dependencies", "relationship",
        "related to", "connected", "inheritance", "inherits",
        "trace", "chain", "hierarchy", "tree", "graph"
    ],
    "code_search": [
        "find", "search", "locate", "where is", "show me",
        "get", "retrieve", "list all", "what is"
    ],
    "comparison": [
        "compare", "difference", "similar", "versus", "vs",
        "contrast", "alike", "different from"
    ],
    "pattern_detection": [
        "pattern", "decorator", "design pattern", "all classes",
        "all functions", "all methods", "async", "factory"
    ]
}

# Entity extraction regex patterns
ENTITY_PATTERNS = {
    "class": re.compile(r'\b([A-Z][a-zA-Z0-9]*(?:[A-Z][a-zA-Z0-9]*)*)\b'),
    "function": re.compile(r'\b([a-z_][a-z0-9_]*)\b'),  # snake_case
    "module": re.compile(r'\b([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)+)\b'),  # dotted.path
    "decorator": re.compile(r'@([a-z_][a-z0-9_]*)'),  # @decorator_name
}

# Complexity indicators
COMPLEXITY_INDICATORS = {
    "high": ["lifecycle", "complete", "entire", "all", "trace", "explain in detail"],
    "medium": ["how", "why", "relationship", "compare", "analyze"],
    "low": ["what", "show", "get", "find", "is"]
}


def classify_intent(query: str) -> Dict[str, Any]:
    """
    Classify the intent of a query using keyword matching.
    
    Args:
        query: User query string
        
    Returns:
        Dictionary with primary intent and sub-intents
    """
    query_lower = query.lower()
    
    # Score each intent based on keyword matches
    intent_scores = {}
    for intent, keywords in INTENT_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in query_lower)
        if score > 0:
            intent_scores[intent] = score
    
    if not intent_scores:
        return {
            "primary_intent": "general",
            "sub_intents": [],
            "confidence": "low"
        }
    
    # Sort by score
    sorted_intents = sorted(intent_scores.items(), key=lambda x: x[1], reverse=True)
    
    primary_intent = sorted_intents[0][0]
    sub_intents = [intent for intent, score in sorted_intents[1:] if score > 0]
    
    # Determine confidence based on score
    max_score = sorted_intents[0][1]
    if max_score >= 3:
        confidence = "high"
    elif max_score >= 2:
        confidence = "medium"
    else:
        confidence = "low"
    
    return {
        "primary_intent": primary_intent,
        "sub_intents": sub_intents,
        "confidence": confidence
    }


def extract_entities(query: str) -> Dict[str, List[str]]:
    """
    Extract code entities from the query using regex patterns.
    
    Args:
        query: User query string
        
    Returns:
        Dictionary of entity types and their values
    """
    entities = {
        "classes": [],
        "functions": [],
        "modules": [],
        "decorators": []
    }
    
    # Extract decorators (most specific)
    decorator_matches = ENTITY_PATTERNS["decorator"].findall(query)
    entities["decorators"] = list(set(decorator_matches))
    
    # Extract modules (dotted paths)
    module_matches = ENTITY_PATTERNS["module"].findall(query)
    entities["modules"] = list(set(module_matches))
    
    # Extract classes (PascalCase)
    # Filter out common words that might match PascalCase pattern
    common_words = {"Python", "FastAPI", "API", "HTTP", "JSON", "URL", "ID"}
    class_matches = ENTITY_PATTERNS["class"].findall(query)
    # Keep only likely class names (2+ chars, or in common_words)
    entities["classes"] = list(set(
        match for match in class_matches 
        if len(match) >= 2 and (match in common_words or match[0].isupper())
    ))
    
    # Extract functions (snake_case)
    # Filter out common words and very short matches
    function_stopwords = {
        "the", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would",
        "should", "could", "may", "might", "must", "can", "a", "an",
        "and", "or", "but", "if", "then", "else", "when", "where",
        "how", "what", "which", "who", "why", "this", "that", "these",
        "those", "i", "you", "he", "she", "it", "we", "they", "me",
        "him", "her", "us", "them", "my", "your", "his", "its", "our",
        "their", "to", "from", "in", "on", "at", "by", "for", "with",
        "about", "as", "of", "all", "get", "set"
    }
    function_matches = ENTITY_PATTERNS["function"].findall(query)
    entities["functions"] = list(set(
        match for match in function_matches 
        if len(match) >= 3 and match not in function_stopwords
        and match not in entities["modules"]  # Avoid duplicates
    ))
    
    return entities


def extract_keywords(query: str) -> List[str]:
    """
    Extract important keywords from the query.
    
    Args:
        query: User query string
        
    Returns:
        List of important keywords
    """
    # Question words and action verbs
    important_words = [
        "how", "what", "why", "when", "where", "which",
        "explain", "show", "find", "get", "trace", "analyze",
        "compare", "list", "describe", "understand"
    ]
    
    query_lower = query.lower()
    keywords = [word for word in important_words if word in query_lower]
    
    return keywords


def calculate_complexity(query: str, entities: Dict[str, List[str]]) -> str:
    """
    Calculate query complexity based on indicators and entity count.
    
    Args:
        query: User query string
        entities: Extracted entities
        
    Returns:
        Complexity level: "simple", "medium", or "complex"
    """
    query_lower = query.lower()
    
    # Check for high complexity indicators
    for indicator in COMPLEXITY_INDICATORS["high"]:
        if indicator in query_lower:
            return "complex"
    
    # Count total entities
    total_entities = sum(len(ent_list) for ent_list in entities.values())
    
    # Check for medium complexity indicators
    for indicator in COMPLEXITY_INDICATORS["medium"]:
        if indicator in query_lower:
            return "medium" if total_entities <= 2 else "complex"
    
    # Check query length and entity count
    word_count = len(query.split())
    
    if word_count > 15 or total_entities > 3:
        return "complex"
    elif word_count > 8 or total_entities > 1:
        return "medium"
    else:
        return "simple"


def analyze_query_structure(query: str) -> Dict[str, Any]:
    """
    Perform complete query analysis.
    
    Args:
        query: User query string
        
    Returns:
        Complete analysis including intent, entities, keywords, and complexity
    """
    # Classify intent
    intent_info = classify_intent(query)
    
    # Extract entities
    entities = extract_entities(query)
    
    # Extract keywords
    keywords = extract_keywords(query)
    
    # Calculate complexity
    complexity = calculate_complexity(query, entities)
    
    return {
        "query": query,
        "intent": intent_info["primary_intent"],
        "sub_intents": intent_info["sub_intents"],
        "confidence": intent_info["confidence"],
        "entities": entities,
        "keywords": keywords,
        "complexity": complexity
    }


def suggest_agent_tools(intent: str, entities: Dict[str, List[str]]) -> Dict[str, Any]:
    """
    Suggest which agent tools to use based on intent and entities.
    
    Args:
        intent: Primary intent
        entities: Extracted entities
        
    Returns:
        Suggested agents and tools
    """
    suggestions = {
        "suggested_agents": [],
        "reasoning": []
    }
    
    if intent == "code_analysis":
        suggestions["suggested_agents"].append("code_analyst")
        suggestions["reasoning"].append(
            "Code analysis intent detected - use Code Analyst for implementation details"
        )
        
        if entities["classes"]:
            suggestions["reasoning"].append(
                f"Classes found: {entities['classes']} - consider analyze_class tool"
            )
        if entities["functions"]:
            suggestions["reasoning"].append(
                f"Functions found: {entities['functions']} - consider analyze_function tool"
            )
    
    elif intent == "graph_traversal":
        suggestions["suggested_agents"].append("graph_agent")
        suggestions["reasoning"].append(
            "Graph traversal intent detected - use Graph Agent for relationships"
        )
    
    elif intent == "code_search":
        suggestions["suggested_agents"].append("graph_agent")
        suggestions["reasoning"].append(
            "Search intent detected - use Graph Agent's find_entity tool"
        )
    
    elif intent == "comparison":
        suggestions["suggested_agents"].append("code_analyst")
        suggestions["reasoning"].append(
            "Comparison intent detected - use Code Analyst's compare_implementations tool"
        )
    
    elif intent == "pattern_detection":
        suggestions["suggested_agents"].append("code_analyst")
        suggestions["reasoning"].append(
            "Pattern detection intent - use Code Analyst's find_patterns tool"
        )
    
    else:
        # General query - might need both agents
        if entities["classes"] or entities["functions"]:
            suggestions["suggested_agents"].extend(["graph_agent", "code_analyst"])
            suggestions["reasoning"].append(
                "General query with entities - may need both Graph and Code Analyst agents"
            )
        else:
            suggestions["suggested_agents"].append("graph_agent")
            suggestions["reasoning"].append(
                "General query - start with Graph Agent to find entities"
            )
    
    return suggestions
