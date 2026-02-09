import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional
from collections import OrderedDict

from src.shared.config import config


class ConversationTurn:
    
    def __init__(self, turn_id: int, query: str, response: str, metadata: Optional[Dict[str, Any]] = None):
        self.turn_id = turn_id
        self.query = query
        self.response = response
        self.timestamp = datetime.utcnow().isoformat()
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "turn_id": self.turn_id,
            "query": self.query,
            "response": self.response,
            "timestamp": self.timestamp,
            "metadata": self.metadata
        }


class ConversationStore:
    
    def __init__(self, max_sessions: int = None, max_turns_per_session: int = None):
        self.max_sessions = max_sessions or config.MAX_SESSIONS
        self.max_turns_per_session = max_turns_per_session or config.MAX_TURNS_PER_SESSION
        self._store: OrderedDict[str, List[ConversationTurn]] = OrderedDict()
        self._lock = asyncio.Lock()
    
    async def add_turn(
        self,
        session_id: str,
        query: str,
        response: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:

        async with self._lock:
            if session_id not in self._store:
                self._store[session_id] = []
                self._store.move_to_end(session_id)
            
            session = self._store[session_id]
            
            turn_id = len(session) + 1
            turn = ConversationTurn(
                turn_id=turn_id,
                query=query,
                response=response,
                metadata=metadata
            )
            
            session.append(turn)
            
            if len(session) > self.max_turns_per_session:
                session.pop(0)
            
            self._store.move_to_end(session_id)
            
            if len(self._store) > self.max_sessions:
                self._store.popitem(last=False)
    
    async def get_history(
        self,
        session_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        async with self._lock:
            if session_id not in self._store:
                return []
            
            session = self._store[session_id]
            
            recent_turns = session[-limit:] if len(session) > limit else session
            
            return [turn.to_dict() for turn in recent_turns]


conversation_store = ConversationStore()