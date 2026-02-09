import logging
from typing import Optional, Tuple
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from src.agents.orchestrator_agent.agent import orchestrator_agent
from src.shared.config import config

logger = logging.getLogger(__name__)

session_service = InMemorySessionService()


async def create_runner(
    user_id: str,
    session_id: str
) -> Tuple[Runner, any]:

    try:
        session = await session_service.create_session(
            app_name=config.APP_NAME,
            user_id=user_id,
            session_id=session_id
        )
        
        runner = Runner(
            agent=orchestrator_agent,
            app_name=config.APP_NAME,
            session_service=session_service
        )
        
        logger.info(f"Created runner for user={user_id}, session={session_id}")
        return runner, session
        
    except Exception as e:
        logger.error(f"Failed to create runner: {e}")
        raise


async def run_orchestrator(
    query: str,
    user_id: str,
    session_id: str
) -> str:

    logger.info(f"Running orchestrator - user={user_id}, session={session_id}, query='{query[:100]}...'")
    
    try:
        runner, session = await create_runner(user_id, session_id)

        logger.info(f"Runner and session created - user={user_id}, session={session_id}")
        
        content = types.Content(
            role="user",
            parts=[types.Part(text=query)]
        )

        logger.info(f"Content created - {content}")
        
        final_response_text = None
        
        async for event in runner.run_async(new_message=content, user_id=user_id, session_id=session_id ):
            logger.debug(f"Event - Author: {event.author}, "f"Type: {type(event).__name__}, "f"Final: {event.is_final_response()}")
            
            if event.is_final_response():
                if event.content and event.content.parts:
                    final_response_text = event.content.parts[0].text
                elif event.action and event.action.escalate:
                    error_msg = event.error_message or "Agent escalated without specific message"
                    logger.error(f"Agent escalated: {error_msg}")
                    final_response_text = f"I encountered an issue processing your request: {error_msg}"
                break
        
        if final_response_text is None:
            logger.warning("Agent did not produce a final response")
            final_response_text = "I apologize, but I couldn't generate a response. Please try rephrasing your question."
        
        logger.info(f"Orchestrator completed - response length: {len(final_response_text)}")
        return final_response_text
        
    except Exception as e:
        logger.error(f"Orchestrator execution failed: {e}", exc_info=True)
        raise Exception(f"Failed to process query: {str(e)}")